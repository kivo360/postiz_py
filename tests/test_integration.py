"""Integration tests for Postiz SDK."""

import json
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch

import httpx
import pytest

from postiz import Postiz, PostizSettings
from postiz.models import (
    Collaborator,
    CreatePost,
    DiscordSettings,
    GetPosts,
    InstagramSettings,
    Integration,
    LinkedInSettings,
    Media,
    Post,
    PostContent,
    RedditConfig,
    RedditFlair,
    RedditSettings,
    RedditValue,
    Tag,
    TikTokSettings,
    TwitterSettings,
    YoutubeSettings,
    YoutubeTag,
)


class TestEndToEndScenarios:
    """Test complete end-to-end scenarios."""

    @pytest.fixture
    def mock_transport(self):
        """Create a mock transport for httpx."""
        return Mock(spec=httpx.HTTPTransport)

    @pytest.fixture
    def client_with_mock_transport(self, mock_transport):
        """Create a client with mocked transport."""
        httpx_client = httpx.Client(transport=mock_transport)
        return Postiz(api_key="test-key", client=httpx_client)

    def test_complete_posting_workflow(self, client_with_mock_transport, mock_transport):
        """Test complete workflow: get integrations, upload media, create post."""
        # Step 1: Get integrations
        integrations_response = httpx.Response(
            200,
            json=[
                {"id": "tw-123", "platform": "twitter", "name": "@testaccount"},
                {"id": "ig-456", "platform": "instagram", "name": "testgram"},
                {"id": "rd-789", "platform": "reddit", "name": "u/testuser"},
            ],
            request=Mock(url="https://api.postiz.com/public/v1/integrations"),
        )

        # Step 2: Upload media
        upload_response = httpx.Response(
            200,
            json={
                "id": "media-001",
                "url": "https://cdn.postiz.com/media-001.jpg",
                "thumbnail": "https://cdn.postiz.com/media-001-thumb.jpg",
            },
            request=Mock(url="https://api.postiz.com/public/v1/upload"),
        )

        # Step 3: Create post
        create_response = httpx.Response(
            200,
            json={
                "id": "post-abc123",
                "status": "scheduled",
                "scheduled_for": "2024-12-25T15:00:00Z",
                "posts": [
                    {"platform": "twitter", "status": "scheduled"},
                    {"platform": "instagram", "status": "scheduled"},
                    {"platform": "reddit", "status": "scheduled"},
                ],
            },
            request=Mock(url="https://api.postiz.com/public/v1/posts"),
        )

        # Configure mock transport
        mock_transport.handle_request.side_effect = [
            integrations_response,
            upload_response,
            create_response,
        ]

        # Execute workflow
        with client_with_mock_transport as client:
            # Get integrations
            integrations = client.integrations()
            assert len(integrations) == 3

            # Upload media
            upload_result = client.upload(b"fake image data", extension="jpg")
            media_id = upload_result["id"]

            # Create multi-platform post
            tomorrow = datetime.now() + timedelta(days=1)
            post_data = CreatePost(
                type="schedule",
                short_link=True,
                date=tomorrow.isoformat() + "Z",
                tags=[
                    Tag(value="announcement", label="Announcement"),
                    Tag(value="product", label="Product Launch"),
                ],
                posts=[
                    # Twitter post
                    Post(
                        integration=Integration(id=integrations[0]["id"]),
                        value=[
                            PostContent(
                                content="🚀 Big announcement tomorrow! Stay tuned... #product #launch",
                                id="tw-content-1",
                                image=[],
                            )
                        ],
                        group="main",
                        settings=TwitterSettings(community="tech"),
                    ),
                    # Instagram post with uploaded media
                    Post(
                        integration=Integration(id=integrations[1]["id"]),
                        value=[
                            PostContent(
                                content="Something amazing is coming! 🎉\n\n#productlaunch #tech #innovation",
                                id="ig-content-1",
                                image=[
                                    Media(
                                        id=media_id,
                                        path=upload_result["url"],
                                        thumbnail=upload_result.get("thumbnail"),
                                    )
                                ],
                            )
                        ],
                        group="main",
                        settings=InstagramSettings(
                            post_type="post", collaborators=[Collaborator(label="@techpartner")]
                        ),
                    ),
                    # Reddit post
                    Post(
                        integration=Integration(id=integrations[2]["id"]),
                        value=[
                            PostContent(
                                content="We're excited to announce our biggest product update yet!",
                                id="rd-content-1",
                                image=[],
                            )
                        ],
                        group="main",
                        settings=RedditSettings(
                            subreddit=[
                                RedditValue(
                                    value=RedditConfig(
                                        subreddit="r/technology",
                                        title="Major Product Announcement - Revolutionary Update",
                                        type="text",
                                        url="",
                                        is_flair_required=True,
                                        flair=RedditFlair(id="news", name="News"),
                                        media=[],
                                    )
                                )
                            ]
                        ),
                    ),
                ],
            )

            result = client.post(post_data)

            # Verify result
            assert result["id"] == "post-abc123"
            assert result["status"] == "scheduled"
            assert len(result["posts"]) == 3

    def test_real_world_tiktok_post(self, client_with_mock_transport, mock_transport):
        """Test real-world TikTok posting scenario with all settings."""
        # Mock responses
        mock_transport.handle_request.return_value = httpx.Response(
            200,
            json={"id": "tiktok-post-123", "status": "published"},
            request=Mock(url="https://api.postiz.com/public/v1/posts"),
        )

        # Create TikTok post with all settings
        tiktok_post = CreatePost(
            type="now",
            short_link=False,
            date=datetime.now().isoformat() + "Z",
            tags=[Tag(value="dance", label="Dance"), Tag(value="viral", label="Viral")],
            posts=[
                Post(
                    integration=Integration(id="tiktok-integration-123"),
                    value=[
                        PostContent(
                            content="Check out this amazing dance! 💃 #dance #viral #fyp",
                            id="tiktok-content-1",
                            image=[],  # TikTok video would be uploaded separately
                        )
                    ],
                    group="main",
                    settings=TikTokSettings(
                        privacy_level="PUBLIC_TO_EVERYONE",
                        duet=True,
                        stitch=True,
                        comment=True,
                        auto_add_music="yes",
                        brand_content_toggle=False,
                        brand_organic_toggle=False,
                        content_posting_method="DIRECT_POST",
                    ),
                )
            ],
        )

        result = client_with_mock_transport.post(tiktok_post)

        # Verify the request was made correctly
        assert result["id"] == "tiktok-post-123"
        assert result["status"] == "published"

        # Check the actual request data
        request_call = mock_transport.handle_request.call_args[0][0]
        body_bytes = request_call.content
        body_data = json.loads(body_bytes)

        # Verify TikTok-specific field formatting
        tiktok_settings = body_data["posts"][0]["settings"]

        assert tiktok_settings["__type"] == "tiktok"
        assert tiktok_settings["autoAddMusic"] == "yes"  # Special casing preserved
        assert tiktok_settings["privacyLevel"] == "PUBLIC_TO_EVERYONE"


class TestRealWorldUseCases:
    """Test real-world use cases and patterns."""

    def test_bulk_scheduling(self):
        """Test scheduling posts for an entire week."""
        base_date = datetime(2024, 12, 23, 14, 0, 0)  # Monday 2pm
        posts_for_week = []

        # Create posts for each day of the week
        for day in range(7):
            post_date = base_date + timedelta(days=day)

            posts_for_week.append(
                Post(
                    integration=Integration(id=f"twitter-{day}"),
                    value=[
                        PostContent(
                            content=f"Daily tip #{day + 1}: Always test your code! 🧪",
                            id=f"content-{day}",
                        )
                    ],
                    group="daily-tips",
                    settings=TwitterSettings(),
                )
            )

        # Create the bulk post
        bulk_post = CreatePost(
            type="schedule",
            short_link=True,
            date=base_date.isoformat() + "Z",
            inter=86400,  # 24 hours between posts
            tags=[Tag(value="tips", label="Daily Tips")],
            posts=posts_for_week,
        )

        assert len(bulk_post.posts) == 7
        assert bulk_post.inter == 86400

    def test_multi_language_content(self):
        """Test posting content in multiple languages."""
        posts = [
            # English
            Post(
                integration=Integration(id="twitter-en"),
                value=[PostContent(content="Hello world! 👋 Welcome to our community!", id="en-1")],
                group="welcome",
                settings=TwitterSettings(),
            ),
            # Spanish
            Post(
                integration=Integration(id="twitter-es"),
                value=[
                    PostContent(
                        content="¡Hola mundo! 👋 ¡Bienvenidos a nuestra comunidad!", id="es-1"
                    )
                ],
                group="welcome",
                settings=TwitterSettings(),
            ),
            # Japanese
            Post(
                integration=Integration(id="twitter-ja"),
                value=[
                    PostContent(
                        content="こんにちは世界！👋 私たちのコミュニティへようこそ！", id="ja-1"
                    )
                ],
                group="welcome",
                settings=TwitterSettings(),
            ),
            # Arabic (RTL)
            Post(
                integration=Integration(id="twitter-ar"),
                value=[PostContent(content="مرحبا بالعالم! 👋 مرحبا بكم في مجتمعنا!", id="ar-1")],
                group="welcome",
                settings=TwitterSettings(),
            ),
        ]

        multi_lang_post = CreatePost(type="now", date=datetime.now().isoformat() + "Z", posts=posts)

        # Verify all languages are included
        assert len(multi_lang_post.posts) == 4
        contents = [post.value[0].content for post in multi_lang_post.posts]
        assert any("Hello" in c for c in contents)
        assert any("Hola" in c for c in contents)
        assert any("こんにちは" in c for c in contents)
        assert any("مرحبا" in c for c in contents)

    def test_media_carousel_post(self):
        """Test creating Instagram carousel with multiple images."""
        carousel_media = [
            Media(id=f"img-{i}", path=f"/carousel-{i}.jpg", alt=f"Slide {i}") for i in range(1, 6)
        ]

        carousel_post = Post(
            integration=Integration(id="instagram-main"),
            value=[
                PostContent(
                    content="Swipe to see our journey! ➡️\n\n1️⃣ Where we started\n2️⃣ The challenges\n3️⃣ The breakthrough\n4️⃣ The growth\n5️⃣ Where we are now\n\n#startup #journey #growth",
                    id="carousel-1",
                    image=carousel_media,
                )
            ],
            group="main",
            settings=InstagramSettings(post_type="post", collaborators=[]),
        )

        assert len(carousel_post.value[0].image) == 5
        assert all(media.alt for media in carousel_post.value[0].image)

    def test_youtube_with_comprehensive_tags(self):
        """Test YouTube post with comprehensive tag strategy."""
        youtube_tags = [
            # Primary tags
            YoutubeTag(value="python", label="Python Programming"),
            YoutubeTag(value="tutorial", label="Tutorial"),
            YoutubeTag(value="programming", label="Programming"),
            # Long-tail tags
            YoutubeTag(value="python-for-beginners", label="Python for Beginners"),
            YoutubeTag(value="learn-python-2024", label="Learn Python 2024"),
            YoutubeTag(value="python-tutorial-series", label="Python Tutorial Series"),
            # Trending tags
            YoutubeTag(value="coding", label="Coding"),
            YoutubeTag(value="tech", label="Technology"),
            YoutubeTag(value="developer", label="Developer"),
            # Specific tags
            YoutubeTag(value="web-scraping", label="Web Scraping"),
            YoutubeTag(value="data-science", label="Data Science"),
            YoutubeTag(value="machine-learning", label="Machine Learning"),
        ]

        youtube_post = Post(
            integration=Integration(id="youtube-channel"),
            value=[
                PostContent(content="In this video, we'll explore Python web scraping!", id="yt-1")
            ],
            group="tutorials",
            settings=YoutubeSettings(
                title="Python Web Scraping Tutorial - Complete Guide 2024",
                type="video",
                thumbnail=Media(
                    id="yt-thumb",
                    path="/youtube-thumbnail.jpg",
                    alt="Python Web Scraping Tutorial Thumbnail",
                ),
                tags=youtube_tags,
            ),
        )

        assert len(youtube_post.settings.tags) == 12  # type: ignore
        assert youtube_post.settings.thumbnail.alt == "Python Web Scraping Tutorial Thumbnail"  # type: ignore


class TestErrorRecovery:
    """Test error handling and recovery scenarios."""

    def test_partial_success_handling(self):
        """Test handling partial success when some platforms fail."""
        # Create a post for multiple platforms
        multi_platform_post = CreatePost(
            type="now",
            date=datetime.now().isoformat() + "Z",
            posts=[
                Post(
                    integration=Integration(id="twitter-1"),
                    value=[PostContent(content="Post 1", id="1")],
                    group="main",
                    settings=TwitterSettings(),
                ),
                Post(
                    integration=Integration(id="instagram-1"),
                    value=[PostContent(content="Post 2", id="2")],
                    group="main",
                    settings=InstagramSettings(post_type="post"),
                ),
                Post(
                    integration=Integration(id="linkedin-1"),
                    value=[PostContent(content="Post 3", id="3")],
                    group="main",
                    settings=LinkedInSettings(post_as_images_carousel=False),
                ),
            ],
        )

        # In real scenario, API might return partial success
        mock_response = {
            "id": "batch-123",
            "status": "partial_success",
            "results": [
                {"platform": "twitter", "status": "success", "id": "tw-post-1"},
                {"platform": "instagram", "status": "failed", "error": "Media required"},
                {"platform": "linkedin", "status": "success", "id": "li-post-1"},
            ],
        }

        # Application would need to handle this appropriately
        successful = [r for r in mock_response["results"] if r["status"] == "success"]
        failed = [r for r in mock_response["results"] if r["status"] == "failed"]

        assert len(successful) == 2
        assert len(failed) == 1
        assert failed[0]["platform"] == "instagram"

    def test_retry_with_fixed_data(self):
        """Test retrying failed post with corrected data."""
        # Original post that might fail
        original_post = Post(
            integration=Integration(id="discord-1"),
            value=[PostContent(content="Check out our Discord!", id="1")],
            group="main",
            settings=DiscordSettings(channel=""),  # Empty channel might cause error
        )

        # Fixed version with proper channel
        fixed_post = Post(
            integration=Integration(id="discord-1"),
            value=[PostContent(content="Check out our Discord! Join us in #general", id="1")],
            group="main",
            settings=DiscordSettings(channel="#general"),
        )

        assert original_post.settings.channel == ""  # type: ignore
        assert fixed_post.settings.channel == "#general"  # type: ignore


class TestDataValidation:
    """Test data validation in real scenarios."""

    def test_filter_boundary_conditions(self):
        """Test GetPosts filters with boundary values."""
        # Last week of year
        filters1 = GetPosts(week=52, day=31, display="week", month=12, year=2024)
        assert filters1.week == 52

        # First week of year
        filters2 = GetPosts(week=1, day=1, display="month", month=1, year=2024)
        assert filters2.week == 1

        # Leap year February
        filters3 = GetPosts(
            week=9,
            day=29,
            display="day",
            month=2,
            year=2024,  # 2024 is a leap year
        )
        assert filters3.day == 29

    def test_content_length_scenarios(self):
        """Test different content length scenarios."""
        # Twitter-like short content
        short_content = PostContent(content="Just shipped v2.0! 🚀", id="1")
        assert len(short_content.content) < 280

        # Instagram long-form content
        long_content = PostContent(
            content="🌟 " + ("Amazing update! " * 50) + " Link in bio!", id="2"
        )
        assert len(long_content.content) > 1000

        # Reddit-style formatted content
        reddit_content = PostContent(
            content="""
# Major Update: Version 2.0

We're excited to announce the release of version 2.0! Here's what's new:

## Features
- **New Dashboard**: Completely redesigned
- **API v2**: Faster and more reliable
- **Dark Mode**: Finally here!

## Bug Fixes
- Fixed memory leak in data processor
- Resolved timezone issues
- Improved error messages

[Download Now](https://example.com/download)
            """.strip(),
            id="3",
        )
        assert "##" in reddit_content.content
        assert "[Download Now]" in reddit_content.content
