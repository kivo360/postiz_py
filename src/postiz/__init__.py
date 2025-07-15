"""Postiz Python SDK - Schedule and manage social media posts."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .client import Postiz, PostizAPIError, PostizError
    from .models import (
        Collaborator,
        CreatePost,
        DiscordSettings,
        DribbbleSettings,
        EmptySettings,
        GetPosts,
        InstagramSettings,
        Integration,
        LemmyConfig,
        LemmySettings,
        LemmyValue,
        LinkedInSettings,
        Media,
        PinterestSettings,
        Post,
        PostContent,
        ProviderSettings,
        RedditConfig,
        RedditFlair,
        RedditSettings,
        RedditValue,
        SlackSettings,
        Tag,
        TikTokSettings,
        TwitterSettings,
        YoutubeSettings,
        YoutubeTag,
    )
    from .settings import PostizSettings

__all__ = [
    "Collaborator",
    "CreatePost",
    "DiscordSettings",
    "DribbbleSettings",
    "EmptySettings",
    "GetPosts",
    "InstagramSettings",
    "Integration",
    "LemmyConfig",
    "LemmySettings",
    "LemmyValue",
    "LinkedInSettings",
    "Media",
    "PinterestSettings",
    "Post",
    "PostContent",
    "Postiz",
    "PostizAPIError",
    "PostizError",
    "PostizSettings",
    "ProviderSettings",
    "RedditConfig",
    "RedditFlair",
    "RedditSettings",
    "RedditValue",
    "SlackSettings",
    "Tag",
    "TikTokSettings",
    "TwitterSettings",
    "YoutubeSettings",
    "YoutubeTag",
]


def __getattr__(name: str):
    """Lazy load modules and classes."""
    if name == "Postiz":
        from .client import Postiz  # noqa: PLC0415

        return Postiz
    if name in ["PostizAPIError", "PostizError"]:
        from .client import PostizAPIError, PostizError  # noqa: PLC0415

        return PostizAPIError if name == "PostizAPIError" else PostizError
    if name == "PostizSettings":
        from .settings import PostizSettings  # noqa: PLC0415

        return PostizSettings
    if name in __all__:
        # Lazy load models
        from . import models

        return getattr(models, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
