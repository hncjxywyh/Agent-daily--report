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
