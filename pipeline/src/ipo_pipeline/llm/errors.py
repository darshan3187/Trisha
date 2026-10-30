"""Custom exceptions for LLM interactions and safety guards."""


class LLMError(Exception):
    """Base exception for LLM provider errors."""


class RateLimitError(LLMError):
    """Raised when the LLM provider responds with rate limit or quota exceeded."""


class TimeoutError(LLMError):
    """Raised when the LLM request times out."""


class InvalidOutputError(LLMError):
    """Raised when LLM output cannot be parsed into the expected Pydantic schema."""


class SpendLimitExceededError(LLMError):
    """Raised when cumulative estimated LLM expenditure exceeds the configured limit."""
