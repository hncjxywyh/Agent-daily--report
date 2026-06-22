"""Security utilities for input validation and sanitization"""

import os
import re
from urllib.parse import urlparse
from typing import Union


def validate_base_url(url: str, allow_private_network: bool = False) -> str:
    """Validate and sanitize base URL to prevent SSRF attacks

    Args:
        url: URL string to validate
        allow_private_network: If True, allow HTTP, localhost, and private IP
            addresses (for self-hosted/local models like vLLM, Ollama).
            Defaults to False for backward compatibility.

    Returns:
        Validated URL string

    Raises:
        ValueError: If URL is invalid or points to blocked address
    """
    parsed = urlparse(url)

    # Scheme validation
    if allow_private_network:
        # Allow both HTTP and HTTPS for local/private network models
        if parsed.scheme not in ('https', 'http'):
            raise ValueError(f"base_url must use HTTP or HTTPS: {url}")
    else:
        # Default: require HTTPS only
        if parsed.scheme not in ('https',):
            raise ValueError(f"base_url must use HTTPS: {url}")

    # If private network is allowed, skip all host checks
    if allow_private_network:
        return url

    # Block localhost and internal addresses
    blocked_hosts = ('localhost', '127.0.0.1', '0.0.0.0', '::1', '0:0:0:0:0:0:0:1')
    if parsed.hostname and parsed.hostname.lower() in blocked_hosts:
        raise ValueError(f"base_url must not point to localhost: {url}")

    # Block private IP ranges (basic check)
    if parsed.hostname:
        ip_pattern = r'^(\d{1,3}\.){3}\d{1,3}$'
        if re.match(ip_pattern, parsed.hostname):
            parts = parsed.hostname.split('.')
            # Block 10.x.x.x, 172.16-31.x.x, 192.168.x.x
            if (parts[0] == '10' or
                (parts[0] == '172' and 16 <= int(parts[1]) <= 31) or
                (parts[0] == '192' and parts[1] == '168')):
                raise ValueError(f"base_url must not point to private network: {url}")

    return url


def _is_path_traversal(path: str) -> bool:
    """Check if path contains path traversal patterns

    Detects '../' sequences that could escape intended directories.

    Args:
        path: Path string to check

    Returns:
        True if path traversal is detected
    """
    # Check for ../ in the path (before resolving)
    if '..' in path.replace('\\', '/').split('/'):
        return True
    return False


def validate_output_path(output_path: str) -> str:
    """Validate output path, allowing absolute paths but blocking traversal

    Allows absolute paths outside the current working directory for user
    convenience (e.g., --output /home/user/reports/report.md).
    Only blocks path traversal attacks (../ sequences).

    Args:
        output_path: Path string to validate

    Returns:
        Resolved absolute path

    Raises:
        ValueError: If path contains path traversal patterns
    """
    if _is_path_traversal(output_path):
        raise ValueError(f"Output path contains invalid path traversal: {output_path}")

    resolved = os.path.realpath(output_path)
    return resolved


def validate_config_path(config_path: str) -> str:
    """Validate config file path, allowing absolute paths but blocking traversal

    Allows absolute paths outside the current working directory.
    Only blocks path traversal attacks (../ sequences).

    Args:
        config_path: Path string to validate

    Returns:
        Resolved absolute path

    Raises:
        ValueError: If path contains path traversal or is not YAML format
    """
    if _is_path_traversal(config_path):
        raise ValueError(f"Config path contains invalid path traversal: {config_path}")

    resolved = os.path.realpath(config_path)

    # Check file extension
    if not resolved.endswith(('.yaml', '.yml')):
        raise ValueError(f"Config file must be YAML format (.yaml or .yml): {config_path}")

    return resolved


def validate_repo_path(repo_path: str) -> str:
    """Validate Git repository path

    Args:
        repo_path: Path string to validate

    Returns:
        Resolved absolute path

    Raises:
        ValueError: If path is invalid or not a Git repository
    """
    resolved = os.path.realpath(repo_path)

    if not os.path.exists(resolved):
        raise ValueError(f"Repository path does not exist: {repo_path}")

    if not os.path.isdir(resolved):
        raise ValueError(f"Repository path must be a directory: {repo_path}")

    # Check for .git directory
    git_dir = os.path.join(resolved, '.git')
    if not os.path.exists(git_dir):
        raise ValueError(f"Not a valid Git repository (missing .git directory): {repo_path}")

    return resolved


def sanitize_error_message(error: Union[Exception, str]) -> str:
    """Sanitize error message to prevent sensitive information leakage

    Only redacts API keys and authentication tokens. File paths are
    preserved for debugging purposes.

    Args:
        error: Exception object or string

    Returns:
        Sanitized error message string
    """
    error_str = str(error)

    # Redact potential API keys (Bearer tokens, API keys in headers)
    error_str = re.sub(r'Bearer\s+[A-Za-z0-9\-._~+/]+=*', 'Bearer [REDACTED]', error_str)
    error_str = re.sub(r'x-api-key:\s*[A-Za-z0-9\-._~+/]+=*', 'x-api-key: [REDACTED]', error_str)
    error_str = re.sub(r'Authorization:\s*Bearer\s+[A-Za-z0-9\-._~+/]+=*', 'Authorization: Bearer [REDACTED]', error_str)

    # Redact common API key patterns (sk-..., sk-ant-..., etc.)
    error_str = re.sub(r'sk-[A-Za-z0-9\-]{20,}', '[API_KEY_REDACTED]', error_str)
    error_str = re.sub(r'sk-ant-[A-Za-z0-9\-]{20,}', '[API_KEY_REDACTED]', error_str)

    # Note: File paths are NOT redacted - they are needed for debugging

    return error_str


# Allowed environment variables for config substitution
ALLOWED_ENV_VARS = {
    'OPENAI_API_KEY',
    'ANTHROPIC_API_KEY',
    'DEEPSEEK_API_KEY',
    'AI_API_KEY',
    'API_KEY',
    'OPENAI_BASE_URL',
    'ANTHROPIC_BASE_URL',
    'DEEPSEEK_BASE_URL',
    'AI_BASE_URL',
}


def is_allowed_env_var(var_name: str) -> bool:
    """Check if environment variable is in allowed list

    Args:
        var_name: Environment variable name

    Returns:
        True if variable is allowed
    """
    return var_name in ALLOWED_ENV_VARS
