"""Tests for AI provider implementations"""
import httpx
from unittest.mock import patch, MagicMock
import pytest
from src.providers.claude_provider import ClaudeProvider
from src.providers.openai_provider import OpenAIProvider
from src.providers.deepseek_provider import DeepSeekProvider


def _make_mock_response(json_data):
    """Create a mock httpx response"""
    mock_resp = MagicMock()
    mock_resp.json.return_value = json_data
    mock_resp.raise_for_status.return_value = None
    return mock_resp


def test_claude_provider_passes_system_message_as_system_param():
    """Test that system role messages are passed as 'system' parameter to Claude API (P0-2 fix)"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229'}
    provider = ClaudeProvider(config)

    messages = [
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"}
    ]

    mock_response = _make_mock_response({"content": [{"text": "Hi there"}]})

    captured = {}

    def fake_post(url, **kwargs):
        captured['url'] = url
        captured['json'] = kwargs.get('json', {})
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        result = provider.chat(messages)

    assert result == "Hi there"
    # System message should be passed as 'system' parameter, not in messages
    assert 'system' in captured['json']
    assert captured['json']['system'] == "You are a helpful assistant"
    # Messages should only contain user/assistant roles
    for msg in captured['json']['messages']:
        assert msg['role'] in ['user', 'assistant']
    assert len(captured['json']['messages']) == 1


def test_claude_provider_handles_multiple_system_messages():
    """Test that multiple system messages are concatenated into system param (P0-2 fix)"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229'}
    provider = ClaudeProvider(config)

    messages = [
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"},
        {"role": "system", "content": "Be concise"},
        {"role": "user", "content": "What is 2+2?"}
    ]

    mock_response = _make_mock_response({"content": [{"text": "4"}]})

    captured = {}

    def fake_post(url, **kwargs):
        captured['json'] = kwargs.get('json', {})
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        result = provider.chat(messages)

    assert result == "4"
    assert 'system' in captured['json']
    # Both system messages should be in the system param
    assert "helpful assistant" in captured['json']['system']
    assert "Be concise" in captured['json']['system']
    # Only user messages in messages array
    assert len(captured['json']['messages']) == 2


def test_claude_provider_no_system_messages():
    """Test that Claude provider works fine without system messages"""
    config = {'api_key': 'test-key', 'model': 'claude-3-sonnet-20240229'}
    provider = ClaudeProvider(config)

    messages = [
        {"role": "user", "content": "Hello"}
    ]

    mock_response = _make_mock_response({"content": [{"text": "Hi"}]})

    captured = {}

    def fake_post(url, **kwargs):
        captured['json'] = kwargs.get('json', {})
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        result = provider.chat(messages)

    assert result == "Hi"
    # No system param when no system messages
    assert 'system' not in captured['json'] or not captured['json'].get('system')
    assert len(captured['json']['messages']) == 1


def test_openai_provider_preserves_system_message():
    """Test that OpenAI provider passes system messages in messages array (unchanged behavior)"""
    config = {'api_key': 'test-key', 'model': 'gpt-4'}
    provider = OpenAIProvider(config)

    messages = [
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"}
    ]

    mock_response = _make_mock_response({
        "choices": [{"message": {"content": "Hi there"}}]
    })

    captured = {}

    def fake_post(url, **kwargs):
        captured['json'] = kwargs.get('json', {})
        return mock_response

    with patch.object(httpx.Client, 'post', side_effect=fake_post):
        result = provider.chat(messages)

    assert result == "Hi there"
    # OpenAI keeps system messages in the messages array
    assert len(captured['json']['messages']) == 2
    assert captured['json']['messages'][0]['role'] == 'system'
