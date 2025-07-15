"""Postiz API client implementation."""

from __future__ import annotations

import io
from typing import TYPE_CHECKING, Any, Optional, Union
from urllib.parse import urlencode

if TYPE_CHECKING:
    from pathlib import Path

    from .models import CreatePost, GetPosts
    from .settings import PostizSettings

try:
    import httpx
except ImportError:
    import sys

    print("Error: httpx is required for Postiz SDK.", file=sys.stderr)
    print("Install it with: pip install postiz[async] or pip install httpx", file=sys.stderr)
    raise


class PostizError(Exception):
    """Base exception for Postiz SDK."""


class PostizAPIError(PostizError):
    """API-specific errors."""

    def __init__(
        self, message: str, status_code: int | None = None, response_data: dict | None = None
    ):
        super().__init__(message)
        self.status_code = status_code
        self.response_data = response_data


class Postiz:
    """Postiz API client for scheduling and managing social media posts."""

    def __init__(
        self,
        api_key: str | None = None,
        base_url: str | None = None,
        settings: PostizSettings | None = None,
        client: httpx.Client | None = None,
    ):
        """Initialize Postiz client.

        Args:
            api_key: API key for authentication (overrides settings)
            base_url: Base URL for API (overrides settings)
            settings: PostizSettings instance for configuration
            client: Custom httpx client (for advanced use cases)

        """
        if settings is None:
            # Lazy load settings to avoid import cycles
            from .settings import PostizSettings
            from pydantic import SecretStr

            if api_key:
                settings = PostizSettings(
                    api_key=SecretStr(api_key),
                    base_url=base_url or "https://api.postiz.com",
                )
            else:
                # Let settings load from environment
                settings = PostizSettings()

        self._settings = settings
        self._api_key = api_key or settings.api_key.get_secret_value()
        self._base_url = (base_url or settings.base_url).rstrip("/")

        if client:
            self._client = client
            self._owns_client = False
        else:
            self._client = httpx.Client(
                timeout=settings.timeout,
                verify=settings.verify_ssl,
                follow_redirects=True,
            )
            self._owns_client = True

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.close()

    def close(self):
        """Close the HTTP client if we own it."""
        if self._owns_client and self._client:
            self._client.close()

    def _get_headers(self, content_type: str | None = "application/json") -> dict[str, str]:
        """Get common headers for requests."""
        headers = {"Authorization": self._api_key}
        if content_type:
            headers["Content-Type"] = content_type
        return headers

    def _handle_response(self, response: httpx.Response) -> Any:
        """Handle API response and raise errors if needed."""
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as e:
            try:
                error_data = e.response.json()
                message = error_data.get("message", str(e))
            except Exception:
                message = str(e)
                error_data = None

            raise PostizAPIError(
                message=message,
                status_code=e.response.status_code,
                response_data=error_data,
            ) from e

        # For DELETE requests, return the response object
        if response.request.method == "DELETE":
            return response

        try:
            return response.json()
        except Exception as e:
            raise PostizError(f"Failed to parse response JSON: {e}") from e

    def post(self, posts: CreatePost | dict) -> dict[str, Any]:
        """Schedule posts to Postiz.

        Args:
            posts: CreatePost instance or dict with post data

        Returns:
            API response data

        Raises:
            PostizAPIError: If API request fails

        """
        if hasattr(posts, "model_dump"):
            # Pydantic model - serialize with aliases (camelCase)
            data = posts.model_dump(by_alias=True, exclude_none=True)
        else:
            data = posts

        response = self._client.post(
            f"{self._base_url}/public/v1/posts",
            json=data,
            headers=self._get_headers(),
        )
        return self._handle_response(response)

    def post_list(self, filters: GetPosts | dict) -> dict[str, Any]:
        """Get a list of posts with filters.

        Args:
            filters: GetPosts instance or dict with filter parameters

        Returns:
            API response data with posts list

        Raises:
            PostizAPIError: If API request fails

        """
        if hasattr(filters, "model_dump"):
            # Pydantic model
            params = filters.model_dump(exclude_none=True)
        else:
            params = {k: v for k, v in filters.items() if v is not None}

        query_string = urlencode(params)
        response = self._client.get(
            f"{self._base_url}/public/v1/posts?{query_string}",
            headers=self._get_headers(),
        )
        return self._handle_response(response)

    def upload(
        self,
        file: bytes | io.BytesIO | Path | str,
        extension: str | None = None,
        filename: str | None = None,
    ) -> dict[str, Any]:
        """Upload a file to Postiz.

        Args:
            file: File content as bytes, BytesIO, Path object, or file path string
            extension: File extension (e.g., 'jpg', 'png'). If not provided, will try to infer
            filename: Optional filename. If not provided, will use generic name

        Returns:
            API response data with upload details

        Raises:
            PostizAPIError: If API request fails

        """
        # Handle different file input types
        from pathlib import Path
        
        if isinstance(file, str | Path):

            file_path = Path(file)
            if not file_path.exists():
                raise PostizError(f"File not found: {file_path}")

            file_content = file_path.read_bytes()
            if not filename:
                filename = file_path.name
            if not extension:
                extension = file_path.suffix.lstrip(".")
        elif isinstance(file, io.BytesIO):
            file_content = file.getvalue()
        else:
            file_content = file

        # Set default filename if not provided
        if not filename and extension:
            filename = f"upload.{extension}"
        elif not filename:
            filename = "upload"

        # Ensure filename has extension
        if extension and not filename.endswith(f".{extension}"):
            filename = f"{filename}.{extension}"

        files = {"file": (filename, file_content)}

        response = self._client.post(
            f"{self._base_url}/public/v1/upload",
            files=files,
            headers=self._get_headers(content_type=None),  # Let httpx set multipart headers
        )
        return self._handle_response(response)

    def integrations(self) -> list[dict[str, Any]]:
        """Get a list of connected channels/integrations.

        Returns:
            List of integration data

        Raises:
            PostizAPIError: If API request fails

        """
        response = self._client.get(
            f"{self._base_url}/public/v1/integrations",
            headers=self._get_headers(),
        )
        return self._handle_response(response)

    def delete_post(self, post_id: str) -> httpx.Response:
        """Delete a post by ID.

        Args:
            post_id: The ID of the post to delete

        Returns:
            HTTP response object

        Raises:
            PostizAPIError: If API request fails

        """
        response = self._client.delete(
            f"{self._base_url}/public/v1/posts/{post_id}",
            headers=self._get_headers(),
        )
        return self._handle_response(response)

    # Async support (optional, for future enhancement)
    async def apost(self, posts: CreatePost | dict) -> dict[str, Any]:
        """Async version of post()."""
        raise NotImplementedError("Async support coming soon. Use sync methods for now.")

    async def apost_list(self, filters: GetPosts | dict) -> dict[str, Any]:
        """Async version of post_list()."""
        raise NotImplementedError("Async support coming soon. Use sync methods for now.")

    async def aupload(
        self,
        file: bytes | io.BytesIO | Path | str,
        extension: str | None = None,
        filename: str | None = None,
    ) -> dict[str, Any]:
        """Async version of upload()."""
        raise NotImplementedError("Async support coming soon. Use sync methods for now.")

    async def aintegrations(self) -> list[dict[str, Any]]:
        """Async version of integrations()."""
        raise NotImplementedError("Async support coming soon. Use sync methods for now.")

    async def adelete_post(self, post_id: str) -> httpx.Response:
        """Async version of delete_post()."""
        raise NotImplementedError("Async support coming soon. Use sync methods for now.")
