"""Shared test fixtures and configuration."""

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List
from unittest.mock import Mock

import httpx
import pytest

from postiz import Postiz, PostizSettings
from postiz.models import (
    CreatePost,
    Integration,
    Media,
    Post,
    PostContent,
    Tag,
    TwitterSettings,
)


@pytest.fixture
def test_api_key():
    """Provide a test API key."""
    return "test-api-key-12345"


@pytest.fixture
def test_base_url():
    """Provide a test base URL."""
    return "https://test.postiz.com"


@pytest.fixture
def test_settings(test_api_key, test_base_url):
    """Create test settings."""
    return PostizSettings(
        api_key=test_api_key, base_url=test_base_url, timeout=10, max_retries=2, verify_ssl=False
    )


@pytest.fixture
def mock_httpx_response():
    """Factory for creating mock httpx responses."""

    def _create_response(
        status_code: int = 200,
        json_data: Any = None,
        headers: dict[str, str] | None = None,
        url: str = "https://api.postiz.com/test",
    ):
        response = Mock(spec=httpx.Response)
        response.status_code = status_code
        response.headers = headers or {}
        response.url = url

        if json_data is not None:
            response.json.return_value = json_data
        else:
            response.json.side_effect = ValueError("No JSON content")

        # Mock request
        response.request = Mock()
        response.request.method = "GET"
        response.request.url = url

        # Mock raise_for_status
        if status_code >= 400:
            response.raise_for_status.side_effect = httpx.HTTPStatusError(
                f"{status_code} Error", request=response.request, response=response
            )
        else:
            response.raise_for_status.return_value = None

        return response

    return _create_response


@pytest.fixture
def sample_media():
    """Create sample media objects."""
    return [
        Media(id="media-1", path="/image1.jpg", alt="First image"),
        Media(id="media-2", path="/image2.jpg", alt="Second image", thumbnail="/thumb2.jpg"),
        Media(id="media-3", path="/image3.jpg"),
    ]


@pytest.fixture
def sample_integrations():
    """Create sample integration data."""
    return [
        {"id": "tw-123", "platform": "twitter", "name": "@testaccount", "active": True},
        {"id": "ig-456", "platform": "instagram", "name": "testgram", "active": True},
        {"id": "rd-789", "platform": "reddit", "name": "u/testuser", "active": True},
        {"id": "li-012", "platform": "linkedin", "name": "Test Company", "active": True},
        {"id": "dc-345", "platform": "discord", "name": "TestServer", "active": False},
    ]


@pytest.fixture
def sample_post_content():
    """Create sample post content."""
    return PostContent(
        content="Check out our latest update! 🚀 #innovation #tech", id="content-123", image=[]
    )


@pytest.fixture
def sample_tags():
    """Create sample tags."""
    return [
        Tag(value="announcement", label="Announcement"),
        Tag(value="product", label="Product"),
        Tag(value="tech", label="Technology"),
    ]


@pytest.fixture
def sample_twitter_post(sample_post_content):
    """Create a sample Twitter post."""
    return Post(
        integration=Integration(id="tw-123"),
        value=[sample_post_content],
        group="main",
        settings=TwitterSettings(),
    )


@pytest.fixture
def sample_create_post(sample_twitter_post, sample_tags):
    """Create a sample CreatePost object."""
    return CreatePost(
        type="schedule",
        short_link=True,
        date=datetime(2024, 12, 25, 15, 0, 0).isoformat() + "Z",
        tags=sample_tags,
        posts=[sample_twitter_post],
    )


@pytest.fixture
def temp_image_file(tmp_path):
    """Create a temporary image file for testing."""
    image_path = tmp_path / "test_image.jpg"
    # Create a minimal JPEG header (not a valid image, but good enough for tests)
    image_path.write_bytes(b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01\x01\x00\x00\x01\x00\x01\x00\x00")
    return image_path


@pytest.fixture
def mock_successful_responses(mock_httpx_response, sample_integrations):
    """Create a set of successful mock responses."""
    return {
        "integrations": mock_httpx_response(json_data=sample_integrations),
        "post_created": mock_httpx_response(
            json_data={
                "id": "post-abc123",
                "status": "scheduled",
                "scheduled_for": "2024-12-25T15:00:00Z",
            }
        ),
        "upload_success": mock_httpx_response(
            json_data={
                "id": "media-xyz789",
                "url": "https://cdn.postiz.com/media-xyz789.jpg",
                "size": 1024576,
                "type": "image/jpeg",
            }
        ),
        "posts_list": mock_httpx_response(
            json_data={
                "posts": [
                    {
                        "id": "post-1",
                        "status": "published",
                        "published_at": "2024-01-01T12:00:00Z",
                        "platforms": ["twitter", "instagram"],
                    },
                    {
                        "id": "post-2",
                        "status": "scheduled",
                        "scheduled_for": "2024-01-02T12:00:00Z",
                        "platforms": ["reddit"],
                    },
                ],
                "total": 2,
                "page": 1,
                "per_page": 20,
            }
        ),
        "delete_success": mock_httpx_response(status_code=204),
    }


@pytest.fixture
def mock_error_responses(mock_httpx_response):
    """Create a set of error mock responses."""
    return {
        "unauthorized": mock_httpx_response(
            status_code=401, json_data={"error": "Unauthorized", "message": "Invalid API key"}
        ),
        "not_found": mock_httpx_response(
            status_code=404, json_data={"error": "Not Found", "message": "Resource not found"}
        ),
        "validation_error": mock_httpx_response(
            status_code=422,
            json_data={
                "error": "Validation Error",
                "message": "Invalid request data",
                "details": {
                    "posts": ["At least one post is required"],
                    "date": ["Invalid date format"],
                },
            },
        ),
        "rate_limit": mock_httpx_response(
            status_code=429,
            json_data={"error": "Rate Limit", "message": "Too many requests"},
            headers={"X-RateLimit-Reset": "1704067200"},
        ),
        "server_error": mock_httpx_response(
            status_code=500, json_data={"error": "Internal Server Error"}
        ),
    }


@pytest.fixture
def postiz_client_factory(test_settings):
    """Factory for creating Postiz clients with different configurations."""

    def _create_client(**kwargs):
        settings = test_settings.model_copy(update=kwargs)
        return Postiz(settings=settings)

    return _create_client


# Pytest configuration
def pytest_configure(config):
    """Configure pytest with custom markers."""
    config.addinivalue_line("markers", "integration: mark test as an integration test")
    config.addinivalue_line("markers", "slow: mark test as slow running")
    config.addinivalue_line("markers", "requires_api_key: mark test as requiring real API key")
