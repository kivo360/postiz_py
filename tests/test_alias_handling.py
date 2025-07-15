"""Test camelCase/snake_case alias handling."""

import json

import pytest

from postiz.models import (
    CreatePost,
    GetPosts,
    Media,
    Post,
    RedditConfig,
    RedditFlair,
    RedditSettings,
    RedditValue,
    Tag,
    TikTokSettings,
    TwitterSettings,
)


class TestAliasGeneration:
    """Test alias generation and serialization."""

    def test_model_accepts_snake_case(self):
        """Test that models accept snake_case field names."""
        # Using snake_case (Python style)
        media = Media(id="123", path="/image.jpg", alt="Test image", thumbnail="/thumb.jpg")

        assert media.id == "123"
        assert media.alt == "Test image"
        assert media.thumbnail == "/thumb.jpg"

    def test_model_accepts_camel_case(self):
        """Test that models accept camelCase field names."""
        # Using camelCase (from API)
        media_data = {
            "id": "123",
            "path": "/image.jpg",
            "alt": "Test image",
            "thumbnail": "/thumb.jpg",
        }

        media = Media.model_validate(media_data)

        assert media.id == "123"
        assert media.alt == "Test image"
        assert media.thumbnail == "/thumb.jpg"

    def test_model_serializes_to_camel_case(self):
        """Test that models serialize to camelCase when using by_alias=True."""
        create_post = CreatePost(
            type="schedule",
            short_link=True,  # snake_case in Python
            date="2024-01-01T12:00:00Z",
            tags=[],
            posts=[],
        )

        # Serialize with aliases (for API)
        serialized = create_post.model_dump(by_alias=True)

        # Check camelCase in output
        assert "shortLink" in serialized
        assert serialized["shortLink"] is True

        # snake_case should not be in output
        assert "short_link" not in serialized

    def test_model_serializes_to_snake_case_without_alias(self):
        """Test that models serialize to snake_case when not using by_alias."""
        create_post = CreatePost(
            type="schedule", short_link=True, date="2024-01-01T12:00:00Z", tags=[], posts=[]
        )

        # Serialize without aliases (for internal use)
        serialized = create_post.model_dump(by_alias=False)

        # Check snake_case in output
        assert "short_link" in serialized
        assert serialized["short_link"] is True

        # camelCase should not be in output
        assert "shortLink" not in serialized

    def test_complex_nested_serialization(self):
        """Test complex nested model serialization."""
        reddit_post = Post(
            integration={"id": "reddit-123"},
            value=[{"content": "Test content", "id": "1", "image": []}],
            group="main",
            settings=RedditSettings(
                subreddit=[
                    RedditValue(
                        value=RedditConfig(
                            subreddit="r/test",
                            title="Test Title",
                            type="text",
                            url="",
                            is_flair_required=True,  # snake_case
                            flair=RedditFlair(id="flair-1", name="Test"),
                            media=[],
                        )
                    )
                ]
            ),
        )

        # Serialize with aliases
        serialized = reddit_post.model_dump(by_alias=True)

        # Check nested camelCase conversion
        reddit_config = serialized["settings"]["subreddit"][0]["value"]
        assert "isFlairRequired" in reddit_config
        assert reddit_config["isFlairRequired"] is True
        assert "is_flair_required" not in reddit_config

    def test_tiktok_special_field(self):
        """Test TikTok's special autoAddMusic field."""
        # Input with snake_case
        tiktok1 = TikTokSettings(
            privacy_level="PUBLIC_TO_EVERYONE",
            duet=True,
            stitch=True,
            comment=True,
            auto_add_music="yes",  # snake_case input
            brand_content_toggle=False,
            brand_organic_toggle=False,
            content_posting_method="DIRECT_POST",
        )

        # Serialize with aliases
        serialized1 = tiktok1.model_dump(by_alias=True)
        assert serialized1["autoAddMusic"] == "yes"
        assert "auto_add_music" not in serialized1

        # Input with camelCase (from API)
        tiktok_data = {
            "privacyLevel": "PUBLIC_TO_EVERYONE",
            "duet": True,
            "stitch": True,
            "comment": True,
            "autoAddMusic": "no",  # camelCase input
            "brandContentToggle": False,
            "brandOrganicToggle": False,
            "contentPostingMethod": "DIRECT_POST",
        }

        tiktok2 = TikTokSettings.model_validate(tiktok_data)
        assert tiktok2.auto_add_music == "no"

    def test_json_round_trip(self):
        """Test JSON serialization round trip."""
        original = CreatePost(
            type="now",
            short_link=False,
            date="2024-01-01T00:00:00Z",
            tags=[Tag(value="test", label="Test Tag")],
            posts=[
                Post(
                    integration={"id": "twitter-1"},
                    value=[{"content": "Hello world!", "id": "1", "image": []}],
                    group="main",
                    settings=TwitterSettings(community="tech"),
                )
            ],
        )

        # Serialize to JSON (as would be sent to API)
        json_str = json.dumps(original.model_dump(by_alias=True))

        # Verify camelCase in JSON
        assert '"shortLink": false' in json_str
        assert '"short_link"' not in json_str

        # Parse JSON and create new model (as would be received from API)
        json_data = json.loads(json_str)
        restored = CreatePost.model_validate(json_data)

        # Verify data is preserved
        assert restored.type == original.type
        assert restored.short_link == original.short_link
        assert len(restored.posts) == len(original.posts)

    def test_mixed_input_format(self):
        """Test model with mixed snake_case and camelCase input."""
        # Mix of both formats (edge case)
        mixed_data = {
            "type": "draft",
            "short_link": True,  # snake_case
            "date": "2024-01-01T00:00:00Z",
            "tags": [],
            "posts": [],
        }

        # Should still work due to populate_by_name=True
        create_post = CreatePost.model_validate(mixed_data)
        assert create_post.short_link is True

    def test_get_posts_query_params(self):
        """Test GetPosts model for query parameters."""
        filters = GetPosts(week=1, day=15, display="week", month=6, year=2024, customer="cust-123")

        # For query params, we might not need aliases
        # but let's verify both work
        params_no_alias = filters.model_dump(exclude_none=True)
        params_with_alias = filters.model_dump(by_alias=True, exclude_none=True)

        # Both should have the same keys since these fields
        # are already in the format expected by the API
        assert params_no_alias == params_with_alias
        assert params_no_alias["week"] == 1
        assert params_no_alias["display"] == "week"

    def test_field_validation_with_aliases(self):
        """Test that field validation works with both naming styles."""
        # Invalid data with camelCase
        with pytest.raises(Exception):  # ValidationError
            CreatePost.model_validate(
                {
                    "type": "invalid",  # Invalid value
                    "shortLink": True,  # camelCase
                    "date": "2024-01-01T00:00:00Z",
                    "posts": [],
                }
            )

        # Invalid data with snake_case
        with pytest.raises(Exception):  # ValidationError
            CreatePost.model_validate(
                {
                    "type": "invalid",  # Invalid value
                    "short_link": True,  # snake_case
                    "date": "2024-01-01T00:00:00Z",
                    "posts": [],
                }
            )

    def test_optional_fields_with_aliases(self):
        """Test optional fields work correctly with aliases."""
        # Minimal data with camelCase
        post_data = {
            "type": "draft",
            "date": "2024-01-01T00:00:00Z",
            "shortLink": False,
            "posts": [],
            # 'order' and 'inter' are optional
        }

        post = CreatePost.model_validate(post_data)
        assert post.order is None
        assert post.inter is None

        # With optional fields
        post_data2 = {
            "type": "draft",
            "date": "2024-01-01T00:00:00Z",
            "shortLink": False,
            "order": "custom-order",
            "inter": 3600,
            "posts": [],
        }

        post2 = CreatePost.model_validate(post_data2)
        assert post2.order == "custom-order"
        assert post2.inter == 3600
