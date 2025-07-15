# Postiz Python SDK

A Python SDK for [Postiz](https://postiz.com) - Schedule and manage social media posts across multiple platforms.

## Features

- 🚀 **Full API Coverage**: All Postiz API endpoints implemented
- 🔒 **Type Safety**: Full type hints with Pydantic v2 models
- 🐍 **Pythonic Interface**: Use snake_case in your code, automatically converts to camelCase for API
- ⚡ **Performance**: Lazy loading of models for faster imports
- 🔧 **Configurable**: Environment variables and settings support
- 🌐 **Multi-Platform**: Support for all major social media platforms
- 📁 **File Uploads**: Easy media upload functionality
- 🔄 **Async Ready**: Async support coming soon

## Installation

```bash
pip install postiz
```

Or install with UV (recommended):

```bash
uv pip install postiz
```

## Quick Start

```python
from postiz import Postiz

# Initialize client
client = Postiz(api_key="your-api-key")

# Get integrations
integrations = client.integrations()

# Upload an image
upload_result = client.upload("path/to/image.jpg")

# Create a post
from postiz.models import CreatePost, Post, PostContent, Integration, TwitterSettings

post = CreatePost(
    type="now",  # or "draft" or "schedule"
    short_link=True,  # Note: using snake_case
    date="2024-01-01T14:00:00Z",
    tags=[],
    posts=[
        Post(
            integration=Integration(id="your-integration-id"),
            value=[PostContent(
                content="Hello from Python! 🐍",
                id="1",
                image=[]
            )],
            group="main",
            settings=TwitterSettings()
        )
    ]
)

result = client.post(post)
```

## Configuration

### Environment Variables

Create a `.env` file or set environment variables:

```env
POSTIZ_API_KEY=your-api-key
POSTIZ_BASE_URL=https://api.postiz.com  # Optional, for self-hosted
POSTIZ_TIMEOUT=30  # Optional, request timeout in seconds
POSTIZ_MAX_RETRIES=3  # Optional, max retry attempts
POSTIZ_VERIFY_SSL=true  # Optional, SSL verification
```

### Using Settings

```python
from postiz import Postiz, PostizSettings

# Load from environment
settings = PostizSettings()
client = Postiz(settings=settings)

# Or create manually
settings = PostizSettings(
    api_key="your-api-key",
    base_url="https://your-instance.postiz.com",
    timeout=60
)
client = Postiz(settings=settings)
```

## Naming Conventions

This SDK follows Python naming conventions while maintaining compatibility with the Postiz API:

- **In your Python code**: Use `snake_case` for all field names
- **API communication**: The SDK automatically converts between `snake_case` and `camelCase`
- **Model validation**: Accepts both `snake_case` and `camelCase` input

```python
# Write Python code naturally with snake_case
post = CreatePost(
    type="schedule",
    short_link=True,  # Python style
    date="2024-01-01T14:00:00Z",
    # ...
)

# The SDK converts to camelCase when sending to API:
# {
#   "type": "schedule",
#   "shortLink": true,  # Automatically converted
#   "date": "2024-01-01T14:00:00Z"
# }

# When receiving data from API, both formats work:
data = {"shortLink": True}  # camelCase from API
post = CreatePost.model_validate(data)  # Works!
print(post.short_link)  # True (accessed as snake_case)
```

## Supported Platforms

- **X (Twitter)** - `TwitterSettings`
- **Reddit** - `RedditSettings`
- **Instagram** - `InstagramSettings`
- **LinkedIn** - `LinkedInSettings`
- **YouTube** - `YoutubeSettings`
- **TikTok** - `TikTokSettings`
- **Pinterest** - `PinterestSettings`
- **Discord** - `DiscordSettings`
- **Slack** - `SlackSettings`
- **Dribbble** - `DribbbleSettings`
- **Lemmy** - `LemmySettings`
- **Facebook** - Supported (no specific settings)
- **Threads** - Supported (no specific settings)
- **Mastodon** - Supported (no specific settings)
- **Bluesky** - Supported (no specific settings)
- And more...

## API Methods

### `post(posts: CreatePost) -> dict`
Schedule or publish posts across platforms.

### `post_list(filters: GetPosts) -> dict`
Retrieve posts with filtering options.

### `upload(file: Union[bytes, Path, str], extension: str = None) -> dict`
Upload media files for use in posts.

### `integrations() -> list[dict]`
Get all connected social media integrations.

### `delete_post(post_id: str) -> Response`
Delete a scheduled or published post.

## Advanced Usage

### Context Manager

```python
with Postiz(api_key="your-api-key") as client:
    # Client will automatically close connections
    integrations = client.integrations()
```

### Custom HTTP Client

```python
import httpx

custom_client = httpx.Client(
    timeout=60,
    headers={"User-Agent": "MyApp/1.0"}
)

postiz = Postiz(
    api_key="your-api-key",
    client=custom_client
)
```

### Error Handling

```python
from postiz import PostizError, APIError

try:
    result = client.post(post_data)
except APIError as e:
    print(f"API error: {e.message}")
    print(f"Status code: {e.status_code}")
    print(f"Response data: {e.response_body}")
except PostizError as e:
    print(f"SDK error: {e}")
```

## Development

### Install with development dependencies

```bash
pip install -e ".[dev]"
```

### Run tests

```bash
pytest
```

### Type checking

```bash
mypy postiz
```

### Linting and formatting

```bash
ruff check postiz
black postiz
```

## MCP Server Integration

This SDK is designed to work seamlessly with Model Context Protocol (MCP) servers. You can use environment variables from your MCP configuration:

```python
# In your MCP server
from postiz import Postiz, PostizSettings

# Settings will automatically load from environment
settings = PostizSettings()
postiz_client = Postiz(settings=settings)
```

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## License

This project is licensed under the MIT License.