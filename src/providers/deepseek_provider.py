import httpx
from typing import Dict, List
from .base import BaseProvider


class DeepSeekProvider(BaseProvider):
    """DeepSeek API provider implementation (OpenAI-compatible)"""

    def __init__(self, config: Dict):
        """Initialize DeepSeek provider

        Args:
            config: Configuration dictionary with 'api_key', 'model', etc.
        """
        self.api_key = config.get('api_key')
        self.model = config.get('model', 'deepseek-chat')
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 2000)
        self.base_url = config.get('base_url', 'https://api.deepseek.com/v1')

        if not self.api_key:
            raise ValueError("DeepSeek API key is required")

    def chat(self, messages: List[Dict], model: str = None) -> str:
        """Send chat request to DeepSeek API

        Args:
            messages: List of message dictionaries
            model: Model name override

        Returns:
            AI response text

        Raises:
            Exception: If API call fails
        """
        use_model = model or self.model

        headers = {
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        }

        payload = {
            'model': use_model,
            'messages': messages,
            'temperature': self.temperature,
            'max_tokens': self.max_tokens
        }

        with httpx.Client() as client:
            response = client.post(
                f'{self.base_url}/chat/completions',
                headers=headers,
                json=payload,
                timeout=60.0
            )
            response.raise_for_status()

            data = response.json()
            return data['choices'][0]['message']['content']

    def get_default_model(self) -> str:
        """Get default model name

        Returns:
            Default model name
        """
        return self.model
