import os
import pytest
import tempfile
import yaml
from src.utils.config_manager import ConfigManager


def test_load_config_from_file():
    """Test loading configuration from YAML file"""
    config_content = {
        "ai": {
            "default_provider": "openai",
            "providers": {
                "openai": {
                    "api_key": "test-key",
                    "model": "gpt-3.5-turbo"
                }
            }
        },
        "report": {
            "output_dir": "./reports"
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        assert manager.get("ai.default_provider") == "openai"
        assert manager.get("ai.providers.openai.model") == "gpt-3.5-turbo"
        assert manager.get("report.output_dir") == "./reports"
    finally:
        os.unlink(config_path)


def test_load_config_with_env_vars():
    """Test that environment variables override config values"""
    os.environ["OPENAI_API_KEY"] = "env-api-key"

    config_content = {
        "ai": {
            "providers": {
                "openai": {
                    "api_key": "${OPENAI_API_KEY}",
                    "model": "gpt-3.5-turbo"
                }
            }
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        assert manager.get("ai.providers.openai.api_key") == "env-api-key"
    finally:
        os.unlink(config_path)
        del os.environ["OPENAI_API_KEY"]


def test_get_default_value():
    """Test getting default value when key doesn't exist"""
    config_content = {"ai": {"default_provider": "openai"}}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        assert manager.get("nonexistent.key", "default") == "default"
    finally:
        os.unlink(config_path)


def test_get_ai_config():
    """Test getting AI configuration"""
    config_content = {
        "ai": {
            "default_provider": "openai",
            "providers": {
                "openai": {
                    "api_key": "test-key",
                    "model": "gpt-3.5-turbo"
                }
            }
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        ai_config = manager.get_ai_config()
        assert ai_config["default_provider"] == "openai"
        assert "openai" in ai_config["providers"]
    finally:
        os.unlink(config_path)


# ============================================================
# Environment variable whitelist tests
# ============================================================

def test_env_var_whitelist_allows_api_keys():
    """Test that API key env vars are allowed"""
    os.environ["OPENAI_API_KEY"] = "sk-test"
    os.environ["DEEPSEEK_API_KEY"] = "sk-ds-test"

    config_content = {
        "ai": {
            "providers": {
                "openai": {"api_key": "${OPENAI_API_KEY}"},
                "deepseek": {"api_key": "${DEEPSEEK_API_KEY}"}
            }
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        assert manager.get("ai.providers.openai.api_key") == "sk-test"
        assert manager.get("ai.providers.deepseek.api_key") == "sk-ds-test"
    finally:
        os.unlink(config_path)
        del os.environ["OPENAI_API_KEY"]
        del os.environ["DEEPSEEK_API_KEY"]


def test_env_var_whitelist_rejects_disallowed_var():
    """Test that non-whitelisted env vars raise ValueError"""
    config_content = {
        "test": "${PATH}"
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        with pytest.raises(ValueError, match="not allowed"):
            ConfigManager(config_path)
    finally:
        os.unlink(config_path)


def test_env_var_whitelist_allows_base_urls():
    """Test that BASE_URL env vars are allowed"""
    os.environ["OPENAI_BASE_URL"] = "https://custom.api.com/v1"

    config_content = {
        "ai": {
            "providers": {
                "openai": {"base_url": "${OPENAI_BASE_URL}"}
            }
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        assert manager.get("ai.providers.openai.base_url") == "https://custom.api.com/v1"
    finally:
        os.unlink(config_path)
        del os.environ["OPENAI_BASE_URL"]


def test_env_var_missing_defaults_to_empty():
    """Test that missing env var (but whitelisted) defaults to empty string"""
    # OPENAI_API_KEY is whitelisted; if not set, it should default to empty
    if "OPENAI_API_KEY" in os.environ:
        original = os.environ["OPENAI_API_KEY"]
        del os.environ["OPENAI_API_KEY"]
    else:
        original = None

    config_content = {
        "ai": {
            "providers": {
                "openai": {"api_key": "${OPENAI_API_KEY}"}
            }
        }
    }

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        assert manager.get("ai.providers.openai.api_key") == ""
    finally:
        os.unlink(config_path)
        if original is not None:
            os.environ["OPENAI_API_KEY"] = original


# ============================================================
# Additional config manager tests
# ============================================================

def test_get_report_config():
    """Test getting report configuration"""
    config_content = {"report": {"output_dir": "./reports", "template": "default"}}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        report_config = manager.get_report_config()
        assert report_config["output_dir"] == "./reports"
    finally:
        os.unlink(config_path)


def test_get_git_config():
    """Test getting git configuration"""
    config_content = {"git": {"max_commits": 50, "include_merge_commits": False}}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        git_config = manager.get_git_config()
        assert git_config["max_commits"] == 50
    finally:
        os.unlink(config_path)


def test_config_file_not_found():
    """Test that missing config file raises FileNotFoundError"""
    with pytest.raises(FileNotFoundError):
        ConfigManager("/nonexistent/config.yaml")


def test_config_with_no_path():
    """Test ConfigManager with no config path (empty config)"""
    manager = ConfigManager(None)
    assert manager.get("any.key", "default") == "default"


def test_get_nested_key():
    """Test deeply nested key access"""
    config_content = {"a": {"b": {"c": {"d": "value"}}}}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
        yaml.dump(config_content, f)
        config_path = f.name

    try:
        manager = ConfigManager(config_path)
        assert manager.get("a.b.c.d") == "value"
        assert manager.get("a.b.c.e", "fallback") == "fallback"
    finally:
        os.unlink(config_path)


def test_save_config_writes_yaml():
    """Test that save_config writes config back to YAML file"""
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = os.path.join(tmpdir, "config.yaml")
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write("ai:\n  default_provider: deepseek\n")

        manager = ConfigManager(config_file)
        manager.config["ai"]["default_provider"] = "openai"
        manager.save_config(config_file)

        # Reload and verify
        manager2 = ConfigManager(config_file)
        assert manager2.get("ai.default_provider") == "openai"


def test_save_config_preserves_structure():
    """Test that save_config preserves nested structure"""
    import tempfile
    with tempfile.TemporaryDirectory() as tmpdir:
        config_file = os.path.join(tmpdir, "config.yaml")
        with open(config_file, 'w', encoding='utf-8') as f:
            f.write("ai:\n  default_provider: deepseek\n  providers:\n    deepseek:\n      model: deepseek-chat\n")

        manager = ConfigManager(config_file)
        manager.config["ai"]["providers"]["deepseek"]["temperature"] = 0.5
        manager.save_config(config_file)

        manager2 = ConfigManager(config_file)
        assert manager2.get("ai.providers.deepseek.temperature") == 0.5
        assert manager2.get("ai.providers.deepseek.model") == "deepseek-chat"
