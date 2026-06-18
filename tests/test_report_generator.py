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
        assert "main.py" in content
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
