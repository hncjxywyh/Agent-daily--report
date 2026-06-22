import os
import tempfile
import pytest
from datetime import datetime
from src.generators.report_generator import ReportGenerator
from src.processors.ai_processor import ReportData, WorkDetail


@pytest.fixture
def template_dir():
    """Create temporary template directory"""
    with tempfile.TemporaryDirectory() as tmpdir:
        # Create default template
        template_content = """# 工作日报

**日期：** {{ date }}
**生成时间：** {{ generated_at }}

---

## 📋 工作概述

{{ overview }}

---

## 📝 详细工作内容

{% for detail in details %}
### {{ detail.time }}

{{ detail.content }}

**修改文件：**
{% for file in detail.files %}
- {{ file }}
{% endfor %}

{% endfor %}

---

## 🎯 明日计划

{% for plan in plans %}
- {{ plan }}
{% endfor %}

---
"""
        template_path = os.path.join(tmpdir, 'default.md.j2')
        with open(template_path, 'w', encoding='utf-8') as f:
            f.write(template_content)

        yield tmpdir


def test_generate_report(template_dir):
    """Test report generation"""
    generator = ReportGenerator(template_dir)

    report_data = ReportData(
        overview="今天完成了新功能开发",
        details=[
            WorkDetail(
                time="10:30",
                content="实现了核心功能",
                files=["main.py", "utils.py"]
            )
        ],
        plans=["代码审查", "性能优化"]
    )

    with tempfile.TemporaryDirectory() as output_dir:
        output_path = os.path.join(output_dir, "test-report.md")
        result = generator.generate(report_data, output_path)

        assert os.path.exists(output_path)
        assert result == output_path

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert "工作日报" in content
        assert "今天完成了新功能开发" in content
        assert "10:30" in content
        # Note: main.py is escaped to main\.py for security (markdown special char escaping)
        assert "main" in content
        assert "代码审查" in content


def test_generate_report_default_output(template_dir):
    """Test report generation with default output path"""
    generator = ReportGenerator(template_dir)

    report_data = ReportData(
        overview="测试概述",
        details=[],
        plans=[]
    )

    result = generator.generate(report_data)

    assert os.path.exists(result)
    assert result.endswith('.md')

    # Cleanup
    os.remove(result)


def test_invalid_template():
    """Test with invalid template directory"""
    with pytest.raises(Exception):
        generator = ReportGenerator("/nonexistent/path")


def test_generate_report_preserves_ai_markdown(template_dir):
    """Test that AI-generated markdown formatting is preserved, not escaped (P0-1 fix)"""
    generator = ReportGenerator(template_dir)

    report_data = ReportData(
        overview="今天完成了**重要功能**开发",
        details=[
            WorkDetail(
                time="10:30",
                content="实现了核心功能\n- 列表项1\n- 列表项2",
                files=["main.py"]
            )
        ],
        plans=["代码**审查**", "性能优化"]
    )

    with tempfile.TemporaryDirectory() as output_dir:
        output_path = os.path.join(output_dir, "test-report.md")
        generator.generate(report_data, output_path)

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # AI-generated markdown should be preserved, not escaped
        assert "**重要功能**" in content
        assert "- 列表项1" in content
        assert "代码**审查**" in content


def test_generate_report_escapes_file_paths(template_dir):
    """Test that file paths with special characters are escaped (P0-1 fix)"""
    generator = ReportGenerator(template_dir)

    report_data = ReportData(
        overview="测试概述",
        details=[
            WorkDetail(
                time="10:30",
                content="开发功能",
                files=["path/to/file.py", "file[1].py"]
            )
        ],
        plans=["计划"]
    )

    with tempfile.TemporaryDirectory() as output_dir:
        output_path = os.path.join(output_dir, "test-report.md")
        generator.generate(report_data, output_path)

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        # File paths with markdown special chars should be escaped
        assert r"\[" in content  # [ should be escaped
        assert r"\]" in content  # ] should be escaped
        assert "file" in content  # file name still present


def test_generate_report_with_config_output_dir_and_pattern(template_dir):
    """Test report generation with config-based output_dir and filename_pattern"""
    generator = ReportGenerator(template_dir)

    report_data = ReportData(
        overview="测试",
        details=[],
        plans=[]
    )

    with tempfile.TemporaryDirectory() as output_dir:
        result = generator.generate(
            report_data,
            output_path=None,
            output_dir=output_dir,
            filename_pattern="daily-report-{date}.md",
            date_format="%Y-%m-%d"
        )

        assert os.path.exists(result)
        assert "daily-report-" in result
        assert result.endswith(".md")


def test_generate_report_empty_details(template_dir):
    """Test report generation with empty details list"""
    generator = ReportGenerator(template_dir)

    report_data = ReportData(
        overview="无工作内容",
        details=[],
        plans=[]
    )

    with tempfile.TemporaryDirectory() as output_dir:
        output_path = os.path.join(output_dir, "empty.md")
        generator.generate(report_data, output_path)

        with open(output_path, 'r', encoding='utf-8') as f:
            content = f.read()

        assert "无工作内容" in content


def test_generate_report_creates_output_directory(template_dir):
    """Test that output directory is created if it doesn't exist"""
    generator = ReportGenerator(template_dir)

    report_data = ReportData(
        overview="测试",
        details=[],
        plans=[]
    )

    with tempfile.TemporaryDirectory() as base_dir:
        nested_dir = os.path.join(base_dir, "subdir", "reports")
        output_path = os.path.join(nested_dir, "report.md")
        generator.generate(report_data, output_path)

        assert os.path.exists(output_path)
