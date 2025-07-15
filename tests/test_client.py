"""Tests for Postiz client functionality."""

import io
from pathlib import Path
from unittest.mock import Mock, patch

import httpx
import pytest

from postiz import Postiz, PostizAPIError, PostizError
from postiz.models import (
    CreatePost,
    GetPosts,
    Integration,
    Media,
    Post,
    PostContent,
    Tag,
    TwitterSettings,
)
from postiz.settings import PostizSettings


@pytest.fixture
def mock_httpx_client():
    """Create a mock httpx client."""
    return Mock(spec=httpx.Client)


@pytest.fixture
def postiz_client(mock_httpx_client):
    """Create a Postiz client with mocked httpx."""
    return Postiz(api_key="test-key", client=mock_httpx_client)


@pytest.fixture
def sample_post_data():
    """Create sample post data with proper model."""
    return CreatePost(
        type="now",
        short_link=True,
        date="2024-01-01T12:00:00Z",
        tags=[Tag(value="test", label="Test")],
        posts=[
            Post(
                integration=Integration(id="test-integration"),
                value=[PostContent(content="Test post", id="1", image=[])],
                group="main",
                settings=TwitterSettings(),
            )
        ],
    )


@pytest.fixture
def mock_success_response():
    """Create a mock successful response."""
    response = Mock(spec=httpx.Response)
    response.status_code = 200
    response.json.return_value = {"id": "post-123", "status": "scheduled"}
    response.raise_for_status = Mock()
    return response


@pytest.fixture
def mock_error_response():
    """Create a mock error response."""
    response = Mock(spec=httpx.Response)
    response.status_code = 400
    response.json.return_value = {"message": "Invalid post data", "code": "INVALID_DATA"}

    # Create proper request mock
    request = Mock(spec=httpx.Request)

    # Raise HTTPStatusError when raise_for_status is called
    response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "400 Bad Request", request=request, response=response
    )
    return response


class TestClientInitialization:
    """Test client initialization scenarios."""

    def test_init_with_api_key_only(self):
        """Test initialization with just API key."""
        client = Postiz(api_key="test-key")
        assert client._api_key == "test-key"
        assert client._base_url == "https://api.postiz.com"
        assert client._owns_client is True

    def test_init_with_custom_base_url(self):
        """Test initialization with custom base URL."""
        client = Postiz(api_key="test-key", base_url="https://custom.postiz.com/")
        assert client._base_url == "https://custom.postiz.com"  # Trailing slash removed

    def test_init_with_settings_object(self):
        """Test initialization with PostizSettings."""
        settings = PostizSettings(
            api_key="settings-key",
            base_url="https://custom.postiz.com",
            timeout=60,
            verify_ssl=False,
        )
        client = Postiz(settings=settings)
        assert client._api_key == "settings-key"
        assert client._base_url == "https://custom.postiz.com"

    def test_init_with_override_params(self):
        """Test that direct params override settings."""
        settings = PostizSettings(api_key="settings-key", base_url="https://settings.postiz.com")
        client = Postiz(
            api_key="override-key", base_url="https://override.postiz.com", settings=settings
        )
        assert client._api_key == "override-key"
        assert client._base_url == "https://override.postiz.com"

    def test_init_with_custom_client(self, mock_httpx_client):
        """Test initialization with custom httpx client."""
        client = Postiz(api_key="test-key", client=mock_httpx_client)
        assert client._owns_client is False
        assert client._client is mock_httpx_client

    @patch.dict(
        "os.environ", {"POSTIZ_API_KEY": "env-key", "POSTIZ_BASE_URL": "https://env.postiz.com"}
    )
    def test_init_from_environment(self):
        """Test initialization from environment variables."""
        settings = PostizSettings()
        client = Postiz(settings=settings)
        assert client._api_key == "env-key"
        assert client._base_url == "https://env.postiz.com"


class TestContextManager:
    """Test context manager functionality."""

    def test_context_manager_with_owned_client(self):
        """Test context manager closes owned client."""
        client = Postiz(api_key="test-key")
        mock_close = Mock()
        client._client.close = mock_close

        with client:
            pass

        mock_close.assert_called_once()

    def test_context_manager_with_provided_client(self, mock_httpx_client):
        """Test context manager doesn't close provided client."""
        with Postiz(api_key="test-key", client=mock_httpx_client) as client:
            assert client._owns_client is False

        mock_httpx_client.close.assert_not_called()


class TestPostCreation:
    """Test post creation functionality."""

    def test_post_with_model_object(
        self, postiz_client, mock_httpx_client, sample_post_data, mock_success_response
    ):
        """Test creating post with CreatePost model."""
        mock_httpx_client.post.return_value = mock_success_response

        result = postiz_client.post(sample_post_data)

        # Verify result
        assert result == {"id": "post-123", "status": "scheduled"}

        # Verify API call
        mock_httpx_client.post.assert_called_once()
        call_args = mock_httpx_client.post.call_args

        # Check URL
        assert call_args[0][0] == "https://api.postiz.com/public/v1/posts"

        # Check headers
        assert call_args[1]["headers"]["Authorization"] == "test-key"
        assert call_args[1]["headers"]["Content-Type"] == "application/json"

        # Check data is properly serialized with camelCase
        json_data = call_args[1]["json"]
        assert json_data["type"] == "now"
        assert json_data["shortLink"] is True  # camelCase
        assert "posts" in json_data

    def test_post_with_dict(self, postiz_client, mock_httpx_client, mock_success_response):
        """Test creating post with dictionary."""
        mock_httpx_client.post.return_value = mock_success_response

        post_dict = {
            "type": "draft",
            "shortLink": False,
            "date": "2024-01-01T12:00:00Z",
            "posts": [],
        }

        result = postiz_client.post(post_dict)

        assert result == {"id": "post-123", "status": "scheduled"}
        mock_httpx_client.post.assert_called_once()

    def test_post_api_error(
        self, postiz_client, mock_httpx_client, sample_post_data, mock_error_response
    ):
        """Test post creation with API error."""
        mock_httpx_client.post.return_value = mock_error_response

        with pytest.raises(PostizAPIError) as exc_info:
            postiz_client.post(sample_post_data)

        error = exc_info.value
        assert error.status_code == 400
        assert "Invalid post data" in str(error)
        assert error.response_data == {"message": "Invalid post data", "code": "INVALID_DATA"}

    def test_post_network_error(self, postiz_client, mock_httpx_client, sample_post_data):
        """Test post creation with network error."""
        mock_httpx_client.post.side_effect = httpx.ConnectError("Connection failed")

        with pytest.raises(httpx.ConnectError):
            postiz_client.post(sample_post_data)


class TestPostList:
    """Test post listing functionality."""

    def test_post_list_with_model(self, postiz_client, mock_httpx_client):
        """Test getting posts with GetPosts model."""
        filters = GetPosts(week=1, day=15, display="week", month=1, year=2024, customer="cust-123")

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"posts": [], "total": 0, "page": 1}
        mock_httpx_client.get.return_value = mock_response

        result = postiz_client.post_list(filters)

        # Verify result
        assert result["total"] == 0

        # Verify API call
        mock_httpx_client.get.assert_called_once()
        call_args = mock_httpx_client.get.call_args
        url = call_args[0][0]

        # Check query parameters
        assert "week=1" in url
        assert "day=15" in url
        assert "display=week" in url
        assert "month=1" in url
        assert "year=2024" in url
        assert "customer=cust-123" in url

    def test_post_list_with_dict(self, postiz_client, mock_httpx_client):
        """Test getting posts with dictionary filters."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"posts": [{"id": "post-1"}], "total": 1}
        mock_httpx_client.get.return_value = mock_response

        filters_dict = {"week": 10, "day": 1, "display": "month", "month": 3, "year": 2024}

        result = postiz_client.post_list(filters_dict)

        assert result["total"] == 1
        assert len(result["posts"]) == 1

    def test_post_list_excludes_none_values(self, postiz_client, mock_httpx_client):
        """Test that None values are excluded from query params."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"posts": [], "total": 0}
        mock_httpx_client.get.return_value = mock_response

        filters_dict = {
            "week": 1,
            "day": 1,
            "display": "day",
            "month": 1,
            "year": 2024,
            "customer": None,  # Should be excluded
        }

        postiz_client.post_list(filters_dict)

        call_args = mock_httpx_client.get.call_args
        url = call_args[0][0]

        # customer=None should not appear in URL
        assert "customer=None" not in url
        assert "customer=" not in url or "customer=" not in url.split("?")[1]


class TestFileUpload:
    """Test file upload functionality."""

    def test_upload_with_bytes(self, postiz_client, mock_httpx_client):
        """Test uploading file as bytes."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "id": "media-123",
            "url": "https://cdn.postiz.com/media-123.jpg",
        }
        mock_httpx_client.post.return_value = mock_response

        file_content = b"fake image data"
        result = postiz_client.upload(file_content, extension="jpg")

        # Verify result
        assert result["id"] == "media-123"
        assert "url" in result

        # Verify API call
        mock_httpx_client.post.assert_called_once()
        call_args = mock_httpx_client.post.call_args

        # Check URL
        assert call_args[0][0] == "https://api.postiz.com/public/v1/upload"

        # Check files parameter
        assert "files" in call_args[1]
        files = call_args[1]["files"]
        assert "file" in files
        assert files["file"][0] == "upload.jpg"  # filename
        assert files["file"][1] == file_content  # content

    def test_upload_with_bytesio(self, postiz_client, mock_httpx_client):
        """Test uploading file as BytesIO."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": "media-123"}
        mock_httpx_client.post.return_value = mock_response

        file_io = io.BytesIO(b"image data from BytesIO")
        result = postiz_client.upload(file_io, extension="png", filename="custom.png")

        # Verify files parameter
        call_args = mock_httpx_client.post.call_args
        files = call_args[1]["files"]
        assert files["file"][0] == "custom.png"

    def test_upload_with_path(self, postiz_client, mock_httpx_client, tmp_path):
        """Test uploading file from Path."""
        # Create temporary file
        test_file = tmp_path / "test_image.jpg"
        test_file.write_bytes(b"test image content")

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": "media-123"}
        mock_httpx_client.post.return_value = mock_response

        result = postiz_client.upload(test_file)

        # Verify files parameter
        call_args = mock_httpx_client.post.call_args
        files = call_args[1]["files"]
        assert files["file"][0] == "test_image.jpg"
        assert files["file"][1] == b"test image content"

    def test_upload_with_string_path(self, postiz_client, mock_httpx_client, tmp_path):
        """Test uploading file from string path."""
        test_file = tmp_path / "test.png"
        test_file.write_bytes(b"png content")

        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": "media-123"}
        mock_httpx_client.post.return_value = mock_response

        result = postiz_client.upload(str(test_file))

        call_args = mock_httpx_client.post.call_args
        files = call_args[1]["files"]
        assert files["file"][0] == "test.png"

    def test_upload_nonexistent_file(self, postiz_client):
        """Test uploading nonexistent file raises error."""
        with pytest.raises(PostizError) as exc_info:
            postiz_client.upload("/nonexistent/file.jpg")

        assert "File not found" in str(exc_info.value)

    def test_upload_headers(self, postiz_client, mock_httpx_client):
        """Test upload doesn't set Content-Type header."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = {"id": "media-123"}
        mock_httpx_client.post.return_value = mock_response

        postiz_client.upload(b"data", extension="jpg")

        call_args = mock_httpx_client.post.call_args
        headers = call_args[1]["headers"]

        # Should have Authorization but not Content-Type (httpx handles multipart)
        assert headers["Authorization"] == "test-key"
        assert "Content-Type" not in headers


class TestIntegrations:
    """Test integrations endpoint."""

    def test_get_integrations(self, postiz_client, mock_httpx_client):
        """Test getting integrations list."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = [
            {"id": "int-1", "platform": "twitter", "name": "@myaccount"},
            {"id": "int-2", "platform": "instagram", "name": "myinsta"},
            {"id": "int-3", "platform": "reddit", "name": "u/myreddit"},
        ]
        mock_httpx_client.get.return_value = mock_response

        result = postiz_client.integrations()

        # Verify result
        assert len(result) == 3
        assert result[0]["platform"] == "twitter"
        assert result[1]["platform"] == "instagram"
        assert result[2]["platform"] == "reddit"

        # Verify API call
        mock_httpx_client.get.assert_called_once()
        call_args = mock_httpx_client.get.call_args
        assert call_args[0][0] == "https://api.postiz.com/public/v1/integrations"

    def test_integrations_empty_list(self, postiz_client, mock_httpx_client):
        """Test getting empty integrations list."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.return_value = []
        mock_httpx_client.get.return_value = mock_response

        result = postiz_client.integrations()

        assert result == []
        assert isinstance(result, list)


class TestDeletePost:
    """Test post deletion functionality."""

    def test_delete_post_success(self, postiz_client, mock_httpx_client):
        """Test successful post deletion."""
        mock_response = Mock(spec=httpx.Response)
        mock_response.status_code = 204
        mock_response.request = Mock()
        mock_response.request.method = "DELETE"
        mock_httpx_client.delete.return_value = mock_response

        result = postiz_client.delete_post("post-123")

        # DELETE returns the response object
        assert result == mock_response
        assert result.status_code == 204

        # Verify API call
        mock_httpx_client.delete.assert_called_once()
        call_args = mock_httpx_client.delete.call_args
        assert call_args[0][0] == "https://api.postiz.com/public/v1/posts/post-123"

    def test_delete_post_not_found(self, postiz_client, mock_httpx_client):
        """Test deleting non-existent post."""
        mock_response = Mock()
        mock_response.status_code = 404
        mock_response.json.return_value = {"message": "Post not found"}

        request_mock = Mock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "404 Not Found", request=request_mock, response=mock_response
        )
        mock_httpx_client.delete.return_value = mock_response

        with pytest.raises(PostizAPIError) as exc_info:
            postiz_client.delete_post("nonexistent-post")

        assert exc_info.value.status_code == 404
        assert "Post not found" in str(exc_info.value)


class TestErrorHandling:
    """Test error handling scenarios."""

    def test_json_parse_error(self, postiz_client, mock_httpx_client):
        """Test handling of invalid JSON response."""
        mock_response = Mock()
        mock_response.status_code = 200
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_response.request = Mock()
        mock_response.request.method = "GET"
        mock_httpx_client.get.return_value = mock_response

        with pytest.raises(PostizError) as exc_info:
            postiz_client.integrations()

        assert "Failed to parse response JSON" in str(exc_info.value)

    def test_http_500_error(self, postiz_client, mock_httpx_client):
        """Test handling of server errors."""
        mock_response = Mock()
        mock_response.status_code = 500
        mock_response.json.side_effect = Exception("No JSON")

        request_mock = Mock()
        mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "500 Internal Server Error", request=request_mock, response=mock_response
        )
        mock_httpx_client.get.return_value = mock_response

        with pytest.raises(PostizAPIError) as exc_info:
            postiz_client.integrations()

        assert exc_info.value.status_code == 500

    def test_timeout_error(self, postiz_client, mock_httpx_client):
        """Test handling of timeout errors."""
        mock_httpx_client.get.side_effect = httpx.TimeoutException("Request timed out")

        with pytest.raises(httpx.TimeoutException):
            postiz_client.integrations()


class TestAsyncMethods:
    """Test async method stubs."""

    @pytest.mark.asyncio
    async def test_async_not_implemented(self, postiz_client):
        """Test that async methods raise NotImplementedError."""
        with pytest.raises(NotImplementedError) as exc_info:
            await postiz_client.apost({})
        assert "Async support coming soon" in str(exc_info.value)

        with pytest.raises(NotImplementedError):
            await postiz_client.apost_list({})

        with pytest.raises(NotImplementedError):
            await postiz_client.aupload(b"data")

        with pytest.raises(NotImplementedError):
            await postiz_client.aintegrations()

        with pytest.raises(NotImplementedError):
            await postiz_client.adelete_post("post-123")
