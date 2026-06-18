import httpx
from typing import Dict, List
from .base import BaseProvider


class ClaudeProvider(BaseProvider):
    """Anthropic Claude API provider implementation"""

    def __init__(self, config: Dict):
        """Initialize Claude provider

        Args:
            config: Configuration dictionary with 'api_key', 'model', etc.
        """
        self.api_key = config.get('api_key')
        self.model = config.get('model', 'claude-3-sonnet-20240229')
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 2000)
        self.base_url = config.get('base_url', 'https://api.anthropic.com')

        if not self.api_key:
            raise ValueError("Anthropic API key is required")

    def chat(self, messages: List[Dict], model: str = None) -> str:
        """Send chat request to Claude API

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
            'x-api-key': self.api_key,
            'anthropic-version': '2023-06-01',
            'Content-Type': 'application/json'
        }

        # Convert messages format for Claude API
        # Claude expects 'user' and 'assistant' roles
        claude_messages = []
        for msg in messages:
            if msg['role'] in ['user', 'assistant']:
                claude_messages.append({
                    'role': msg['role'],
                    'content': msg['content']
                })

        payload = {
            'model': use_model,
            'messages': claude_messages,
            'max_tokens': self.max_tokens,
            'temperature': self.temperature
        }

        with httpx.Client() as client:
            response = client.post(
                f'{self.base_url}/v1/messages',
                headers=headers,
                json=payload,
                timeout=60.0
            )
            response.raise_for_status()

            data = response.json()
            return data['content'][0]['text']

    def get_default_model(self) -> str:
        """Get default model name

        Returns:
            Default model name
        """
        return self.model
