import os
import re
from datetime import datetime
from typing import Optional
from jinja2.sandbox import SandboxedEnvironment
from jinja2 import FileSystemLoader
from ..processors.ai_processor import ReportData


def escape_markdown(text: str) -> str:
    """Escape special markdown characters to prevent injection

    Args:
        text: Text to escape

    Returns:
        Escaped text
    """
    # Escape markdown special characters
    text = re.sub(r'([\\`*_{}[\]()#+\-.!|>~])', r'\\\1', text)
    return text


class ReportGenerator:
    """Generates Markdown reports from report data"""

    def __init__(self, template_dir: str, template_name: str = 'default.md.j2'):
        """Initialize report generator

        Args:
            template_dir: Directory containing Jinja2 templates
            template_name: Template filename to use (default: default.md.j2)

        Raises:
            FileNotFoundError: If template directory or template file doesn't exist
        """
        if not os.path.exists(template_dir):
            raise FileNotFoundError(f"Template directory not found: {template_dir}")

        template_path = os.path.join(template_dir, template_name)
        if not os.path.exists(template_path):
            raise FileNotFoundError(f"Template file not found: {template_name}")

        # Use SandboxedEnvironment for security
        self.env = SandboxedEnvironment(
            loader=FileSystemLoader(template_dir)
        )
        self.template = self.env.get_template(template_name)

    def generate(self, report_data: ReportData, output_path: str = None,
                 output_dir: str = None, filename_pattern: str = None,
                 date_format: str = '%Y-%m-%d') -> str:
        """Generate Markdown report

        Args:
            report_data: ReportData object containing report content
            output_path: Output file path (optional, generates default if not specified)
            output_dir: Output directory from config (optional)
            filename_pattern: Filename pattern from config (e.g., "daily-report-{date}.md")
            date_format: Date format string for filename_pattern substitution

        Returns:
            Path to generated report file
        """
        # Generate output path if not specified
        if output_path is None:
            now = datetime.now()
            if filename_pattern and output_dir:
                # Support {date}, {timestamp}, {datetime} placeholders
                date_str = now.strftime(date_format)
                timestamp_str = now.strftime('%Y%m%d_%H%M%S')
                datetime_str = now.strftime('%Y-%m-%d_%H-%M-%S')
                filename = filename_pattern.replace('{date}', date_str)
                filename = filename.replace('{timestamp}', timestamp_str)
                filename = filename.replace('{datetime}', datetime_str)

                # Avoid overwriting existing files: append _1, _2, etc.
                base, ext = os.path.splitext(filename)
                candidate = os.path.join(output_dir, filename)
                counter = 1
                while os.path.exists(candidate):
                    filename = f"{base}_{counter}{ext}"
                    candidate = os.path.join(output_dir, filename)
                    counter += 1
                output_path = candidate
            else:
                # Fallback to timestamp-based naming
                timestamp = now.strftime('%Y%m%d_%H%M%S')
                output_path = f"daily-report-{timestamp}.md"

        # Ensure output directory exists
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)

        # Escape only file paths (user-controlled from git) to prevent markdown injection.
        # AI-generated content (overview, content, plans) is NOT escaped because
        # the AI is expected to produce markdown-formatted output.
        safe_details = []
        for detail in report_data.details:
            safe_detail = type(detail)(
                time=detail.time,
                content=detail.content,
                files=[escape_markdown(f) for f in detail.files]
            )
            safe_details.append(safe_detail)

        # Render template
        content = self.template.render(
            date=datetime.now().strftime('%Y-%m-%d'),
            generated_at=datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            overview=report_data.overview,
            details=safe_details,
            plans=report_data.plans
        )

        # Write to file with restricted permissions
        old_umask = os.umask(0o077)
        try:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(content)
        finally:
            os.umask(old_umask)

        return output_path
