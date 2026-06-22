"""Tests for provider refactoring: exceptions, retry, connection pool, timeout, inheritance"""
import httpx
import pytest
from unittest.mock import patch, MagicMock, call
from src.providers.openai_provider import OpenAIProvider
from src.providers.deepseek_provider import DeepSeekProvider
from src.providers.claude_provider import ClaudeProvider
from src.providers.exceptions import (
    ProviderError, AuthenticationError, RateLimitError,
    NetworkError, ResponseParseError
)


def _make_mock_response(json_data, status_code=200):
    """Create a mock httpx response"""
    mock_resp = MagicMock()
    mock_resp.json.return_value = json_data
    mock_resp.status_code = status_code
    mock_resp.raise_for_status.return_value = None
    return mock_resp


def _make_http_status_error(status_code, json_data=None):
    """Create an httpx.HTTPStatusError for testing"""
    resp = MagicMock()
    resp.status_code = status_code
    resp.json.return_value = json_data or {}
    request = MagicMock()
    return httpx.HTTPStatusError(f"HTTP {status_code}", request=request, response=resp)


# ============================================================
# Exception hierarchy tests
# ============================================================

def test_exception_hierarchy():
    """Test that all provider exceptions inherit from ProviderError"""
    assert issubclass(AuthenticationError, ProviderError)
    assert issubclass(RateLimitError, ProviderError)
    assert issubclass(NetworkError, ProviderError)
    assert issubclass(ResponseParseError, ProviderError)


def test_openai_provider_raises_auth_error_on_401():
    """Test that 401 raises AuthenticationError, not RuntimeError"""
    config = {'api_key': 'test-key', 'model': 'gpt-4'}
    provider = OpenAIProvider(config)

    error = _make_http_status_error(401)
    with patch.object(httpx.Client, 'post', side_effect=error):
        with pytest.raises(AuthenticationError):
            provider.chat([{"role": "user", "content": "hi"}])


def test_openai_provider_raises_rate_limit_on_429():
    """Test that 429 raises RateLimitError"""
    config = {'api_key': 'test-key', 'model': 'gpt-4'}
    provider = OpenAIProvider(config)

    error = _make_http_status_error(429)
    with patch.object(httpx.Client, 'post', side_effect=error):
        with pytest.raises(RateLimitError):
            provider.chat([{"role": "user", "content": "hi"}])


def test_openai_provider_raises_response_parse_error_on_bad_json():
    """Test that malformed response raises ResponseParseError"""
    config = {'api_key': 'test-key', 'model': 'gpt-4'}
    provider = OpenAIProvider(config)

    # Response with missing 'choices' key
    mock_response = _make_mock_response({"unexpected": "structure"})

    with patch.object(httpx.Client, 'post', return_value=mock_response):
        with pytest.raises(ResponseParseError):
            provider.chat([{"role": "user", "content": "hi"}])


def test_openai_provider_raises_network_error_on_request_error():
    """Test that network errors raise NetworkError"""
    config = {'api_key': 'test-key', 'model': 'gpt-4'}
    provider = OpenAIProvider(config)

    with patch.object(httpx.Client, 'post', side_effect=httpx.ConnectError("Connection refused")):
        with pytest.raises(NetworkError):
            provider.chat([{"role": "user", "content": "hi"}])


def test_claude_provider_raises_auth_error_on_401():
    """Test Claude provider raises AuthenticationError on 401"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229'}
    provider = ClaudeProvider(config)

    error = _make_http_status_error(401)
    with patch.object(httpx.Client, 'post', side_effect=error):
        with pytest.raises(AuthenticationError):
            provider.chat([{"role": "user", "content": "hi"}])


def test_claude_provider_raises_response_parse_error_on_bad_json():
    """Test Claude provider raises ResponseParseError on malformed response"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229'}
    provider = ClaudeProvider(config)

    mock_response = _make_mock_response({"unexpected": "structure"})

    with patch.object(httpx.Client, 'post', return_value=mock_response):
        with pytest.raises(ResponseParseError):
            provider.chat([{"role": "user", "content": "hi"}])


# ============================================================
# Retry logic tests
# ============================================================

def test_openai_provider_retries_on_429_then_succeeds():
    """Test that provider retries on 429 rate limit and succeeds on retry"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 3}
    provider = OpenAIProvider(config)

    mock_success = _make_mock_response({
        "choices": [{"message": {"content": "success"}}]
    })

    # First call: 429, Second call: success
    error_429 = _make_http_status_error(429)
    with patch.object(httpx.Client, 'post', side_effect=[error_429, mock_success]):
        with patch('time.sleep'):  # Mock sleep to avoid actual delay
            result = provider.chat([{"role": "user", "content": "hi"}])

    assert result == "success"


def test_openai_provider_retries_on_500_then_succeeds():
    """Test that provider retries on 5xx server error"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 3}
    provider = OpenAIProvider(config)

    mock_success = _make_mock_response({
        "choices": [{"message": {"content": "success"}}]
    })

    error_500 = _make_http_status_error(500)
    with patch.object(httpx.Client, 'post', side_effect=[error_500, mock_success]):
        with patch('time.sleep'):
            result = provider.chat([{"role": "user", "content": "hi"}])

    assert result == "success"


def test_openai_provider_no_retry_on_401():
    """Test that provider does NOT retry on 401 (non-retryable)"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 3}
    provider = OpenAIProvider(config)

    error_401 = _make_http_status_error(401)
    mock_post = MagicMock(side_effect=error_401)

    with patch.object(httpx.Client, 'post', mock_post):
        with patch('time.sleep') as mock_sleep:
            with pytest.raises(AuthenticationError):
                provider.chat([{"role": "user", "content": "hi"}])

    # Should only be called once (no retry)
    assert mock_post.call_count == 1
    mock_sleep.assert_not_called()


def test_openai_provider_max_retries_exhausted():
    """Test that provider gives up after max_retries attempts"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 2}
    provider = OpenAIProvider(config)

    error_429 = _make_http_status_error(429)
    mock_post = MagicMock(side_effect=error_429)

    with patch.object(httpx.Client, 'post', mock_post):
        with patch('time.sleep'):
            with pytest.raises(RateLimitError):
                provider.chat([{"role": "user", "content": "hi"}])

    # max_retries=2 means initial attempt + 2 retries = 3 total calls
    assert mock_post.call_count == 3


def test_openai_provider_retries_on_network_error():
    """Test that provider retries on network errors (httpx.RequestError)"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 3}
    provider = OpenAIProvider(config)

    mock_success = _make_mock_response({
        "choices": [{"message": {"content": "success"}}]
    })

    with patch.object(httpx.Client, 'post', side_effect=[httpx.ConnectError("fail"), mock_success]):
        with patch('time.sleep'):
            result = provider.chat([{"role": "user", "content": "hi"}])

    assert result == "success"


# ============================================================
# Connection pool reuse tests
# ============================================================

def test_openai_provider_reuses_http_client():
    """Test that provider reuses the same httpx.Client across calls (connection pool)"""
    config = {'api_key': 'test-key', 'model': 'gpt-4'}
    provider = OpenAIProvider(config)

    mock_response = _make_mock_response({
        "choices": [{"message": {"content": "ok"}}]
    })

    with patch.object(httpx.Client, 'post', return_value=mock_response) as mock_post:
        provider.chat([{"role": "user", "content": "msg1"}])
        provider.chat([{"role": "user", "content": "msg2"}])

    # Both calls should go through the same client instance
    assert mock_post.call_count == 2


# ============================================================
# Configurable timeout tests
# ============================================================

def test_openai_provider_uses_configurable_timeout():
    """Test that timeout is configurable via config"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'timeout': 120.0}
    provider = OpenAIProvider(config)

    mock_response = _make_mock_response({
        "choices": [{"message": {"content": "ok"}}]
    })

    captured = {}
    def fake_post(url, **kwargs):
        captured['timeout'] = kwargs.get('timeout')
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        provider.chat([{"role": "user", "content": "hi"}])

    assert captured['timeout'] == 120.0


def test_openai_provider_default_timeout():
    """Test that default timeout is 60s when not configured"""
    config = {'api_key': 'test-key', 'model': 'gpt-4'}
    provider = OpenAIProvider(config)

    mock_response = _make_mock_response({
        "choices": [{"message": {"content": "ok"}}]
    })

    captured = {}
    def fake_post(url, **kwargs):
        captured['timeout'] = kwargs.get('timeout')
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        provider.chat([{"role": "user", "content": "hi"}])

    assert captured['timeout'] == 60.0


# ============================================================
# DeepSeek inherits OpenAI tests
# ============================================================

def test_deepseek_provider_inherits_openai():
    """Test that DeepSeekProvider is a subclass of OpenAIProvider"""
    assert issubclass(DeepSeekProvider, OpenAIProvider)


def test_deepseek_provider_uses_openai_chat_implementation():
    """Test that DeepSeek uses inherited OpenAI chat method (no code duplication)"""
    config = {'api_key': 'test-key', 'model': 'deepseek-chat'}
    provider = DeepSeekProvider(config)

    mock_response = _make_mock_response({
        "choices": [{"message": {"content": "deepseek response"}}]
    })

    captured = {}
    def fake_post(url, **kwargs):
        captured['url'] = url
        captured['json'] = kwargs.get('json', {})
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        result = provider.chat([{"role": "user", "content": "hi"}])

    assert result == "deepseek response"
    # Should use deepseek base_url
    assert 'deepseek.com' in captured['url']


def test_deepseek_provider_default_base_url():
    """Test that DeepSeek has correct default base_url"""
    config = {'api_key': 'test-key'}
    provider = DeepSeekProvider(config)
    assert 'deepseek.com' in provider.base_url


def test_deepseek_provider_default_model():
    """Test that DeepSeek has correct default model"""
    config = {'api_key': 'test-key'}
    provider = DeepSeekProvider(config)
    assert provider.model == 'deepseek-chat'


# ============================================================
# Exception chain preservation tests
# ============================================================

def test_openai_provider_preserves_exception_chain():
    """Test that original exception is preserved (from e, not from None)"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 1}
    provider = OpenAIProvider(config)

    error_401 = _make_http_status_error(401)

    with patch.object(httpx.Client, 'post', side_effect=error_401):
        with patch('time.sleep'):
            with pytest.raises(AuthenticationError) as exc_info:
                provider.chat([{"role": "user", "content": "hi"}])

    # The original exception should be in the chain
    assert exc_info.value.__cause__ is not None


# ============================================================
# Claude provider retry tests (supplement)
# ============================================================

def test_claude_provider_retries_on_429_then_succeeds():
    """Test that Claude provider retries on 429 rate limit"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229', 'max_retries': 3}
    provider = ClaudeProvider(config)

    mock_success = _make_mock_response({"content": [{"text": "success"}]})

    error_429 = _make_http_status_error(429)
    with patch.object(httpx.Client, 'post', side_effect=[error_429, mock_success]):
        with patch('time.sleep'):
            result = provider.chat([{"role": "user", "content": "hi"}])

    assert result == "success"


def test_claude_provider_retries_on_500_then_succeeds():
    """Test that Claude provider retries on 5xx server error"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229', 'max_retries': 3}
    provider = ClaudeProvider(config)

    mock_success = _make_mock_response({"content": [{"text": "success"}]})

    error_500 = _make_http_status_error(500)
    with patch.object(httpx.Client, 'post', side_effect=[error_500, mock_success]):
        with patch('time.sleep'):
            result = provider.chat([{"role": "user", "content": "hi"}])

    assert result == "success"


def test_claude_provider_no_retry_on_401():
    """Test that Claude provider does NOT retry on 401"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229', 'max_retries': 3}
    provider = ClaudeProvider(config)

    error_401 = _make_http_status_error(401)
    mock_post = MagicMock(side_effect=error_401)

    with patch.object(httpx.Client, 'post', mock_post):
        with patch('time.sleep') as mock_sleep:
            with pytest.raises(AuthenticationError):
                provider.chat([{"role": "user", "content": "hi"}])

    assert mock_post.call_count == 1
    mock_sleep.assert_not_called()


def test_claude_provider_max_retries_exhausted():
    """Test that Claude provider gives up after max_retries on 429"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229', 'max_retries': 2}
    provider = ClaudeProvider(config)

    error_429 = _make_http_status_error(429)
    mock_post = MagicMock(side_effect=error_429)

    with patch.object(httpx.Client, 'post', mock_post):
        with patch('time.sleep'):
            with pytest.raises(RateLimitError):
                provider.chat([{"role": "user", "content": "hi"}])

    assert mock_post.call_count == 3


def test_claude_provider_retries_on_network_error():
    """Test that Claude provider retries on network errors"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229', 'max_retries': 3}
    provider = ClaudeProvider(config)

    mock_success = _make_mock_response({"content": [{"text": "success"}]})

    with patch.object(httpx.Client, 'post', side_effect=[httpx.ConnectError("fail"), mock_success]):
        with patch('time.sleep'):
            result = provider.chat([{"role": "user", "content": "hi"}])

    assert result == "success"


def test_claude_provider_reuses_http_client():
    """Test that Claude provider reuses httpx.Client across calls"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229'}
    provider = ClaudeProvider(config)

    mock_response = _make_mock_response({"content": [{"text": "ok"}]})

    with patch.object(httpx.Client, 'post', return_value=mock_response) as mock_post:
        provider.chat([{"role": "user", "content": "msg1"}])
        provider.chat([{"role": "user", "content": "msg2"}])

    assert mock_post.call_count == 2


def test_claude_provider_uses_configurable_timeout():
    """Test that Claude provider supports configurable timeout"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229', 'timeout': 120.0}
    provider = ClaudeProvider(config)

    mock_response = _make_mock_response({"content": [{"text": "ok"}]})

    captured = {}
    def fake_post(url, **kwargs):
        captured['timeout'] = kwargs.get('timeout')
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        provider.chat([{"role": "user", "content": "hi"}])

    assert captured['timeout'] == 120.0


def test_claude_provider_raises_network_error():
    """Test that Claude provider raises NetworkError on connection error"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229'}
    provider = ClaudeProvider(config)

    with patch.object(httpx.Client, 'post', side_effect=httpx.ConnectError("refused")):
        with pytest.raises(NetworkError):
            provider.chat([{"role": "user", "content": "hi"}])


def test_openai_provider_5xx_raises_provider_error_after_exhausted():
    """Test that 5xx after retries exhausted raises ProviderError (not RateLimitError)"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 1}
    provider = OpenAIProvider(config)

    error_500 = _make_http_status_error(500)
    mock_post = MagicMock(side_effect=error_500)

    with patch.object(httpx.Client, 'post', mock_post):
        with patch('time.sleep'):
            with pytest.raises(ProviderError) as exc_info:
                provider.chat([{"role": "user", "content": "hi"}])

    # 5xx should raise ProviderError, not RateLimitError
    assert not isinstance(exc_info.value, RateLimitError)
    # max_retries=1 means 2 total calls (1 initial + 1 retry)
    assert mock_post.call_count == 2


def test_openai_provider_other_4xx_raises_provider_error():
    """Test that non-auth 4xx (e.g. 400) raises ProviderError"""
    config = {'api_key': 'test-key', 'model': 'gpt-4', 'max_retries': 1}
    provider = OpenAIProvider(config)

    error_400 = _make_http_status_error(400)

    with patch.object(httpx.Client, 'post', side_effect=error_400):
        with patch('time.sleep'):
            with pytest.raises(ProviderError):
                provider.chat([{"role": "user", "content": "hi"}])
