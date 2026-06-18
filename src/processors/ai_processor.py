from dataclasses import dataclass
from typing import Dict, List, Optional
from ..providers.base import BaseProvider
from ..providers.openai_provider import OpenAIProvider
from ..providers.claude_provider import ClaudeProvider
from ..providers.deepseek_provider import DeepSeekProvider
from ..extractors.git_extractor import CommitInfo


@dataclass
class WorkDetail:
    """Data class for work detail item"""
    time: str
    content: str
    files: List[str]


@dataclass
class ReportData:
    """Data class for report data"""
    overview: str
    details: List[WorkDetail]
    plans: List[str]


class AIProcessor:
    """Processes Git commits using AI to generate report data"""

    def __init__(self, provider: str, config: Dict):
        """Initialize AI processor

        Args:
            provider: Provider name ('openai' or 'claude')
            config: Provider configuration dictionary
        """
        self.provider = self._create_provider(provider, config)

    def _create_provider(self, provider: str, config: Dict) -> BaseProvider:
        """Create AI provider instance

        Args:
            provider: Provider name
            config: Provider configuration

        Returns:
            Provider instance

        Raises:
            ValueError: If provider is not supported
        """
        providers = {
            'openai': OpenAIProvider,
            'claude': ClaudeProvider,
            'deepseek': DeepSeekProvider
        }

        if provider not in providers:
            raise ValueError(f"Unsupported provider: {provider}. Supported: {list(providers.keys())}")

        return providers[provider](config)

    def process(self, commits: List[CommitInfo], from_date: str, to_date: str) -> ReportData:
        """Process commits and generate report data

        Args:
            commits: List of CommitInfo objects
            from_date: Start date string
            to_date: End date string

        Returns:
            ReportData object
        """
        # Build prompt from commits
        prompt = self._build_prompt(commits, from_date, to_date)

        # Call AI API
        messages = [
            {"role": "user", "content": prompt}
        ]

        response = self.provider.chat(messages)

        # Parse response into ReportData
        return self._parse_response(response)

    def _build_prompt(self, commits: List[CommitInfo], from_date: str, to_date: str) -> str:
        """Build AI prompt from commit data

        Args:
            commits: List of CommitInfo objects
            from_date: Start date string
            to_date: End date string

        Returns:
            Formatted prompt string
        """
        # Format commit information
        commit_details = []
        for commit in commits:
            files_str = "\n  ".join(commit.files) if commit.files else "无文件变更"
            detail = f"""
时间: {commit.timestamp.strftime('%H:%M')}
提交: {commit.message}
作者: {commit.author}
修改文件:
  {files_str}
代码变更: +{commit.insertions} / -{commit.deletions}
"""
            commit_details.append(detail)

        commits_text = "\n---\n".join(commit_details)

        prompt = f"""请根据以下 Git 提交记录，生成一份工作日报。

时间范围: {from_date} 至 {to_date}

提交记录:
{commits_text}

请按照以下格式生成日报:

## 工作概述
(用 2-3 句话总结今天的主要工作内容)

## 详细工作内容
(按时间顺序列出每项工作，包含时间和具体内容)

### HH:MM - 工作标题
- 具体工作内容
- 修改的文件

## 明日计划
(根据今天的工作，推断明天可能的工作计划，列出 2-3 项)

请确保日报内容专业、简洁，适合向领导汇报工作。"""

        return prompt

    def _parse_response(self, response: str) -> ReportData:
        """Parse AI response into ReportData

        Args:
            response: AI response text

        Returns:
            ReportData object
        """
        lines = response.strip().split('\n')

        overview = ""
        details = []
        plans = []

        current_section = None
        current_detail = None

        for line in lines:
            line = line.strip()

            # Detect sections
            if line.startswith('## 工作概述'):
                current_section = 'overview'
                continue
            elif line.startswith('## 详细工作内容'):
                current_section = 'details'
                continue
            elif line.startswith('## 明日计划'):
                current_section = 'plans'
                continue

            # Parse content based on section
            if current_section == 'overview' and line:
                overview += line + "\n"

            elif current_section == 'details':
                # Check for time-based header (e.g., "### 10:30 - 标题")
                if line.startswith('### ') and ' - ' in line:
                    if current_detail:
                        details.append(current_detail)

                    parts = line[4:].split(' - ', 1)
                    current_detail = WorkDetail(
                        time=parts[0].strip(),
                        content=parts[1].strip() if len(parts) > 1 else "",
                        files=[]
                    )
                elif line.startswith('- ') and current_detail:
                    current_detail.content += "\n" + line

            elif current_section == 'plans' and line.startswith('- '):
                plans.append(line[2:].strip())

        # Add last detail if exists
        if current_detail:
            details.append(current_detail)

        # Clean up overview
        overview = overview.strip()

        # If parsing failed, create default structure
        if not overview:
            overview = "今日完成了代码开发和提交工作。"
        if not details:
            details = [WorkDetail(
                time="全天",
                content=response[:200] if len(response) > 200 else response,
                files=[]
            )]
        if not plans:
            plans = ["继续当前开发工作", "代码审查和优化"]

        return ReportData(
            overview=overview,
            details=details,
            plans=plans
        )
