import os
from datetime import datetime
from typing import Optional
from jinja2 import Environment, FileSystemLoader
from ..processors.ai_processor import ReportData


class ReportGenerator:
    """Generates Markdown reports from report data"""

    def __init__(self, template_dir: str):
        """Initialize report generator

        Args:
            template_dir: Directory containing Jinja2 templates

        Raises:
            Exception: If template directory doesn't exist
        """
        if not os.path.exists(template_dir):
            raise FileNotFoundError(f"Template directory not found: {template_dir}")

        self.env = Environment(
            loader=FileSystemLoader(template_dir)
        )
        self.template = self.env.get_template('default.md.j2')

    def generate(self, report_data: ReportData, output_path: str = None) -> str:
        """Generate Markdown report

        Args:
            report_data: ReportData object containing report content
            output_path: Output file path (optional, generates default if not specified)

        Returns:
            Path to generated report file
        """
        # Generate default output path if not specified
        if output_path is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            output_path = f"daily-report-{timestamp}.md"

        # Ensure output directory exists
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        # Render template
        content = self.template.render(
            date=datetime.now().strftime('%Y-%m-%d'),
            generated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            overview=report_data.overview,
            details=report_data.details,
            plans=report_data.plans
        )

        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return output_path
