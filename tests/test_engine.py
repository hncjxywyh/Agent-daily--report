"""Tests for Engine config alignment (P0-3 fix)"""
import os
import tempfile
import yaml
from datetime import datetime
from unittest.mock import patch, MagicMock
from src.engine import Engine


def _create_config(config_content):
    """Helper to create a temporary config file"""
    f = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False, encoding='utf-8')
    yaml.dump(config_content, f)
    f.close()
    return f.name


@patch('src.engine.ReportGenerator')
@patch('src.engine.AIProcessor')
@patch('src.engine.GitExtractor')
def test_engine_passes_git_config_to_extractor(mock_git_cls, mock_ai_cls, mock_report_cls):
    """Test that git config (max_commits, include_merge_commits) is passed to GitExtractor (P0-3 fix)"""
    config_content = {
        "ai": {
            "default_provider": "openai",
            "providers": {"openai": {"api_key": "test-key", "model": "gpt-4"}}
        },
        "git": {
            "max_commits": 50,
            "include_merge_commits": False,
            "default_branch": "main"
        },
        "report": {
            "template": "default",
            "output_dir": "./reports"
        }
    }
    config_path = _create_config(config_content)

    try:
        mock_git_instance = MagicMock()
        mock_git_instance.extract_commits.return_value = []
        mock_git_cls.return_value = mock_git_instance

        mock_report_instance = MagicMock()
        mock_report_instance.generate.return_value = "output.md"
        mock_report_cls.return_value = mock_report_instance

        engine = Engine(config_path)
        engine.generate_report(
            repo_path="/some/repo",
            from_date=datetime(2024, 1, 1),
            to_date=datetime(2024, 1, 2)
        )

        # GitExtractor should receive git config parameters
        mock_git_cls.assert_called_once()
        call_args = mock_git_cls.call_args
        assert call_args[0][0] == "/some/repo"
        assert call_args[1].get('max_commits') == 50
        assert call_args[1].get('include_merge_commits') == False
    finally:
        os.unlink(config_path)


@patch('src.engine.ReportGenerator')
@patch('src.engine.AIProcessor')
@patch('src.engine.GitExtractor')
def test_engine_passes_extract_commits_config(mock_git_cls, mock_ai_cls, mock_report_cls):
    """Test that git config is passed to extract_commits call (P0-3 fix)"""
    config_content = {
        "ai": {
            "default_provider": "openai",
            "providers": {"openai": {"api_key": "test-key", "model": "gpt-4"}}
        },
        "git": {
            "max_commits": 100,
            "include_merge_commits": False
        },
        "report": {"template": "default", "output_dir": "./reports"}
    }
    config_path = _create_config(config_content)

    try:
        mock_git_instance = MagicMock()
        mock_git_instance.extract_commits.return_value = []
        mock_git_cls.return_value = mock_git_instance

        mock_report_instance = MagicMock()
        mock_report_instance.generate.return_value = "output.md"
        mock_report_cls.return_value = mock_report_instance

        engine = Engine(config_path)
        engine.generate_report(
            repo_path="/some/repo",
            from_date=datetime(2024, 1, 1),
            to_date=datetime(2024, 1, 2)
        )

        # extract_commits should be called with max_commits and include_merge_commits
        mock_git_instance.extract_commits.assert_called_once()
        call_kwargs = mock_git_instance.extract_commits.call_args[1]
        assert call_kwargs.get('max_commits') == 100
        assert call_kwargs.get('include_merge_commits') == False
    finally:
        os.unlink(config_path)


@patch('src.engine.ReportGenerator')
@patch('src.engine.AIProcessor')
@patch('src.engine.GitExtractor')
def test_engine_uses_report_output_config(mock_git_cls, mock_ai_cls, mock_report_cls):
    """Test that report output_dir and filename_pattern from config are used (P0-3 fix)"""
    config_content = {
        "ai": {
            "default_provider": "openai",
            "providers": {"openai": {"api_key": "test-key", "model": "gpt-4"}}
        },
        "git": {"max_commits": 100},
        "report": {
            "template": "default",
            "output_dir": "./my_reports",
            "filename_pattern": "daily-report-{date}.md",
            "date_format": "%Y-%m-%d"
        }
    }
    config_path = _create_config(config_content)

    try:
        mock_git_instance = MagicMock()
        mock_git_instance.extract_commits.return_value = []
        mock_git_cls.return_value = mock_git_instance

        mock_report_instance = MagicMock()
        mock_report_instance.generate.return_value = "output.md"
        mock_report_cls.return_value = mock_report_instance

        engine = Engine(config_path)
        engine.generate_report(
            repo_path="/some/repo",
            from_date=datetime(2024, 1, 1),
            to_date=datetime(2024, 1, 2)
        )

        # ReportGenerator.generate should receive output_dir and filename_pattern
        mock_report_instance.generate.assert_called_once()
        call_kwargs = mock_report_instance.generate.call_args[1]
        assert 'output_dir' in call_kwargs
        assert call_kwargs['output_dir'] == "./my_reports"
        assert 'filename_pattern' in call_kwargs
        assert call_kwargs['filename_pattern'] == "daily-report-{date}.md"
    finally:
        os.unlink(config_path)


@patch('src.engine.ReportGenerator')
@patch('src.engine.AIProcessor')
@patch('src.engine.GitExtractor')
def test_engine_uses_default_git_config_when_missing(mock_git_cls, mock_ai_cls, mock_report_cls):
    """Test that engine uses default git config values when config section is missing"""
    config_content = {
        "ai": {
            "default_provider": "openai",
            "providers": {"openai": {"api_key": "test-key", "model": "gpt-4"}}
        },
        "report": {"template": "default", "output_dir": "./reports"}
    }
    config_path = _create_config(config_content)

    try:
        mock_git_instance = MagicMock()
        mock_git_instance.extract_commits.return_value = []
        mock_git_cls.return_value = mock_git_instance

        mock_report_instance = MagicMock()
        mock_report_instance.generate.return_value = "output.md"
        mock_report_cls.return_value = mock_report_instance

        engine = Engine(config_path)
        engine.generate_report(
            repo_path="/some/repo",
            from_date=datetime(2024, 1, 1),
            to_date=datetime(2024, 1, 2)
        )

        # Should use defaults when git config is missing
        mock_git_cls.assert_called_once()
        call_kwargs = mock_git_cls.call_args[1]
        assert call_kwargs.get('max_commits') == 100  # default
        assert call_kwargs.get('include_merge_commits') == False  # default
    finally:
        os.unlink(config_path)
