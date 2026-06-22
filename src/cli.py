import argparse
import re
import sys
from datetime import datetime, timedelta
from typing import Optional
from .engine import Engine
from .utils.security import validate_output_path, validate_config_path, validate_repo_path, sanitize_error_message
from .utils.logger import get_logger, setup_logging

try:
    from rich.console import Console
    from rich.spinner import Spinner
    from rich.live import Live
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

console = Console() if RICH_AVAILABLE else None


def parse_args():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(
        description='Daily Report Agent - Generate daily reports from Git history',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Generate report for today
  python -m src.cli --repo /path/to/repo

  # Generate report for specific date range
  python -m src.cli --repo /path/to/repo --from 2024-01-01 --to 2024-01-02

  # Generate report using relative dates
  python -m src.cli --repo /path/to/repo --from yesterday --to today

  # Generate report using Claude
  python -m src.cli --repo /path/to/repo --provider claude

  # Generate report with custom output path
  python -m src.cli --repo /path/to/repo --output ./my-report.md

  # Dry run (extract commits without calling AI)
  python -m src.cli --repo /path/to/repo --dry-run

  # List available AI providers
  python -m src.cli --list-providers
        """
    )

    parser.add_argument(
        '-r', '--repo',
        required=False,  # Made optional for --list-providers
        help='Path to Git repository'
    )

    parser.add_argument(
        '-f', '--from',
        dest='from_date',
        help='Start date (YYYY-MM-DD or "yesterday", "today", "N days ago")'
    )

    parser.add_argument(
        '-t', '--to',
        dest='to_date',
        help='End date (YYYY-MM-DD or "yesterday", "today", "N days ago")'
    )

    parser.add_argument(
        '-p', '--provider',
        choices=['openai', 'claude', 'deepseek'],
        help='AI provider (default: from config file)'
    )

    parser.add_argument(
        '-o', '--output',
        help='Output file path (default: auto-generated)'
    )

    parser.add_argument(
        '-c', '--config',
        default='./config/config.yaml',
        help='Config file path (default: ./config/config.yaml)'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose output'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        dest='dry_run',
        help='Extract commits without calling AI (preview only)'
    )

    parser.add_argument(
        '--list-providers',
        action='store_true',
        dest='list_providers',
        help='List available AI providers from config and exit'
    )

    return parser.parse_args()


def parse_date(date_str: str) -> datetime:
    """Parse date string to datetime

    Supports YYYY-MM-DD format and relative dates.

    Args:
        date_str: Date string in YYYY-MM-DD format or relative date

    Returns:
        datetime object

    Raises:
        ValueError: If date format is invalid
    """
    # Try relative date first
    try:
        return parse_relative_date(date_str)
    except ValueError:
        raise ValueError(f"Invalid date format: {date_str}. Expected: YYYY-MM-DD or 'yesterday', 'today', 'N days ago'")


def parse_relative_date(date_str: str) -> datetime:
    """Parse relative date string to datetime

    Supports:
    - YYYY-MM-DD (ISO format)
    - 'today' (today at 00:00:00)
    - 'yesterday' (yesterday at 00:00:00)
    - 'N days ago' (N days ago at 00:00:00)
    - 'N day ago' (singular form)

    Args:
        date_str: Date string to parse

    Returns:
        datetime object

    Raises:
        ValueError: If date format is not recognized
    """
    date_str = date_str.strip().lower()

    # Today
    if date_str == 'today':
        return datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

    # Yesterday
    if date_str == 'yesterday':
        return (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)

    # N days ago / N day ago
    match = re.match(r'^(\d+)\s+days?\s+ago$', date_str)
    if match:
        n = int(match.group(1))
        return (datetime.now() - timedelta(days=n)).replace(hour=0, minute=0, second=0, microsecond=0)

    # ISO format YYYY-MM-DD
    try:
        return datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        pass

    raise ValueError(f"Unrecognized date format: {date_str}")


def list_providers(engine: Engine):
    """List available AI providers from configuration

    Args:
        engine: Engine instance with loaded configuration
    """
    ai_config = engine.config.get_ai_config()
    providers = ai_config.get('providers', {})
    default_provider = ai_config.get('default_provider', 'N/A')

    if RICH_AVAILABLE:
        console.print("\n[bold cyan]Available AI Providers[/bold cyan]\n")
        console.print(f"  Default provider: [green]{default_provider}[/green]\n")
        for name, config in providers.items():
            model = config.get('model', 'N/A')
            is_default = " (default)" if name == default_provider else ""
            console.print(f"  • [bold]{name}[/bold]{is_default} - model: {model}")
        console.print()
    else:
        print(f"\nAvailable AI Providers:")
        print(f"  Default provider: {default_provider}\n")
        for name, config in providers.items():
            model = config.get('model', 'N/A')
            is_default = " (default)" if name == default_provider else ""
            print(f"  - {name}{is_default} - model: {model}")
        print()


def _print(msg: str, style: str = None):
    """Print message with optional rich styling"""
    if RICH_AVAILABLE:
        console.print(msg, style=style)
    else:
        print(msg)


def main():
    """Main entry point"""
    args = parse_args()

    # Handle --list-providers (doesn't require --repo)
    if args.list_providers:
        try:
            config_path = validate_config_path(args.config)
            setup_logging()
            engine = Engine(config_path)
            list_providers(engine)
            sys.exit(0)
        except (FileNotFoundError, ValueError) as e:
            print(f"Error: {sanitize_error_message(e)}", file=sys.stderr)
            sys.exit(1)

    # --repo is required for all other operations
    if not args.repo:
        print("Error: --repo is required (unless using --list-providers)", file=sys.stderr)
        sys.exit(1)

    try:
        # Validate paths
        repo_path = validate_repo_path(args.repo)
        config_path = validate_config_path(args.config)
        output_path = validate_output_path(args.output) if args.output else None

        # Setup logging from config
        import yaml
        with open(config_path, 'r', encoding='utf-8') as f:
            raw_config = yaml.safe_load(f) or {}
        logging_config = raw_config.get('logging', {})
        setup_logging(
            level=logging_config.get('level', 'INFO'),
            log_file=logging_config.get('file')
        )
        logger = get_logger(__name__)

        # Parse dates
        if args.from_date:
            from_date = parse_date(args.from_date)
        else:
            from_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        if args.to_date:
            to_date = parse_date(args.to_date)
        else:
            to_date = datetime.now()

        # Validate date range
        if from_date > to_date:
            print("Error: Start date must be before end date", file=sys.stderr)
            sys.exit(1)

        # Initialize engine
        engine = Engine(config_path)

        # Handle --dry-run
        if args.dry_run:
            logger.info(f"Dry run: extracting commits from {repo_path}")

            _print("\n[bold cyan]Dry Run - Extracting Commits[/bold cyan]\n" if RICH_AVAILABLE else "\nDry Run - Extracting Commits\n")
            commits = engine.extract_commits_only(repo_path, from_date, to_date)

            _print(f"Found {len(commits)} commits:" if RICH_AVAILABLE else f"Found {len(commits)} commits:")
            for commit in commits:
                time_str = commit.timestamp.strftime('%H:%M')
                _print(f"  [{time_str}] {commit.message[:80]}")

            if not commits:
                _print("  (no commits found in date range)")

            _print("")
            sys.exit(0)

        # Generate report
        logger.info(f"Starting report generation for {repo_path}")

        if RICH_AVAILABLE:
            with Live(Spinner("dots", text="Generating report..."), console=console, transient=True):
                report_path = engine.generate_report(
                    repo_path=repo_path,
                    from_date=from_date,
                    to_date=to_date,
                    provider=args.provider,
                    output_path=output_path
                )
        else:
            report_path = engine.generate_report(
                repo_path=repo_path,
                from_date=from_date,
                to_date=to_date,
                provider=args.provider,
                output_path=output_path
            )

        _print(f"\n[bold green]✅ 日报生成成功![/bold green]" if RICH_AVAILABLE else "\n✅ 日报生成成功!")
        _print(f"[blue]📄 文件路径:[/blue] {report_path}" if RICH_AVAILABLE else f"📄 文件路径: {report_path}")
        logger.info(f"Report generated: {report_path}")

    except FileNotFoundError as e:
        print(f"Error: {sanitize_error_message(e)}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {sanitize_error_message(e)}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {sanitize_error_message(e)}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
