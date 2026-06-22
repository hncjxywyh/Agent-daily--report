"""Configuration schema validation for Daily Report Agent"""

from typing import Dict, Any


def validate_config(config: Dict[str, Any]) -> None:
    """Validate configuration structure and values

    Checks that required sections exist and values are within valid ranges.
    Provides clear error messages for misconfiguration.

    Args:
        config: Configuration dictionary to validate

    Raises:
        ValueError: If configuration is invalid, with a descriptive message
    """
    if not config:
        raise ValueError("Configuration is empty. Required section: 'ai'")

    # Validate ai section
    ai_config = config.get('ai')
    if not ai_config or not isinstance(ai_config, dict):
        raise ValueError("Missing or invalid 'ai' section in configuration")

    # Validate default_provider
    default_provider = ai_config.get('default_provider')
    if not default_provider:
        raise ValueError("Missing 'ai.default_provider' in configuration")

    # Validate providers section
    providers = ai_config.get('providers')
    if not providers or not isinstance(providers, dict):
        raise ValueError("Missing or invalid 'ai.providers' section in configuration")

    # Validate default_provider exists in providers
    if default_provider not in providers:
        raise ValueError(
            f"Default provider '{default_provider}' not found in 'ai.providers'. "
            f"Available: {list(providers.keys())}"
        )

    # Validate each provider has required fields
    for provider_name, provider_config in providers.items():
        if not isinstance(provider_config, dict):
            raise ValueError(f"Provider '{provider_name}' configuration must be a dictionary")

        # Only require api_key for the default provider; others can be empty
        # (user may only use one provider and leave others unconfigured)
        if provider_name == default_provider:
            if 'api_key' not in provider_config or not provider_config['api_key']:
                raise ValueError(f"Default provider '{provider_name}' is missing required 'api_key'")

        # Validate temperature range if present
        temperature = provider_config.get('temperature')
        if temperature is not None:
            if not isinstance(temperature, (int, float)):
                raise ValueError(f"Provider '{provider_name}' temperature must be a number")
            if temperature < 0 or temperature > 2:
                raise ValueError(
                    f"Provider '{provider_name}' temperature must be between 0 and 2, "
                    f"got {temperature}"
                )

        # Validate max_tokens if present
        max_tokens = provider_config.get('max_tokens')
        if max_tokens is not None:
            if not isinstance(max_tokens, int) or max_tokens <= 0:
                raise ValueError(
                    f"Provider '{provider_name}' max_tokens must be a positive integer"
                )

    # Validate git section if present
    git_config = config.get('git')
    if git_config and isinstance(git_config, dict):
        max_commits = git_config.get('max_commits')
        if max_commits is not None:
            if not isinstance(max_commits, int) or max_commits < 0:
                raise ValueError(
                    f"git.max_commits must be a non-negative integer, got {max_commits}"
                )

    # Validate report section if present
    report_config = config.get('report')
    if report_config and isinstance(report_config, dict):
        output_dir = report_config.get('output_dir')
        if output_dir is not None and not isinstance(output_dir, str):
            raise ValueError("report.output_dir must be a string")
