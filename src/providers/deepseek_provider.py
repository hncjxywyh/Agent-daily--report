from typing import Dict
from .openai_provider import OpenAIProvider


class DeepSeekProvider(OpenAIProvider):
    """DeepSeek API provider implementation (OpenAI-compatible)

    Inherits all functionality from OpenAIProvider, only overriding defaults.
    """

    def __init__(self, config: Dict):
        """Initialize DeepSeek provider

        Args:
            config: Configuration dictionary with 'api_key', 'model', etc.
                    Supports 'timeout' (default 60s) and 'max_retries' (default 3)

        Raises:
            ValueError: If api_key is not provided
        """
        if not config.get('api_key'):
            raise ValueError("DeepSeek API key is required")

        # Create a copy to avoid modifying the original config dict
        config = dict(config)
        config.setdefault('model', 'deepseek-chat')
        config.setdefault('base_url', 'https://api.deepseek.com/v1')

        super().__init__(config)
