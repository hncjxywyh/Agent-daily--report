from datetime import datetime
import json
import os
from typing import Optional, List
from .extractors.git_extractor import GitExtractor, CommitInfo
from .processors.ai_processor import AIProcessor
from .generators.report_generator import ReportGenerator
from .utils.config_manager import ConfigManager
from .utils.config_validator import validate_config
from .utils.logger import get_logger

logger = get_logger(__name__)

# Default template directory
_TEMPLATE_DIR = os.environ.get('DRA_TEMPLATE_DIR', './config/templates')


def _resolve_template_file(template_id: str, config_path: str = None) -> str:
    """Resolve template ID to actual .j2 filename by looking up templates.json

    Args:
        template_id: Template ID (e.g., 'default', 'tech') or direct filename
        config_path: Config path (unused, kept for compatibility)

    Returns:
        Template filename (e.g., 'default.md.j2')
    """
    # If it's already a .j2 filename, return as-is
    if template_id.endswith('.j2'):
        return template_id

    # Try to look up in templates.json registry
    registry_path = os.path.join(_TEMPLATE_DIR, 'templates.json')
    if os.path.exists(registry_path):
        try:
            with open(registry_path, 'r', encoding='utf-8') as f:
                templates = json.load(f)
            for t in templates:
                if t.get('id') == template_id:
                    return t.get('file', 'default.md.j2')
        except (json.JSONDecodeError, IOError):
            pass

    # Fallback: assume {id}.md.j2
    return f'{template_id}.md.j2'


def list_available_templates() -> list:
    """List all available templates from the registry

    Returns:
        List of template metadata dicts
    """
    registry_path = os.path.join(_TEMPLATE_DIR, 'templates.json')
    if not os.path.exists(registry_path):
        return []

    try:
        with open(registry_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    except (json.JSONDecodeError, IOError):
        return []


class Engine:
    """Core engine that orchestrates the daily report generation process"""

    def __init__(self, config_path: str = None):
        """Initialize engine with configuration

        Args:
            config_path: Path to configuration file

        Raises:
            ValueError: If configuration is invalid (via validate_config)
        """
        self.config = ConfigManager(config_path)

        # Validate configuration structure if config was loaded
        if self.config.config:
            validate_config(self.config.config)

    def get_available_providers(self) -> List[str]:
        """Get list of available AI providers from config

        Returns:
            List of provider names
        """
        ai_config = self.config.get_ai_config()
        return list(ai_config.get('providers', {}).keys())

    def extract_commits_only(
        self,
        repo_path: str,
        from_date: datetime,
        to_date: datetime
    ) -> List[CommitInfo]:
        """Extract commits without calling AI (for --dry-run)

        Args:
            repo_path: Path to Git repository
            from_date: Start date for commit filtering
            to_date: End date for commit filtering

        Returns:
            List of CommitInfo objects
        """
        git_config = self.config.get_git_config()

        git_extractor = GitExtractor(
            repo_path,
            max_commits=git_config.get('max_commits', 100),
            include_merge_commits=git_config.get('include_merge_commits', False),
            default_branch=git_config.get('default_branch')
        )

        logger.info(f"Extracting commits from {repo_path}")
        commits = git_extractor.extract_commits(
            from_date, to_date,
            max_commits=git_config.get('max_commits', 100),
            include_merge_commits=git_config.get('include_merge_commits', False)
        )
        logger.info(f"Found {len(commits)} commits")

        return commits

    def generate_report(
        self,
        repo_path: str,
        from_date: datetime,
        to_date: datetime,
        provider: str = None,
        output_path: str = None,
        template: str = None
    ) -> str:
        """Generate daily report

        Args:
            repo_path: Path to Git repository
            from_date: Start date for commit filtering
            to_date: End date for commit filtering
            provider: AI provider name (optional, uses config default)
            output_path: Output file path (optional, generates default)
            template: Template name/id (optional, uses config default)

        Returns:
            Path to generated report file
        """
        # Get AI configuration
        ai_config = self.config.get_ai_config()
        provider_name = provider or ai_config.get('default_provider', 'openai')
        provider_config = ai_config.get('providers', {}).get(provider_name, {})

        # Get Git configuration
        git_config = self.config.get_git_config()

        # Get Report configuration
        report_config = self.config.get_report_config()

        # Initialize components with config
        git_extractor = GitExtractor(
            repo_path,
            max_commits=git_config.get('max_commits', 100),
            include_merge_commits=git_config.get('include_merge_commits', False),
            default_branch=git_config.get('default_branch')
        )
        ai_processor = AIProcessor(provider_name, provider_config)

        # Resolve template: parameter > config > default
        template_id = template or report_config.get('template', 'default')
        template_file = _resolve_template_file(template_id)
        report_generator = ReportGenerator(
            self.config.get('report.template_dir', './config/templates'),
            template_file
        )

        # Extract commits
        logger.info(f"Extracting commits from {repo_path}")
        commits = git_extractor.extract_commits(
            from_date, to_date,
            max_commits=git_config.get('max_commits', 100),
            include_merge_commits=git_config.get('include_merge_commits', False)
        )
        logger.info(f"Found {len(commits)} commits")

        if not commits:
            logger.info("No commits found, generating empty report")
            from .processors.ai_processor import ReportData, WorkDetail
            report_data = ReportData(
                overview="今日暂无代码提交记录",
                details=[],
                plans=["继续开发工作"]
            )
        else:
            # Process with AI
            logger.info(f"Processing with {provider_name}")
            from_date_str = from_date.strftime('%Y-%m-%d')
            to_date_str = to_date.strftime('%Y-%m-%d')
            report_data = ai_processor.process(commits, from_date_str, to_date_str)

        # Generate report with config-based output settings
        logger.info("Generating report file")

        # Use AI to generate a concise title for the filename
        ai_title = None
        if commits:
            try:
                ai_title = ai_processor.generate_title(report_data)
                logger.info(f"AI generated title: {ai_title}")
            except Exception as e:
                logger.warning(f"Failed to generate AI title: {e}")

        # Build filename: use AI title if available, otherwise use pattern
        if ai_title and output_path is None:
            import os
            from datetime import datetime as dt
            now = dt.now()
            date_str = now.strftime(report_config.get('date_format', '%Y-%m-%d'))
            ext = '.md'
            output_dir = report_config.get('output_dir', './reports')
            # Sanitize title for filename
            safe_title = ai_title.replace(' ', '_')
            filename = f"{date_str}_{safe_title}{ext}"
            candidate = os.path.join(output_dir, filename)
            # Avoid overwrite
            base, e2 = os.path.splitext(candidate)
            counter = 1
            while os.path.exists(candidate):
                candidate = f"{base}_{counter}{e2}"
                counter += 1
            report_path = report_generator.generate(
                report_data,
                candidate,
                output_dir=output_dir,
                filename_pattern=report_config.get('filename_pattern'),
                date_format=report_config.get('date_format', '%Y-%m-%d')
            )
        else:
            report_path = report_generator.generate(
                report_data,
                output_path,
                output_dir=report_config.get('output_dir'),
                filename_pattern=report_config.get('filename_pattern'),
                date_format=report_config.get('date_format', '%Y-%m-%d')
            )

        logger.info(f"Report generated: {report_path}")
        return report_path

    def generate_report_stream(
        self,
        repo_path: str,
        from_date: datetime,
        to_date: datetime,
        provider: str = None,
        template: str = None
    ):
        """Generate report with streaming AI output

        Yields tuples of (event_type, data):
        - ('stage', stage_name): Progress stage update
        - ('log', message): Log message
        - ('chunk', text): Streaming AI response chunk
        - ('done', {'report_path': str, 'content': str}): Generation complete
        - ('error', message): Error occurred

        Args:
            repo_path: Path to Git repository
            from_date: Start date
            to_date: End date
            provider: AI provider name
            template: Template ID
        """
        import os
        from datetime import datetime as dt
        from .processors.ai_processor import ReportData

        try:
            # Get configs
            ai_config = self.config.get_ai_config()
            provider_name = provider or ai_config.get('default_provider', 'openai')
            provider_config = ai_config.get('providers', {}).get(provider_name, {})
            git_config = self.config.get_git_config()
            report_config = self.config.get_report_config()

            # Initialize components
            git_extractor = GitExtractor(
                repo_path,
                max_commits=git_config.get('max_commits', 100),
                include_merge_commits=git_config.get('include_merge_commits', False),
                default_branch=git_config.get('default_branch')
            )

            # Stage: Extracting
            yield ('stage', 'extracting')

            commits = git_extractor.extract_commits(
                from_date, to_date,
                max_commits=git_config.get('max_commits', 100),
                include_merge_commits=git_config.get('include_merge_commits', False)
            )
            yield ('log', f"Found {len(commits)} commits")

            if not commits:
                yield ('log', "No commits found in date range")
                report_data = ReportData(
                    overview="今日暂无代码提交记录",
                    details=[],
                    plans=["继续开发工作"]
                )
            else:
                # Stage: Analyzing (streaming)
                yield ('stage', 'analyzing')
                ai_processor = AIProcessor(provider_name, provider_config)
                from_date_str = from_date.strftime('%Y-%m-%d')
                to_date_str = to_date.strftime('%Y-%m-%d')

                # Stream AI response
                full_response = ""
                for chunk in ai_processor.process_stream(commits, from_date_str, to_date_str):
                    full_response += chunk
                    yield ('chunk', chunk)

                # Parse the complete response
                report_data = ai_processor._parse_response(full_response)

            # Stage: Generating
            yield ('stage', 'generating')

            # Resolve template
            template_id = template or report_config.get('template', 'default')
            template_file = _resolve_template_file(template_id)
            report_generator = ReportGenerator(
                self.config.get('report.template_dir', './config/templates'),
                template_file
            )

            # Generate AI title for filename
            ai_title = None
            if commits:
                try:
                    ai_title = ai_processor.generate_title(report_data)
                    yield ('log', f"AI 生成标题: {ai_title}")
                except Exception as e:
                    yield ('log', f"标题生成失败: {e}")

            # Build filename
            now = dt.now()
            date_str = now.strftime(report_config.get('date_format', '%Y-%m-%d'))
            output_dir = report_config.get('output_dir', './reports')

            if ai_title:
                safe_title = ai_title.replace(' ', '_')
                filename = f"{date_str}_{safe_title}.md"
            else:
                timestamp_str = now.strftime('%Y%m%d_%H%M%S')
                filename = f"daily-report-{timestamp_str}.md"

            candidate = os.path.join(output_dir, filename)
            base, ext = os.path.splitext(candidate)
            counter = 1
            while os.path.exists(candidate):
                candidate = f"{base}_{counter}{ext}"
                counter += 1

            # Render and save
            from .generators.report_generator import escape_markdown
            safe_details = []
            for detail in report_data.details:
                safe_detail = type(detail)(
                    time=detail.time,
                    content=detail.content,
                    files=[escape_markdown(f) for f in detail.files]
                )
                safe_details.append(safe_detail)

            content = report_generator.template.render(
                date=now.strftime('%Y-%m-%d'),
                generated_at=now.strftime('%Y-%m-%d %H:%M:%S'),
                overview=report_data.overview,
                details=safe_details,
                plans=report_data.plans
            )

            # Ensure directory exists
            os.makedirs(output_dir, exist_ok=True)

            with open(candidate, 'w', encoding='utf-8') as f:
                f.write(content)

            yield ('done', {'report_path': candidate, 'content': content})

        except Exception as e:
            from .utils.security import sanitize_error_message
            yield ('error', sanitize_error_message(e))
