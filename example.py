"""Example usage of Postiz Python SDK."""

import os
from datetime import datetime, timedelta

from postiz import Postiz, PostizSettings
from postiz.models import (
    CreatePost,
    GetPosts,
    InstagramSettings,
    Integration,
    Media,
    Post,
    PostContent,
    RedditConfig,
    RedditFlair,
    RedditSettings,
    RedditValue,
    Tag,
    TwitterSettings,
)


def main():
    """Example usage of the Postiz Python SDK.

    Note on naming conventions:
    - In Python code, use snake_case for all field names (e.g., short_link, post_type)
    - The SDK automatically converts to camelCase when sending to the API
    - When receiving data from the API, the SDK accepts both camelCase and snake_case
    """
    # Method 1: Using environment variables
    # Set POSTIZ_API_KEY and optionally POSTIZ_BASE_URL in your environment
    settings = PostizSettings()
    client = Postiz(settings=settings)

    # Method 2: Direct initialization
    # client = Postiz(api_key="your-api-key", base_url="https://api.postiz.com")

    # Method 3: Using .env file
    # Create a .env file with POSTIZ_API_KEY=your-api-key
    # settings = PostizSettings()
    # client = Postiz(settings=settings)

    # Using context manager for automatic cleanup
    with Postiz(api_key=os.getenv("POSTIZ_API_KEY")) as postiz:
        # 1. Get connected integrations
        print("Getting integrations...")
        integrations = postiz.integrations()
        print(f"Found {len(integrations)} integrations")

        # 2. Upload an image
        print("\nUploading image...")
        # upload_result = postiz.upload("path/to/image.jpg")
        # Or with bytes:
        # upload_result = postiz.upload(b"image data", extension="jpg")

        # 3. Create a post
        print("\nCreating a post...")

        # Example: Post to X (Twitter)
        x_post = Post(
            integration=Integration(id="your-x-integration-id"),
            value=[
                PostContent(
                    content="Check out our new Python SDK! 🐍 #python #sdk",
                    id="content-1",
                    image=[],  # Add Media objects if you have uploaded images
                )
            ],
            group="main",
            settings=TwitterSettings(community=None),
        )

        # Example: Post to Reddit
        reddit_post = Post(
            integration=Integration(id="your-reddit-integration-id"),
            value=[
                PostContent(
                    content="Introducing our new Python SDK for social media automation!",
                    id="content-2",
                    image=[],
                )
            ],
            group="main",
            settings=RedditSettings(
                subreddit=[
                    RedditValue(
                        value=RedditConfig(
                            subreddit="r/programming",
                            title="New Python SDK for Social Media Automation",
                            type="text",
                            url="",
                            is_flair_required=False,
                            flair=RedditFlair(id="", name=""),
                            media=[],
                        )
                    )
                ]
            ),
        )

        # Example: Post to Instagram
        instagram_post = Post(
            integration=Integration(id="your-instagram-integration-id"),
            value=[
                PostContent(
                    content="Amazing new features! ✨\n\n#python #programming #automation",
                    id="content-3",
                    image=[
                        # Media(
                        #     id="uploaded-media-id",
                        #     path="path/to/image.jpg",
                        #     alt="Product screenshot"
                        # )
                    ],
                )
            ],
            group="main",
            settings=InstagramSettings(
                post_type="post",
                collaborators=[],
            ),
        )

        # Schedule the post for tomorrow at 2 PM
        tomorrow = datetime.now() + timedelta(days=1)
        tomorrow_2pm = tomorrow.replace(hour=14, minute=0, second=0, microsecond=0)

        create_post = CreatePost(
            type="schedule",  # "draft", "schedule", or "now"
            short_link=True,  # Note: We use snake_case in Python
            date=tomorrow_2pm.isoformat(),
            tags=[
                Tag(value="python", label="Python"),
                Tag(value="sdk", label="SDK"),
            ],
            posts=[x_post, reddit_post, instagram_post],
        )

        # When sending to API, the SDK automatically converts to camelCase
        # result = postiz.post(create_post)
        # print(f"Post created: {result}")

        # 4. Get posts list
        print("\nGetting posts list...")

        now = datetime.now()
        filters = GetPosts(
            week=now.isocalendar()[1],
            day=now.day,
            display="week",
            month=now.month,
            year=now.year,
            customer="",  # Add customer ID if needed
        )

        posts = postiz.post_list(filters)
        print(f"Found {len(posts)} posts")

        # 5. Delete a post
        # print("\nDeleting a post...")
        # response = postiz.delete_post("post-id-to-delete")
        # print(f"Delete response status: {response.status_code}")

    print("\nExample completed!")


if __name__ == "__main__":
    main()
