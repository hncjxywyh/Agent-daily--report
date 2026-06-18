from datetime import datetime
from typing import Optional
from .extractors.git_extractor import GitExtractor
from .processors.ai_processor import AIProcessor
from .generators.report_generator import ReportGenerator
from .utils.config_manager import ConfigManager


class Engine:
    """Core engine that orchestrates the daily report generation process"""

    def __init__(self, config_path: str = None):
        """Initialize engine with configuration

        Args:
            config_path: Path to configuration file
        """
        self.config = ConfigManager(config_path)

    def generate_report(
        self,
        repo_path: str,
        from_date: datetime,
        to_date: datetime,
        provider: str = None,
        output_path: str = None
    ) -> str:
        """Generate daily report

        Args:
            repo_path: Path to Git repository
            from_date: Start date for commit filtering
            to_date: End date for commit filtering
            provider: AI provider name (optional, uses config default)
            output_path: Output file path (optional, generates default)

        Returns:
            Path to generated report file
        """
        # Get AI configuration
        ai_config = self.config.get_ai_config()
        provider_name = provider or ai_config.get('default_provider', 'openai')
        provider_config = ai_config.get('providers', {}).get(provider_name, {})

        # Initialize components
        git_extractor = GitExtractor(repo_path)
        ai_processor = AIProcessor(provider_name, provider_config)
        report_generator = ReportGenerator(
            self.config.get('report.template_dir', './config/templates')
        )

        # Extract commits
        print(f"正在从 {repo_path} 提取提交记录...")
        commits = git_extractor.extract_commits(from_date, to_date)
        print(f"找到 {len(commits)} 条提交记录")

        if not commits:
            print("没有找到提交记录，生成空报告")
            from .processors.ai_processor import ReportData, WorkDetail
            report_data = ReportData(
                overview="今日暂无代码提交记录",
                details=[],
                plans=["继续开发工作"]
            )
        else:
            # Process with AI
            print(f"正在使用 {provider_name} 生成日报...")
            from_date_str = from_date.strftime('%Y-%m-%d')
            to_date_str = to_date.strftime('%Y-%m-%d')
            report_data = ai_processor.process(commits, from_date_str, to_date_str)

        # Generate report
        print("正在生成报告...")
        report_path = report_generator.generate(report_data, output_path)

        print(f"日报已生成: {report_path}")
        return report_path
