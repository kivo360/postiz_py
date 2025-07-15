"""Configuration management for Postiz client using Pydantic Settings."""

from typing import Any, Dict, Optional

from pydantic import Field, SecretStr, field_serializer, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PostizSettings(BaseSettings):
    """Configuration settings for Postiz client.

    Settings can be configured via environment variables with POSTIZ_ prefix.
    For example: POSTIZ_API_KEY, POSTIZ_BASE_URL, etc.
    """

    model_config = SettingsConfigDict(
        env_prefix="POSTIZ_",
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        validate_by_name=True,
        validate_by_alias=True,
        use_enum_values=True,
        validate_assignment=True,
    )

    # API Configuration
    api_key: SecretStr = Field(
        ...,
        description="API key for authentication with Postiz API",
    )

    @field_validator("api_key", mode="before")
    @classmethod
    def validate_api_key(cls, v: Any) -> Any:
        """Validate API key format."""
        if isinstance(v, SecretStr):
            v = v.get_secret_value()
        
        if not v or not isinstance(v, str):
            raise ValueError("API key is required")
        
        # Strip whitespace
        v = v.strip()
        
        if not v:
            raise ValueError("API key cannot be empty or whitespace only")
        
        return v

    @field_serializer("api_key", mode="plain")
    def serialize_api_key(self, value: SecretStr) -> str:
        """Serialize API key for JSON output."""
        return value.get_secret_value()

    base_url: str = Field(
        default="https://api.postiz.com",
        description="Base URL for Postiz API",
    )

    api_version: str = Field(
        default="v1",
        description="API version to use",
    )

    # Request Configuration
    timeout: float = Field(
        default=30.0,
        ge=0.1,
        le=300.0,
        description="Request timeout in seconds",
    )

    connect_timeout: float = Field(
        default=5.0,
        ge=0.1,
        le=60.0,
        description="Connection timeout in seconds",
    )

    # Retry Configuration
    max_retries: int = Field(
        default=3,
        ge=0,
        le=10,
        description="Maximum number of retry attempts",
    )

    retry_delay: float = Field(
        default=1.0,
        ge=0.1,
        le=60.0,
        description="Initial delay between retries in seconds",
    )

    retry_backoff_factor: float = Field(
        default=2.0,
        ge=1.0,
        le=5.0,
        description="Backoff multiplier for retry delays",
    )

    retry_on_status: list[int] = Field(
        default=[429, 500, 502, 503, 504],
        description="HTTP status codes to retry on",
    )

    # SSL Configuration
    verify_ssl: bool = Field(
        default=True,
        description="Whether to verify SSL certificates",
    )

    ssl_ca_bundle: str | None = Field(
        default=None,
        description="Path to custom CA bundle file",
    )

    # Proxy Configuration
    http_proxy: str | None = Field(
        default=None,
        description="HTTP proxy URL",
    )

    https_proxy: str | None = Field(
        default=None,
        description="HTTPS proxy URL",
    )

    no_proxy: str | None = Field(
        default=None,
        description="Comma-separated list of hosts to bypass proxy",
    )

    # Rate Limiting
    rate_limit_per_minute: int = Field(
        default=60,
        ge=1,
        le=1000,
        description="Maximum requests per minute",
    )

    rate_limit_burst: int = Field(
        default=10,
        ge=1,
        le=100,
        description="Maximum burst size for rate limiting",
    )

    # Logging Configuration
    log_level: str = Field(
        default="INFO",
        description="Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)",
    )

    log_format: str = Field(
        default="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        description="Log message format",
    )

    log_requests: bool = Field(
        default=False,
        description="Whether to log all HTTP requests",
    )

    log_responses: bool = Field(
        default=False,
        description="Whether to log all HTTP responses",
    )

    # User Agent Configuration
    user_agent: str = Field(
        default="Postiz-Python-Client/1.0.0",
        description="User agent string for requests",
    )

    # Cache Configuration
    enable_cache: bool = Field(
        default=True,
        description="Whether to enable response caching",
    )

    cache_ttl: int = Field(
        default=300,
        ge=0,
        le=86400,
        description="Cache time-to-live in seconds",
    )

    cache_max_size: int = Field(
        default=100,
        ge=1,
        le=10000,
        description="Maximum number of cached responses",
    )

    # Debug Configuration
    debug: bool = Field(
        default=False,
        description="Enable debug mode",
    )

    debug_http: bool = Field(
        default=False,
        description="Enable HTTP debug logging",
    )

    # Custom Headers
    custom_headers: dict[str, str] = Field(
        default_factory=dict,
        description="Custom headers to include in all requests",
    )

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, v: str) -> str:
        """Ensure base URL is properly formatted."""
        v = v.rstrip("/")
        if not v.startswith(("http://", "https://")):
            raise ValueError("Base URL must start with http:// or https://")
        return v

    @field_validator("api_version")
    @classmethod
    def validate_api_version(cls, v: str) -> str:
        """Ensure API version is properly formatted."""
        if not v:
            raise ValueError("API version cannot be empty")
        return v.strip("/")

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        """Validate log level."""
        valid_levels = ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        v = v.upper()
        if v not in valid_levels:
            raise ValueError(f"Log level must be one of: {', '.join(valid_levels)}")
        return v

    @field_validator("retry_on_status")
    @classmethod
    def validate_retry_status_codes(cls, v: list[int]) -> list[int]:
        """Validate HTTP status codes for retry."""
        for status in v:
            if not 100 <= status <= 599:
                raise ValueError(f"Invalid HTTP status code: {status}")
        return sorted(set(v))  # Remove duplicates and sort

    @field_validator("no_proxy")
    @classmethod
    def validate_no_proxy(cls, v: str | None) -> str | None:
        """Clean up no_proxy list."""
        if v:
            # Remove spaces and empty entries
            hosts = [h.strip() for h in v.split(",") if h.strip()]
            return ",".join(hosts) if hosts else None
        return v

    @property
    def api_url(self) -> str:
        """Get the full API URL."""
        return f"{self.base_url}/{self.api_version}"

    @property
    def timeout_tuple(self) -> tuple[float, float]:
        """Get timeout as a tuple (connect_timeout, read_timeout)."""
        return (self.connect_timeout, self.timeout)

    @property
    def proxy_dict(self) -> dict[str, str] | None:
        """Get proxy configuration as a dictionary."""
        if self.http_proxy or self.https_proxy:
            proxies = {}
            if self.http_proxy:
                proxies["http"] = self.http_proxy
            if self.https_proxy:
                proxies["https"] = self.https_proxy
            return proxies
        return None

    @property
    def is_debug(self) -> bool:
        """Check if any debug mode is enabled."""
        return self.debug or self.debug_http

    def get_headers(self) -> dict[str, str]:
        """Get all headers including custom headers."""
        headers = {
            "User-Agent": self.user_agent,
            "Accept": "application/json",
            "Content-Type": "application/json",
        }

        headers["Authorization"] = f"Bearer {self.api_key.get_secret_value()}"

        # Add custom headers
        headers.update(self.custom_headers)

        return headers

    def to_client_config(self) -> dict[str, Any]:
        """Convert settings to a configuration dictionary for the client.

        Returns:
            Dictionary with client configuration

        """
        config = {
            "base_url": self.api_url,
            "timeout": self.timeout_tuple,
            "verify": self.verify_ssl,
            "headers": self.get_headers(),
            "max_retries": self.max_retries,
            "retry_delay": self.retry_delay,
            "retry_backoff_factor": self.retry_backoff_factor,
            "retry_on_status": self.retry_on_status,
        }

        if self.ssl_ca_bundle:
            config["verify"] = self.ssl_ca_bundle

        if self.proxy_dict:
            config["proxies"] = self.proxy_dict

        return config


# Create a default settings instance
# Removed default settings instance to avoid requiring API key at import time


# Convenience function to get settings
def get_settings() -> PostizSettings:
    """Get the current settings instance from environment variables.

    Returns:
        PostizSettings instance

    """
    return PostizSettings()


# Function to override settings for testing
def override_settings(**kwargs) -> PostizSettings:
    """Create a new settings instance with overridden values.

    Args:
        **kwargs: Settings to override

    Returns:
        New PostizSettings instance

    """
    return PostizSettings(**kwargs)


# Removed default settings instance to avoid requiring API key at import time
