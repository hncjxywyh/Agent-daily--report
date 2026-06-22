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
        template_file = _resolve_template_file(template_id, CONFIG_PATH)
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
        report_path = report_generator.generate(
            report_data,
            output_path,
            output_dir=report_config.get('output_dir'),
            filename_pattern=report_config.get('filename_pattern'),
            date_format=report_config.get('date_format', '%Y-%m-%d')
        )

        logger.info(f"Report generated: {report_path}")
        return report_path
