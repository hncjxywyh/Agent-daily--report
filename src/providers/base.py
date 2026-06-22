from abc import ABC, abstractmethod
from typing import Dict, List, Generator


class BaseProvider(ABC):
    """Abstract base class for AI providers"""

    def __init__(self, config: Dict):
        """Initialize provider with configuration

        Args:
            config: Provider configuration dictionary
        """
        pass

    @abstractmethod
    def chat(self, messages: List[Dict], model: str = None) -> str:
        """Send chat request to AI provider

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            model: Model name to use (optional, uses default if not specified)

        Returns:
            AI response as string

        Raises:
            ProviderError: If API call fails (see subclasses for specific errors)
        """
        pass

    def chat_stream(self, messages: List[Dict], model: str = None) -> Generator[str, None, None]:
        """Send chat request with streaming response

        Override in subclasses that support streaming.

        Args:
            messages: List of message dictionaries with 'role' and 'content'
            model: Model name to use (optional)

        Yields:
            Chunks of response text as they arrive

        Raises:
            ProviderError: If API call fails
        """
        # Default: fall back to non-streaming, yield entire response at once
        yield self.chat(messages, model)

    def get_default_model(self) -> str:
        """Get default model name

        Returns:
            Default model name string
        """
        return getattr(self, 'model', '')
