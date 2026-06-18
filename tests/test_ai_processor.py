import pytest
from datetime import datetime
from src.processors.ai_processor import AIProcessor, ReportData
from src.extractors.git_extractor import CommitInfo


def test_build_prompt():
    """Test prompt building from commit data"""
    commits = [
        CommitInfo(
            hash="abc123",
            author="Test User",
            email="test@example.com",
            message="Add new feature",
            timestamp=datetime(2024, 1, 15, 10, 30),
            files=["src/feature.py", "tests/test_feature.py"],
            insertions=100,
            deletions=10
        )
    ]

    processor = AIProcessor.__new__(AIProcessor)
    prompt = processor._build_prompt(commits, "2024-01-15", "2024-01-16")

    assert "Add new feature" in prompt
    assert "src/feature.py" in prompt
    assert "2024-01-15" in prompt


def test_parse_response():
    """Test parsing AI response into ReportData"""
    response_text = """
## 工作概述
今天完成了新功能的开发和测试。

## 详细工作内容
### 10:30 - 新功能开发
- 实现了核心功能
- 编写了单元测试

## 明日计划
- 代码审查
- 性能优化
"""

    processor = AIProcessor.__new__(AIProcessor)
    report_data = processor._parse_response(response_text)

    assert isinstance(report_data, ReportData)
    assert "新功能" in report_data.overview
    assert len(report_data.details) > 0
    assert len(report_data.plans) > 0


def test_report_data_structure():
    """Test ReportData data structure"""
    from src.processors.ai_processor import WorkDetail

    detail = WorkDetail(
        time="10:30",
        content="开发新功能",
        files=["main.py"]
    )

    report = ReportData(
        overview="今日工作概述",
        details=[detail],
        plans=["明天计划"]
    )

    assert report.overview == "今日工作概述"
    assert len(report.details) == 1
    assert report.details[0].time == "10:30"
    assert len(report.plans) == 1
