import argparse
import sys
from datetime import datetime, timedelta
from .engine import Engine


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

  # Generate report using Claude
  python -m src.cli --repo /path/to/repo --provider claude

  # Generate report with custom output path
  python -m src.cli --repo /path/to/repo --output ./my-report.md
        """
    )

    parser.add_argument(
        '-r', '--repo',
        required=True,
        help='Path to Git repository'
    )

    parser.add_argument(
        '-f', '--from',
        dest='from_date',
        help='Start date (YYYY-MM-DD format, default: today 00:00)'
    )

    parser.add_argument(
        '-t', '--to',
        dest='to_date',
        help='End date (YYYY-MM-DD format, default: current time)'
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

    return parser.parse_args()


def parse_date(date_str: str) -> datetime:
    """Parse date string to datetime

    Args:
        date_str: Date string in YYYY-MM-DD format

    Returns:
        datetime object

    Raises:
        ValueError: If date format is invalid
    """
    try:
        return datetime.strptime(date_str, '%Y-%m-%d')
    except ValueError:
        raise ValueError(f"Invalid date format: {date_str}. Expected: YYYY-MM-DD")


def main():
    """Main entry point"""
    args = parse_args()

    try:
        # Parse dates
        if args.from_date:
            from_date = parse_date(args.from_date)
        else:
            # Default to today 00:00
            from_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)

        if args.to_date:
            to_date = parse_date(args.to_date)
        else:
            # Default to current time
            to_date = datetime.now()

        # Validate date range
        if from_date > to_date:
            print("Error: Start date must be before end date", file=sys.stderr)
            sys.exit(1)

        # Initialize engine
        engine = Engine(args.config)

        # Generate report
        report_path = engine.generate_report(
            repo_path=args.repo,
            from_date=from_date,
            to_date=to_date,
            provider=args.provider,
            output_path=args.output
        )

        print(f"\n✅ 日报生成成功!")
        print(f"📄 文件路径: {report_path}")

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        if args.verbose:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
