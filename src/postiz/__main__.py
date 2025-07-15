"""Entry point for running postiz as a module."""

import sys
from typing import Optional

from .client import Postiz
from .settings import settings


def main(args: list[str] | None = None) -> int:
    """Main entry point for the Postiz CLI.

    Currently just prints basic info. Could be expanded to a full CLI.
    """
    if args is None:
        args = sys.argv[1:]

    print("Postiz Python SDK")
    print("=================")
    print()

    try:
        # settings = PostizSettings()
        print("✓ Loaded settings from environment")
        api_key_str = settings.api_key.get_secret_value() if settings.api_key else ""
        print(
            f"  API Key: {'*' * 10}{api_key_str[-4:] if len(api_key_str) > 4 else '****'}"
        )
        print(f"  Base URL: {settings.base_url}")
        print()

        if "--test" in args or "-t" in args:
            print("Testing connection...")
            with Postiz(settings=settings) as client:
                integrations = client.integrations()
                print("✓ Successfully connected!")
                print(f"  Found {len(integrations)} integration(s)")
                for i, integration in enumerate(integrations, 1):
                    print(
                        f"  {i}. {integration.get('platform', 'Unknown')} - {integration.get('id', 'N/A')}"
                    )
        else:
            print("Usage:")
            print("  python -m postiz --test    # Test connection")
            print()
            print("For SDK usage, see: https://github.com/yourusername/postiz-python")

    except Exception as e:
        print(f"✗ Error: {e}")
        print()
        print("Make sure to set POSTIZ_API_KEY environment variable")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
