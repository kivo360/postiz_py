"""Custom exceptions for the Postiz SDK."""

from typing import Any, Dict, Optional


class PostizError(Exception):
    """Base exception for all Postiz SDK errors."""

    def __init__(self, message: str, details: dict[str, Any] | None = None):
        super().__init__(message)
        self.message = message
        self.details = details or {}


class AuthenticationError(PostizError):
    """Raised when authentication fails."""


class APIError(PostizError):
    """Raised when the API returns an error response."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        response_body: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, details)
        self.status_code = status_code
        self.response_body = response_body


class ValidationError(PostizError):
    """Raised when data validation fails."""


class NetworkError(PostizError):
    """Raised when a network-related error occurs."""


class TimeoutError(PostizError):
    """Raised when a request times out."""


class RateLimitError(APIError):
    """Raised when API rate limits are exceeded."""

    def __init__(
        self,
        message: str,
        retry_after: int | None = None,
        status_code: int | None = None,
        response_body: str | None = None,
        details: dict[str, Any] | None = None,
    ):
        super().__init__(message, status_code, response_body, details)
        self.retry_after = retry_after


class ResourceNotFoundError(APIError):
    """Raised when a requested resource is not found."""


class PermissionError(APIError):
    """Raised when the user lacks permission to perform an action."""
