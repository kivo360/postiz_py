"""Pydantic models for Postiz API."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Any, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

if TYPE_CHECKING:
    from typing import TypeAlias
else:
    from typing import Annotated

    from pydantic import Discriminator


def to_camel_alias(field_name: str) -> str:
    """Convert snake_case to camelCase, handling special cases."""
    # Special cases
    if field_name == "__type":
        return "__type"
    if field_name == "autoAddMusic":  # TikTok specific
        return "autoAddMusic"
    return to_camel(field_name)


# Base configuration for all models
base_config = ConfigDict(
    extra="forbid",
    alias_generator=to_camel_alias,
    populate_by_name=True,  # Accept both snake_case and camelCase during validation
    use_enum_values=True,
    validate_assignment=True,
    str_strip_whitespace=True,
)


class Media(BaseModel):
    """Media information for posts."""

    model_config = base_config

    id: str
    path: str
    alt: str | None = None
    thumbnail: str | None = None


class RedditFlair(BaseModel):
    """Reddit flair information."""

    model_config = base_config

    id: str
    name: str


class RedditConfig(BaseModel):
    """Reddit post configuration."""

    model_config = base_config

    subreddit: str
    title: str
    type: str
    url: str
    is_flair_required: bool
    flair: RedditFlair
    media: list[Media] = Field(default_factory=list)


class RedditValue(BaseModel):
    """Reddit settings value wrapper."""

    model_config = base_config

    value: RedditConfig


class RedditSettings(BaseModel):
    """Reddit provider settings."""

    model_config = base_config

    provider_type: Literal["reddit"] = Field(alias="__type", default="reddit")
    subreddit: list[RedditValue]


class PinterestSettings(BaseModel):
    """Pinterest provider settings."""

    model_config = base_config

    provider_type: Literal["pinterest"] = Field(alias="__type", default="pinterest")
    title: str
    link: str
    dominant_color: str
    board: str


class YoutubeTag(BaseModel):
    """YouTube tag with label."""

    model_config = base_config

    value: str
    label: str


class YoutubeSettings(BaseModel):
    """YouTube provider settings."""

    model_config = base_config

    provider_type: Literal["youtube"] = Field(alias="__type", default="youtube")
    title: str
    type: str
    thumbnail: Media | None = None
    tags: list[YoutubeTag] = Field(default_factory=list)


class TikTokSettings(BaseModel):
    """TikTok provider settings."""

    model_config = base_config

    provider_type: Literal["tiktok"] = Field(alias="__type", default="tiktok")
    privacy_level: Literal[
        "PUBLIC_TO_EVERYONE", "MUTUAL_FOLLOW_FRIENDS", "FOLLOWER_OF_CREATOR", "SELF_ONLY"
    ] = "PUBLIC_TO_EVERYONE"
    duet: bool = True
    stitch: bool = True
    comment: bool = True
    auto_add_music: Literal["yes", "no"] = Field(
        default="no", alias="autoAddMusic"
    )  # Keep TikTok's specific casing
    brand_content_toggle: bool = False
    brand_organic_toggle: bool = False
    content_posting_method: Literal["DIRECT_POST", "UPLOAD"] = "DIRECT_POST"


class TwitterSettings(BaseModel):
    """X (Twitter) provider settings."""

    model_config = base_config

    provider_type: Literal["x"] = Field(alias="__type", default="x")
    community: str | None = None


class LemmyConfig(BaseModel):
    """Lemmy post configuration."""

    model_config = base_config

    subreddit: str  # Lemmy uses same field name as Reddit
    id: str
    title: str
    url: str


class LemmyValue(BaseModel):
    """Lemmy settings value wrapper."""

    model_config = base_config

    value: LemmyConfig


class LemmySettings(BaseModel):
    """Lemmy provider settings."""

    model_config = base_config

    provider_type: Literal["lemmy"] = Field(alias="__type", default="lemmy")
    subreddit: list[LemmyValue]  # Lemmy uses same field name as Reddit


class DribbbleSettings(BaseModel):
    """Dribbble provider settings."""

    model_config = base_config

    provider_type: Literal["dribbble"] = Field(alias="__type", default="dribbble")
    title: str
    team: str


class DiscordSettings(BaseModel):
    """Discord provider settings."""

    model_config = base_config

    provider_type: Literal["discord"] = Field(alias="__type", default="discord")
    channel: str


class SlackSettings(BaseModel):
    """Slack provider settings."""

    model_config = base_config

    provider_type: Literal["slack"] = Field(alias="__type", default="slack")
    channel: str


class Collaborator(BaseModel):
    """Instagram collaborator."""

    model_config = base_config

    label: str


class InstagramSettings(BaseModel):
    """Instagram provider settings."""

    model_config = base_config

    provider_type: Literal["instagram", "instagram-standalone"] = Field(
        alias="__type", default="instagram"
    )
    post_type: Literal["post", "story"] = "post"  # Default to "post"
    collaborators: list[Collaborator] = Field(default_factory=list)


class LinkedInSettings(BaseModel):
    """LinkedIn provider settings."""

    model_config = base_config

    provider_type: Literal["linkedin", "linkedin-page"] = Field(alias="__type", default="linkedin")
    post_as_images_carousel: bool


class EmptySettings(BaseModel):
    """Empty settings for providers without specific configuration."""

    model_config = base_config

    provider_type: Literal[
        "facebook", "threads", "mastodon", "bluesky", "wrapcast", "telegram", "nostr", "vk"
    ] = Field(alias="__type")


# Type alias for all provider settings
if TYPE_CHECKING:
    ProviderSettings: TypeAlias = (
        RedditSettings
        | LemmySettings
        | YoutubeSettings
        | PinterestSettings
        | DribbbleSettings
        | TikTokSettings
        | DiscordSettings
        | SlackSettings
        | TwitterSettings
        | LinkedInSettings
        | InstagramSettings
        | EmptySettings
    )
else:
    ProviderSettings = Annotated[
        RedditSettings
        | LemmySettings
        | YoutubeSettings
        | PinterestSettings
        | DribbbleSettings
        | TikTokSettings
        | DiscordSettings
        | SlackSettings
        | TwitterSettings
        | LinkedInSettings
        | InstagramSettings
        | EmptySettings,
        Discriminator("provider_type"),
    ]


class Integration(BaseModel):
    """Integration/channel information."""

    model_config = base_config

    id: str


class PostContent(BaseModel):
    """Content for a single post."""

    model_config = base_config

    content: str
    id: str
    image: list[Media] = Field(default_factory=list)


class Post(BaseModel):
    """Individual post configuration."""

    model_config = base_config

    integration: Integration
    value: list[PostContent]
    group: str = "main"
    settings: ProviderSettings


class Tag(BaseModel):
    """Tag with value and label."""

    model_config = base_config

    value: str
    label: str


class CreatePost(BaseModel):
    """Request to create/schedule posts."""

    model_config = base_config

    type: Literal["draft", "schedule", "now"]
    order: str | None = None
    short_link: bool = False
    inter: int | None = None
    date: str  # ISO format datetime string
    tags: list[Tag] = Field(default_factory=list)
    posts: list[Post]

    @property
    def scheduled_datetime(self) -> datetime:
        """Parse date string to datetime object."""
        return datetime.fromisoformat(self.date)


class GetPosts(BaseModel):
    """Request filters for retrieving posts."""

    model_config = base_config

    week: int = Field(ge=1, le=53)
    day: int = Field(ge=1, le=31)
    display: Literal["day", "week", "month"]
    month: int = Field(ge=1, le=12)
    year: int = Field(ge=2020, le=2100)
    customer: str = ""


# Aliases for backward compatibility (if needed)
# These are just references to the new names
AllProvidersSettings = ProviderSettings
CreatePostDto = CreatePost
GetPostsDto = GetPosts
MediaDto = Media
Tags = Tag
