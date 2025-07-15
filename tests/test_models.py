"""Tests for Postiz models."""

from datetime import datetime
from typing import Any, Dict

import pytest
from pydantic import ValidationError

from postiz.models import (
    Media,
    RedditFlair,
    RedditConfig,
    RedditValue,
    RedditSettings,
    PinterestSettings,
    YoutubeTag,
    YoutubeSettings,
    TikTokSettings,
    TwitterSettings,
    LemmyConfig,
    LemmyValue,
    LemmySettings,
    DribbbleSettings,
    DiscordSettings,
    SlackSettings,
    Collaborator,
    InstagramSettings,
    LinkedInSettings,
    EmptySettings,
    Integration,
    PostContent,
    Post,
    Tag,
    CreatePost,
    GetPosts,
)


class TestMediaModel:
    """Test Media model functionality."""

    def test_media_creation_full(self):
        """Test media creation with all fields."""
        media = Media(
            id="media123",
            path="/path/to/image.jpg",
            alt="Test image",
            thumbnail="/path/to/thumb.jpg"
        )
        
        assert media.id == "media123"
        assert media.path == "/path/to/image.jpg"
        assert media.alt == "Test image"
        assert media.thumbnail == "/path/to/thumb.jpg"

    def test_media_creation_minimal(self):
        """Test media creation with only required fields."""
        media = Media(id="media456", path="/path/to/file.png")
        
        assert media.id == "media456"
        assert media.path == "/path/to/file.png"
        assert media.alt is None
        assert media.thumbnail is None


class TestRedditModels:
    """Test Reddit-related models."""

    def test_reddit_flair(self):
        """Test RedditFlair creation."""
        flair = RedditFlair(id="flair123", name="Discussion")
        assert flair.id == "flair123"
        assert flair.name == "Discussion"

    def test_reddit_config(self):
        """Test RedditConfig creation."""
        flair = RedditFlair(id="f1", name="News")
        media = Media(id="m1", path="/image.jpg")
        
        config = RedditConfig(
            subreddit="python",
            title="Test Post",
            type="link",
            url="https://example.com",
            is_flair_required=True,
            flair=flair,
            media=[media]
        )
        
        assert config.subreddit == "python"
        assert config.title == "Test Post"
        assert config.is_flair_required is True
        assert config.flair.name == "News"
        assert len(config.media) == 1

    def test_reddit_settings_discriminator(self):
        """Test Reddit settings with discriminator."""
        config = RedditConfig(
            subreddit="test",
            title="Test",
            type="text",
            url="https://example.com",
            is_flair_required=False,
            flair=RedditFlair(id="f1", name="Test"),
            media=[]
        )
        
        value = RedditValue(value=config)
        settings = RedditSettings(subreddit=[value])
        
        assert settings.provider_type == "reddit"
        assert len(settings.subreddit) == 1
        
        # Test serialization includes __type
        data = settings.model_dump(by_alias=True)
        assert data["__type"] == "reddit"


class TestYouTubeModels:
    """Test YouTube-related models."""

    def test_youtube_tag(self):
        """Test YouTubeTag creation."""
        tag = YoutubeTag(value="python", label="Python Programming")
        assert tag.value == "python"
        assert tag.label == "Python Programming"

    def test_youtube_settings(self):
        """Test YouTube settings."""
        thumbnail = Media(id="thumb1", path="/thumbnail.jpg")
        tags = [
            YoutubeTag(value="coding", label="Coding"),
            YoutubeTag(value="tutorial", label="Tutorial")
        ]
        
        settings = YoutubeSettings(
            title="Python Tutorial",
            type="video",
            thumbnail=thumbnail,
            tags=tags
        )
        
        assert settings.title == "Python Tutorial"
        assert settings.thumbnail.id == "thumb1"
        assert len(settings.tags) == 2
        assert settings.provider_type == "youtube"


class TestTikTokSettings:
    """Test TikTok settings model."""

    def test_tiktok_settings_full(self):
        """Test TikTok settings with all fields."""
        settings = TikTokSettings(
            privacy_level="MUTUAL_FOLLOW_FRIENDS",
            duet=False,
            stitch=True,
            comment=True,
            auto_add_music="yes",
            brand_content_toggle=False,
            brand_organic_toggle=True,
            content_posting_method="UPLOAD"
        )
        
        assert settings.privacy_level == "MUTUAL_FOLLOW_FRIENDS"
        assert settings.duet is False
        assert settings.auto_add_music == "yes"
        assert settings.provider_type == "tiktok"

    def test_tiktok_privacy_validation(self):
        """Test TikTok privacy level validation."""
        # Valid privacy levels
        for level in ["PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "FOLLOWER_OF_CREATOR", "SELF_ONLY"]:
            settings = TikTokSettings(privacy_level=level)
            assert settings.privacy_level == level

    def test_tiktok_invalid_values(self):
        """Test TikTok validation with invalid values."""
        with pytest.raises(ValidationError):
            TikTokSettings(privacy_level="INVALID_PRIVACY")
        
        with pytest.raises(ValidationError):
            TikTokSettings(auto_add_music="maybe")  # Only 'yes' or 'no'


class TestInstagramModels:
    """Test Instagram-related models."""

    def test_collaborator(self):
        """Test Collaborator creation."""
        collab = Collaborator(label="@friend1")
        assert collab.label == "@friend1"

    def test_instagram_settings(self):
        """Test Instagram settings."""
        collaborators = [
            Collaborator(label="@user1"),
            Collaborator(label="@user2")
        ]
        
        settings = InstagramSettings(
            post_type="story",
            collaborators=collaborators
        )
        
        assert settings.post_type == "story"
        assert len(settings.collaborators) == 2
        assert settings.provider_type == "instagram"

    def test_instagram_post_type_validation(self):
        """Test Instagram post type validation."""
        with pytest.raises(ValidationError):
            InstagramSettings(post_type="reel")  # Only 'post' or 'story'


class TestProviderSettingsDiscriminator:
    """Test provider settings discriminated union."""

    def test_all_provider_types(self):
        """Test that all provider types have correct discriminator."""
        providers_and_settings = [
            ("reddit", RedditSettings(subreddit=[])),
            ("pinterest", PinterestSettings(title="Test", link="", dominant_color="", board="")),
            ("youtube", YoutubeSettings(title="Test", type="video", tags=[])),
            ("tiktok", TikTokSettings()),
            ("x", TwitterSettings()),
            ("lemmy", LemmySettings(subreddit=[])),
            ("dribbble", DribbbleSettings(title="Test", team="")),
            ("discord", DiscordSettings(channel="#general")),
            ("slack", SlackSettings(channel="#general")),
            ("instagram", InstagramSettings()),
            ("linkedin", LinkedInSettings(post_as_images_carousel=False)),
            ("facebook", EmptySettings(provider_type="facebook")),
            ("threads", EmptySettings(provider_type="threads")),
            ("mastodon", EmptySettings(provider_type="mastodon")),
            ("bluesky", EmptySettings(provider_type="bluesky")),
        ]
        
        for expected_type, settings in providers_and_settings:
            assert settings.provider_type == expected_type
            data = settings.model_dump(by_alias=True)
            assert data["__type"] == expected_type


class TestPostModels:
    """Test post-related models."""

    def test_integration(self):
        """Test Integration model."""
        integration = Integration(id="int123")
        assert integration.id == "int123"

    def test_post_content(self):
        """Test PostContent model."""
        media = [Media(id="m1", path="/img1.jpg"), Media(id="m2", path="/img2.jpg")]
        content = PostContent(
            content="Check out these images!",
            id="content123",
            image=media
        )
        
        assert content.content == "Check out these images!"
        assert content.id == "content123"
        assert len(content.image) == 2

    def test_post_with_settings(self):
        """Test Post model with provider settings."""
        integration = Integration(id="int456")
        content = PostContent(content="Test post", id="c1", image=[])
        settings = TwitterSettings(community="python")
        
        post = Post(
            integration=integration,
            value=[content],
            group="group1",
            settings=settings
        )
        
        assert post.integration.id == "int456"
        assert len(post.value) == 1
        assert post.group == "group1"
        assert isinstance(post.settings, TwitterSettings)

    def test_tag(self):
        """Test Tag model."""
        tag = Tag(value="important", label="Important Posts")
        assert tag.value == "important"
        assert tag.label == "Important Posts"

    def test_create_post(self):
        """Test CreatePost model."""
        tags = [Tag(value="news", label="News")]
        post = Post(
            integration=Integration(id="int1"),
            value=[PostContent(content="News update", id="c1", image=[])],
            group="news",
            settings=TwitterSettings()
        )
        
        create_post = CreatePost(
            type="schedule",
            order="123",
            short_link=True,
            inter=60,
            date="2024-01-15T10:00:00Z",
            tags=tags,
            posts=[post]
        )
        
        assert create_post.type == "schedule"
        assert create_post.short_link is True
        assert len(create_post.posts) == 1

    def test_create_post_type_validation(self):
        """Test CreatePost type validation."""
        with pytest.raises(ValidationError):
            CreatePost(
                type="later",  # Invalid - only 'draft', 'schedule', 'now'
                date="2024-01-15",
                tags=[],
                posts=[]
            )


class TestGetPostsModel:
    """Test GetPosts query model."""

    def test_get_posts(self):
        """Test GetPosts model."""
        filters = GetPosts(
            week=3,
            day=15,
            display="month",
            month=1,
            year=2024,
            customer="cust123"
        )
        
        assert filters.week == 3
        assert filters.display == "month"
        assert filters.year == 2024

    def test_get_posts_display_validation(self):
        """Test GetPosts display validation."""
        with pytest.raises(ValidationError):
            GetPosts(
                week=1,
                day=1,
                display="year",  # Invalid - only 'day', 'week', 'month'
                month=1,
                year=2024,
                customer="cust123"
            )


class TestSerializationCompatibility:
    """Test that models serialize correctly for API compatibility."""

    def test_snake_to_camel_case_serialization(self):
        """Test that snake_case fields serialize to camelCase."""
        settings = TikTokSettings(
            privacy_level="PUBLIC_TO_EVERYONE",
            auto_add_music="yes",
            brand_content_toggle=True,
            content_posting_method="DIRECT_POST"
        )
        
        data = settings.model_dump(by_alias=True)
        
        # Check camelCase conversion
        assert "privacyLevel" in data
        assert "autoAddMusic" in data
        assert "brandContentToggle" in data
        assert "contentPostingMethod" in data
        
        # Check values
        assert data["privacyLevel"] == "PUBLIC_TO_EVERYONE"
        assert data["autoAddMusic"] == "yes"

    def test_nested_serialization(self):
        """Test nested model serialization."""
        flair = RedditFlair(id="f1", name="AMA")
        config = RedditConfig(
            subreddit="IAmA",
            title="I am a Python developer, AMA!",
            type="text",
            url="",
            is_flair_required=True,
            flair=flair,
            media=[]
        )
        value = RedditValue(value=config)
        settings = RedditSettings(subreddit=[value])
        
        data = settings.model_dump(by_alias=True)
        
        # Check structure matches TypeScript
        assert data["__type"] == "reddit"
        assert "subreddit" in data
        assert len(data["subreddit"]) == 1
        assert "value" in data["subreddit"][0]
        assert data["subreddit"][0]["value"]["isFlairRequired"] is True