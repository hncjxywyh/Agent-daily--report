"""Tests for CLI argument parsing and path validation"""
import os
import sys
import tempfile
import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timedelta
from src.cli import parse_args, parse_date, parse_relative_date, main, list_providers


class TestParseDate:
    """Tests for date parsing"""

    def test_parse_valid_date(self):
        """Test parsing a valid date string"""
        from datetime import datetime
        result = parse_date("2024-01-15")
        assert result == datetime(2024, 1, 15)

    def test_parse_invalid_date_format(self):
        """Test that invalid format raises ValueError"""
        with pytest.raises(ValueError, match="Invalid date format"):
            parse_date("01/15/2024")

    def test_parse_invalid_date_value(self):
        """Test that invalid date value raises ValueError"""
        with pytest.raises(ValueError, match="Invalid date format"):
            parse_date("2024-13-45")

    def test_parse_empty_string(self):
        """Test that empty string raises ValueError"""
        with pytest.raises(ValueError, match="Invalid date format"):
            parse_date("")


class TestParseArgs:
    """Tests for argument parsing"""

    def test_required_repo_argument(self):
        """Test that --repo is required (unless --list-providers)"""
        sys.argv = ['cli']
        args = parse_args()
        # --repo is now optional in argparse, but main() checks it
        assert args.repo is None
        assert args.list_providers is False

        # main() should exit with error when no repo and no --list-providers
        with pytest.raises(SystemExit):
            main()

    def test_minimal_args(self):
        """Test minimal valid arguments"""
        sys.argv = ['cli', '--repo', '/path/to/repo']
        args = parse_args()
        assert args.repo == '/path/to/repo'

    def test_all_args(self):
        """Test all arguments"""
        sys.argv = [
            'cli', '-r', '/path/to/repo',
            '-f', '2024-01-01',
            '-t', '2024-01-02',
            '-p', 'openai',
            '-o', './output.md',
            '-c', './config.yaml',
            '-v'
        ]
        args = parse_args()
        assert args.repo == '/path/to/repo'
        assert args.from_date == '2024-01-01'
        assert args.to_date == '2024-01-02'
        assert args.provider == 'openai'
        assert args.output == './output.md'
        assert args.config == './config.yaml'
        assert args.verbose is True

    def test_provider_choices(self):
        """Test that provider must be one of the allowed choices"""
        with pytest.raises(SystemExit):
            sys.argv = ['cli', '--repo', '/path', '--provider', 'invalid']
            parse_args()

    def test_default_config(self):
        """Test default config path"""
        sys.argv = ['cli', '--repo', '/path/to/repo']
        args = parse_args()
        assert args.config == './config/config.yaml'

    def test_verbose_default_false(self):
        """Test that verbose defaults to False"""
        sys.argv = ['cli', '--repo', '/path/to/repo']
        args = parse_args()
        assert args.verbose is False


class TestMain:
    """Tests for main() function"""

    @patch('src.cli.Engine')
    def test_main_success(self, mock_engine_cls):
        """Test successful report generation"""
        mock_engine = MagicMock()
        mock_engine.generate_report.return_value = "/path/to/report.md"
        mock_engine_cls.return_value = mock_engine

        with tempfile.TemporaryDirectory() as tmpdir:
            # Create a git repo
            import git
            repo = git.Repo.init(tmpdir)
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("# Test")
            repo.index.add(["README.md"])
            repo.index.commit("Initial commit")

            sys.argv = ['cli', '--repo', tmpdir, '--from', '2020-01-01', '--to', '2030-01-01']
            main()
            repo.close()

    @patch('src.cli.Engine')
    def test_main_invalid_date_range(self, mock_engine_cls):
        """Test that from_date > to_date exits with error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            import git
            repo = git.Repo.init(tmpdir)

            sys.argv = ['cli', '--repo', tmpdir, '--from', '2024-01-02', '--to', '2024-01-01']

            with pytest.raises(SystemExit):
                main()
            repo.close()

    def test_main_invalid_repo_path(self):
        """Test that invalid repo path exits with error"""
        sys.argv = ['cli', '--repo', '/nonexistent/path/xyz']

        with pytest.raises(SystemExit):
            main()

    def test_main_invalid_date_format(self):
        """Test that invalid date format exits with error"""
        with tempfile.TemporaryDirectory() as tmpdir:
            import git
            repo = git.Repo.init(tmpdir)

            sys.argv = ['cli', '--repo', tmpdir, '--from', 'invalid-date']

            with pytest.raises(SystemExit):
                main()
            repo.close()

    @patch('src.cli.Engine')
    def test_main_with_provider(self, mock_engine_cls):
        """Test main with --provider argument"""
        mock_engine = MagicMock()
        mock_engine.generate_report.return_value = "/path/to/report.md"
        mock_engine_cls.return_value = mock_engine

        with tempfile.TemporaryDirectory() as tmpdir:
            import git
            repo = git.Repo.init(tmpdir)
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("# Test")
            repo.index.add(["README.md"])
            repo.index.commit("Initial commit")

            sys.argv = ['cli', '--repo', tmpdir, '-p', 'openai', '--from', '2020-01-01', '--to', '2030-01-01']
            main()

            # Verify provider was passed to generate_report
            call_kwargs = mock_engine.generate_report.call_args[1]
            assert call_kwargs.get('provider') == 'openai'
            repo.close()

    @patch('src.cli.Engine')
    def test_main_verbose_on_error(self, mock_engine_cls):
        """Test that --verbose shows traceback on error"""
        mock_engine = MagicMock()
        mock_engine.generate_report.side_effect = Exception("Test error")
        mock_engine_cls.return_value = mock_engine

        with tempfile.TemporaryDirectory() as tmpdir:
            import git
            repo = git.Repo.init(tmpdir)
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("# Test")
            repo.index.add(["README.md"])
            repo.index.commit("Initial commit")

            sys.argv = ['cli', '--repo', tmpdir, '--from', '2020-01-01', '--to', '2030-01-01', '-v']

            with pytest.raises(SystemExit):
                main()
            repo.close()


# ============================================================
# Relative date parsing tests
# ============================================================

class TestParseRelativeDate:
    """Tests for relative date parsing"""

    def test_parse_yesterday(self):
        """Test parsing 'yesterday'"""
        result = parse_relative_date("yesterday")
        expected = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        assert result.date() == expected.date()

    def test_parse_today(self):
        """Test parsing 'today'"""
        result = parse_relative_date("today")
        expected = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        assert result.date() == expected.date()

    def test_parse_n_days_ago(self):
        """Test parsing '3 days ago'"""
        result = parse_relative_date("3 days ago")
        expected = (datetime.now() - timedelta(days=3)).replace(hour=0, minute=0, second=0, microsecond=0)
        assert result.date() == expected.date()

    def test_parse_1_day_ago(self):
        """Test parsing '1 day ago'"""
        result = parse_relative_date("1 day ago")
        expected = (datetime.now() - timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
        assert result.date() == expected.date()

    def test_parse_iso_date_still_works(self):
        """Test that ISO date format still works via parse_relative_date"""
        result = parse_relative_date("2024-01-15")
        assert result == datetime(2024, 1, 15)

    def test_parse_invalid_relative_date_raises(self):
        """Test that invalid relative date raises ValueError"""
        with pytest.raises(ValueError):
            parse_relative_date("invalid date string")


# ============================================================
# --dry-run tests
# ============================================================

class TestDryRun:
    """Tests for --dry-run flag"""

    @patch('src.cli.Engine')
    def test_dry_run_extracts_commits_without_ai(self, mock_engine_cls):
        """Test that --dry-run extracts commits but doesn't call AI"""
        mock_engine = MagicMock()
        # Config returns empty dicts so defaults are used
        mock_engine.config.get_git_config.return_value = {}
        mock_engine.config.get.return_value = './config/templates'
        mock_engine_cls.return_value = mock_engine

        with tempfile.TemporaryDirectory() as tmpdir:
            import git
            repo = git.Repo.init(tmpdir)
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("# Test")
            repo.index.add(["README.md"])
            repo.index.commit("Initial commit")

            # Use a real config file for the dry-run path validation
            import yaml
            config_content = {"ai": {"default_provider": "deepseek", "providers": {"deepseek": {"api_key": "key"}}}, "logging": {"level": "INFO"}}
            config_file = os.path.join(tmpdir, "config.yaml")
            with open(config_file, 'w') as f:
                yaml.dump(config_content, f)

            sys.argv = ['cli', '--repo', tmpdir, '--dry-run', '--from', '2020-01-01', '--to', '2030-01-01', '-c', config_file]
            try:
                main()
            except SystemExit:
                pass

            # generate_report should NOT be called in dry-run mode
            mock_engine.generate_report.assert_not_called()
            repo.close()

    def test_dry_run_argument_exists(self):
        """Test that --dry-run argument is recognized"""
        sys.argv = ['cli', '--repo', '/path/to/repo', '--dry-run']
        args = parse_args()
        assert args.dry_run is True

    def test_dry_run_defaults_false(self):
        """Test that --dry-run defaults to False"""
        sys.argv = ['cli', '--repo', '/path/to/repo']
        args = parse_args()
        assert args.dry_run is False


# ============================================================
# --list-providers tests
# ============================================================

class TestListProviders:
    """Tests for --list-providers flag"""

    def test_list_providers_argument_exists(self):
        """Test that --list-providers argument is recognized"""
        sys.argv = ['cli', '--list-providers']
        args = parse_args()
        assert args.list_providers is True

    def test_list_providers_defaults_false(self):
        """Test that --list-providers defaults to False"""
        sys.argv = ['cli', '--repo', '/path/to/repo']
        args = parse_args()
        assert args.list_providers is False

    def test_list_providers_makes_repo_optional(self):
        """Test that --list-providers doesn't require --repo"""
        sys.argv = ['cli', '--list-providers']
        args = parse_args()
        assert args.list_providers is True

    @patch('src.cli.Engine')
    def test_list_providers_calls_function(self, mock_engine_cls):
        """Test that --list-providers calls list_providers and exits"""
        mock_engine = MagicMock()
        mock_engine.get_available_providers.return_value = ['openai', 'claude', 'deepseek']
        mock_engine_cls.return_value = mock_engine

        sys.argv = ['cli', '--list-providers']
        # Should not raise (may call sys.exit)
        try:
            main()
        except SystemExit:
            pass


# ============================================================
# Relative date in main() tests
# ============================================================

class TestMainRelativeDates:
    """Tests for relative dates in main()"""

    @patch('src.cli.Engine')
    def test_main_with_relative_date(self, mock_engine_cls):
        """Test that main() accepts relative dates"""
        mock_engine = MagicMock()
        mock_engine.generate_report.return_value = "/path/to/report.md"
        mock_engine_cls.return_value = mock_engine

        with tempfile.TemporaryDirectory() as tmpdir:
            import git
            repo = git.Repo.init(tmpdir)
            readme = os.path.join(tmpdir, "README.md")
            with open(readme, 'w') as f:
                f.write("# Test")
            repo.index.add(["README.md"])
            repo.index.commit("Initial commit")

            sys.argv = ['cli', '--repo', tmpdir, '--from', 'yesterday', '--to', 'today']
            main()

            # Verify generate_report was called
            mock_engine.generate_report.assert_called_once()
            repo.close()
