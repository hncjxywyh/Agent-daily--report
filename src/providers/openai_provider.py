import time
import json
import httpx
from typing import Dict, List, Optional, Generator
from .base import BaseProvider
from .exceptions import (
    ProviderError, AuthenticationError, RateLimitError,
    NetworkError, ResponseParseError
)
from ..utils.security import validate_base_url, sanitize_error_message


class OpenAIProvider(BaseProvider):
    """OpenAI API provider implementation"""

    def __init__(self, config: Dict):
        """Initialize OpenAI provider

        Args:
            config: Configuration dictionary with 'api_key', 'model', etc.
                    Supports 'timeout' (default 60s) and 'max_retries' (default 3)

        Raises:
            ValueError: If api_key is not provided
        """
        self.api_key = config.get('api_key')
        self.model = config.get('model', 'gpt-3.5-turbo')
        self.temperature = config.get('temperature', 0.7)
        self.max_tokens = config.get('max_tokens', 2000)
        self.base_url = config.get('base_url', 'https://api.openai.com/v1')
        self.timeout = config.get('timeout', 60.0)
        self.max_retries = config.get('max_retries', 3)
        self.allow_private_network = config.get('allow_private_network', False)

        if not self.api_key:
            raise ValueError("OpenAI API key is required")

        # Validate base URL to prevent SSRF
        self.base_url = validate_base_url(self.base_url, allow_private_network=self.allow_private_network)

        # Create a persistent httpx.Client for connection pool reuse
        self._client = httpx.Client(timeout=self.timeout)

    def close(self):
        """Close the HTTP client and release resources"""
        if hasattr(self, '_client') and not self._client.is_closed:
            self._client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()

    def __del__(self):
        try:
            self.close()
        except Exception:
            pass

    def chat(self, messages: List[Dict], model: str = None) -> str:
        """Send chat request to OpenAI API

        Args:
            messages: List of message dictionaries
            model: Model name override

        Returns:
            AI response text

        Raises:
            AuthenticationError: If API key is invalid (401)
            RateLimitError: If rate limited (429), after retries exhausted
            NetworkError: If network error occurs, after retries exhausted
            ResponseParseError: If response cannot be parsed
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

        return self._request_with_retry(
            f'{self.base_url}/chat/completions',
            headers,
            payload
        )

    def chat_stream(self, messages: List[Dict], model: str = None) -> Generator[str, None, None]:
        """Send chat request with streaming response (Server-Sent Events)

        Args:
            messages: List of message dictionaries
            model: Model name override

        Yields:
            Chunks of response text as they arrive

        Raises:
            AuthenticationError: If API key is invalid (401)
            NetworkError: If network error occurs
            ProviderError: For other API errors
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
            'max_tokens': self.max_tokens,
            'stream': True,
        }

        try:
            with self._client.stream(
                'POST',
                f'{self.base_url}/chat/completions',
                headers=headers,
                json=payload,
                timeout=self.timeout
            ) as response:
                if response.status_code in (401, 403):
                    raise AuthenticationError(
                        f"Authentication failed (HTTP {response.status_code})"
                    )
                response.raise_for_status()

                for line in response.iter_lines():
                    if not line:
                        continue
                    if line.startswith('data: '):
                        data_str = line[6:]
                        if data_str.strip() == '[DONE]':
                            break
                        try:
                            data = json.loads(data_str)
                            delta = data.get('choices', [{}])[0].get('delta', {})
                            content = delta.get('content', '')
                            if content:
                                yield content
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue
        except httpx.HTTPStatusError as e:
            status_code = e.response.status_code
            if status_code == 429:
                raise RateLimitError(f"Rate limit exceeded (HTTP 429)") from e
            raise ProviderError(f"API request failed (HTTP {status_code})") from e
        except httpx.RequestError as e:
            raise NetworkError(f"Network error: {sanitize_error_message(e)}") from e

    def _request_with_retry(self, url: str, headers: Dict, payload: Dict) -> str:
        """Execute HTTP request with retry logic

        Retries on 429 (rate limit) and 5xx (server errors) and network errors.
        Does NOT retry on 4xx (client errors like 401, 403).

        Args:
            url: Full API URL
            headers: HTTP headers
            payload: JSON payload

        Returns:
            Response text content

        Raises:
            AuthenticationError: On 401/403
            RateLimitError: On 429 after retries exhausted
            NetworkError: On network errors after retries exhausted
            ResponseParseError: On malformed response
        """
        last_exception = None

        for attempt in range(self.max_retries + 1):
            try:
                response = self._client.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()

                data = response.json()
                try:
                    return data['choices'][0]['message']['content']
                except (KeyError, IndexError, TypeError) as e:
                    raise ResponseParseError(
                        f"Unexpected API response structure: {data}"
                    ) from e

            except httpx.HTTPStatusError as e:
                status_code = e.response.status_code
                if status_code in (401, 403):
                    raise AuthenticationError(
                        f"Authentication failed (HTTP {status_code})"
                    ) from e
                elif status_code == 429:
                    last_exception = RateLimitError(
                        f"Rate limit exceeded (HTTP 429)"
                    )
                    if attempt < self.max_retries:
                        self._sleep_backoff(attempt)
                        continue
                    raise last_exception from e
                elif status_code >= 500:
                    last_exception = ProviderError(
                        f"Server error (HTTP {status_code})"
                    )
                    if attempt < self.max_retries:
                        self._sleep_backoff(attempt)
                        continue
                    raise last_exception from e
                else:
                    raise ProviderError(
                        f"API request failed (HTTP {status_code})"
                    ) from e

            except httpx.RequestError as e:
                last_exception = NetworkError(
                    f"Network error: {sanitize_error_message(e)}"
                )
                if attempt < self.max_retries:
                    self._sleep_backoff(attempt)
                    continue
                raise last_exception from e

        # Should not reach here, but just in case
        if last_exception:
            raise last_exception
        raise ProviderError("Unknown error occurred")

    def _sleep_backoff(self, attempt: int):
        """Sleep with exponential backoff: delay = 2^attempt seconds

        Args:
            attempt: Current attempt number (0-based)
        """
        delay = 2 ** attempt
        time.sleep(delay)

    def get_default_model(self) -> str:
        """Get default model name

        Returns:
            Default model name
        """
        return self.model
