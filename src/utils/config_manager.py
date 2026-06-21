import os
import re
import yaml
from typing import Any, Dict, Optional
from .security import is_allowed_env_var


class ConfigManager:
    """Manages configuration from YAML files and environment variables"""

    def __init__(self, config_path: str = None):
        """Initialize ConfigManager with optional config file path

        Args:
            config_path: Path to YAML configuration file
        """
        self.config = {}
        if config_path:
            self.config = self._load_config(config_path)

    def _load_config(self, config_path: str) -> Dict:
        """Load configuration from YAML file

        Args:
            config_path: Path to YAML configuration file

        Returns:
            Dictionary containing configuration

        Raises:
            FileNotFoundError: If config file doesn't exist
            yaml.YAMLError: If config file is invalid YAML
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Config file not found: {config_path}")

        with open(config_path, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)

        # Replace environment variable placeholders
        config = self._replace_env_vars(config)
        return config

    def _replace_env_vars(self, obj: Any) -> Any:
        """Recursively replace ${VAR} placeholders with environment variable values

        Args:
            obj: Configuration object (dict, list, or string)

        Returns:
            Object with environment variables replaced
        """
        if isinstance(obj, str):
            # Match ${VAR_NAME} pattern
            pattern = r'\$\{([^}]+)\}'
            matches = re.findall(pattern, obj)
            result = obj
            for var_name in matches:
                # Only allow whitelisted environment variables
                if not is_allowed_env_var(var_name):
                    raise ValueError(f"Environment variable not allowed: {var_name}")
                env_value = os.environ.get(var_name, '')
                result = result.replace(f'${{{var_name}}}', env_value)
            return result
        elif isinstance(obj, dict):
            return {key: self._replace_env_vars(value) for key, value in obj.items()}
        elif isinstance(obj, list):
            return [self._replace_env_vars(item) for item in obj]
        return obj

    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value using dot notation

        Args:
            key: Configuration key in dot notation (e.g., 'ai.default_provider')
            default: Default value if key doesn't exist

        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default

        return value

    def get_ai_config(self) -> Dict:
        """Get AI configuration section

        Returns:
            Dictionary containing AI configuration
        """
        return self.get("ai", {})

    def get_report_config(self) -> Dict:
        """Get report configuration section

        Returns:
            Dictionary containing report configuration
        """
        return self.get("report", {})

    def get_git_config(self) -> Dict:
        """Get Git configuration section

        Returns:
            Dictionary containing Git configuration
        """
        return self.get("git", {})

    def save_config(self, config_path: str = None):
        """Save current configuration to YAML file

        Args:
            config_path: Path to save config file. If None, raises ValueError.

        Raises:
            ValueError: If no config_path is provided.
        """
        path = config_path
        if path is None:
            raise ValueError("config_path is required to save configuration")

        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(self.config, f, default_flow_style=False, allow_unicode=True)
