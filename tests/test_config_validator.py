"""Tests for config validator module"""
import pytest
from src.utils.config_validator import validate_config


def test_validate_config_valid():
    """Test that a valid config passes validation"""
    config = {
        "ai": {
            "default_provider": "openai",
            "providers": {
                "openai": {
                    "api_key": "test-key",
                    "model": "gpt-4",
                    "temperature": 0.7,
                    "max_tokens": 2000
                }
            }
        },
        "report": {
            "output_dir": "./reports"
        },
        "git": {
            "max_commits": 100
        }
    }
    # Should not raise
    validate_config(config)


def test_validate_config_missing_ai_section():
    """Test that missing ai section raises error"""
    config = {"report": {}}
    with pytest.raises(ValueError, match="ai"):
        validate_config(config)


def test_validate_config_missing_default_provider():
    """Test that missing default_provider raises error"""
    config = {"ai": {"providers": {}}}
    with pytest.raises(ValueError, match="default_provider"):
        validate_config(config)


def test_validate_config_missing_providers():
    """Test that missing providers section raises error"""
    config = {"ai": {"default_provider": "openai"}}
    with pytest.raises(ValueError, match="providers"):
        validate_config(config)


def test_validate_config_default_provider_not_in_providers():
    """Test that default_provider not in providers raises error"""
    config = {
        "ai": {
            "default_provider": "claude",
            "providers": {
                "openai": {"api_key": "key"}
            }
        }
    }
    with pytest.raises(ValueError, match="claude"):
        validate_config(config)


def test_validate_config_provider_missing_api_key():
    """Test that provider without api_key raises error"""
    config = {
        "ai": {
            "default_provider": "openai",
            "providers": {
                "openai": {"model": "gpt-4"}
            }
        }
    }
    with pytest.raises(ValueError, match="api_key"):
        validate_config(config)


def test_validate_config_invalid_temperature():
    """Test that temperature out of range raises error"""
    config = {
        "ai": {
            "default_provider": "openai",
            "providers": {
                "openai": {
                    "api_key": "key",
                    "temperature": 2.5
                }
            }
        }
    }
    with pytest.raises(ValueError, match="temperature"):
        validate_config(config)


def test_validate_config_negative_max_commits():
    """Test that negative max_commits raises error"""
    config = {
        "ai": {
            "default_provider": "openai",
            "providers": {
                "openai": {"api_key": "key"}
            }
        },
        "git": {
            "max_commits": -1
        }
    }
    with pytest.raises(ValueError, match="max_commits"):
        validate_config(config)


def test_validate_config_empty_config():
    """Test that empty config raises error"""
    with pytest.raises(ValueError, match="ai"):
        validate_config({})


def test_validate_config_minimal_valid():
    """Test that minimal valid config passes"""
    config = {
        "ai": {
            "default_provider": "deepseek",
            "providers": {
                "deepseek": {"api_key": "key"}
            }
        }
    }
    validate_config(config)
