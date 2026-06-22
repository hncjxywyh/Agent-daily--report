"""Tests for security overreach fixes"""
import os
import tempfile
import pytest
from src.utils.security import (
    validate_output_path,
    validate_config_path,
    validate_repo_path,
    validate_base_url,
    sanitize_error_message,
)


# ============================================================
# Path validation: allow absolute paths outside CWD
# ============================================================

def test_validate_output_path_allows_absolute_path_outside_cwd():
    """Test that absolute paths outside CWD are allowed (P2-2 fix)"""
    # Create a temp file in system temp dir (outside CWD)
    with tempfile.TemporaryDirectory() as tmpdir:
        output_path = os.path.join(tmpdir, "report.md")
        result = validate_output_path(output_path)
        assert os.path.isabs(result)
        assert result.endswith("report.md")


def test_validate_output_path_rejects_path_traversal():
    """Test that path traversal (../) is still rejected"""
    with pytest.raises(ValueError, match="traversal|invalid|dangerous"):
        # This is a path traversal attempt
        validate_output_path("../../etc/passwd")


def test_validate_output_path_allows_relative_path_in_cwd():
    """Test that relative paths in CWD still work"""
    result = validate_output_path("./report.md")
    assert os.path.isabs(result)
    assert result.endswith("report.md")


def test_validate_config_path_allows_absolute_path_outside_cwd():
    """Test that config paths outside CWD are allowed (P2-2 fix)"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, "config.yaml")
        # Create the file so it exists
        with open(config_path, 'w') as f:
            f.write("test: value")
        try:
            result = validate_config_path(config_path)
            assert os.path.isabs(result)
            assert result.endswith("config.yaml")
        finally:
            os.unlink(config_path)


def test_validate_config_path_rejects_path_traversal():
    """Test that config path traversal is still rejected"""
    with pytest.raises(ValueError, match="traversal|invalid|dangerous"):
        validate_config_path("../../etc/passwd.yaml")


def test_validate_config_path_still_requires_yaml_extension():
    """Test that config path still requires .yaml/.yml extension"""
    with tempfile.TemporaryDirectory() as tmpdir:
        config_path = os.path.join(tmpdir, "config.txt")
        with open(config_path, 'w') as f:
            f.write("test")
        try:
            with pytest.raises(ValueError, match="YAML"):
                validate_config_path(config_path)
        finally:
            os.unlink(config_path)


# ============================================================
# SSRF: allow_private_network config
# ============================================================

def test_validate_base_url_allows_private_network_when_enabled():
    """Test that private network URLs are allowed when allow_private_network=True (P2-4 fix)"""
    # This should NOT raise
    result = validate_base_url("http://192.168.1.100:8080", allow_private_network=True)
    assert "192.168.1.100" in result


def test_validate_base_url_allows_localhost_when_enabled():
    """Test that localhost is allowed when allow_private_network=True"""
    result = validate_base_url("http://localhost:8080", allow_private_network=True)
    assert "localhost" in result


def test_validate_base_url_blocks_private_network_by_default():
    """Test that private network is blocked by default (backward compatible)"""
    with pytest.raises(ValueError, match="private network|localhost"):
        validate_base_url("https://192.168.1.100")


def test_validate_base_url_blocks_localhost_by_default():
    """Test that localhost is blocked by default (backward compatible)"""
    with pytest.raises(ValueError, match="localhost"):
        validate_base_url("https://localhost")


def test_validate_base_url_allows_http_when_private_network_enabled():
    """Test that HTTP is allowed when allow_private_network=True (for local models)"""
    result = validate_base_url("http://127.0.0.1:11434", allow_private_network=True)
    assert "127.0.0.1" in result


def test_validate_base_url_still_requires_https_by_default():
    """Test that HTTPS is still required by default (backward compatible)"""
    with pytest.raises(ValueError, match="HTTPS"):
        validate_base_url("http://api.openai.com")


# ============================================================
# sanitize_error_message: don't over-redact file paths
# ============================================================

def test_sanitize_error_message_preserves_file_paths():
    """Test that file paths are NOT redacted (P2-3 fix)"""
    error = Exception("Config file not found: C:\\Users\\test\\config.yaml")
    result = sanitize_error_message(error)
    # Path should be preserved for debugging
    assert "config.yaml" in result
    assert "C:\\Users\\test" in result or "C:/Users/test" in result


def test_sanitize_error_message_preserves_unix_paths():
    """Test that Unix paths are NOT redacted"""
    error = Exception("Config file not found: /home/user/config.yaml")
    result = sanitize_error_message(error)
    assert "/home/user/config.yaml" in result


def test_sanitize_error_message_redacts_bearer_tokens():
    """Test that Bearer tokens are still redacted"""
    error = Exception("Request failed with Authorization: Bearer sk-abc123xyz456")
    result = sanitize_error_message(error)
    assert "sk-abc123xyz456" not in result
    assert "[REDACTED]" in result


def test_sanitize_error_message_redacts_api_keys():
    """Test that x-api-key values are still redacted"""
    error = Exception("Request failed: x-api-key: sk-ant-abc123def456")
    result = sanitize_error_message(error)
    assert "sk-ant-abc123def456" not in result
    assert "[REDACTED]" in result


def test_sanitize_error_message_accepts_string():
    """Test that sanitize_error_message also accepts string input"""
    result = sanitize_error_message("Error: Bearer sk-test123")
    assert "sk-test123" not in result
    assert "[REDACTED]" in result
