"""Unified exception hierarchy for AI providers"""


class ProviderError(Exception):
    """Base exception for all provider errors"""
    pass


class AuthenticationError(ProviderError):
    """Raised when API authentication fails (401, 403)"""
    pass


class RateLimitError(ProviderError):
    """Raised when API rate limit is exceeded (429)"""
    pass


class NetworkError(ProviderError):
    """Raised when a network error occurs during API call"""
    pass


class ResponseParseError(ProviderError):
    """Raised when API response cannot be parsed (malformed JSON, missing keys)"""
    pass
