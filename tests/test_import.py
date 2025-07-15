"""Test Postiz Python SDK."""

import postiz


def test_import() -> None:
    """Test that the package can be imported."""
    assert isinstance(postiz.__name__, str)
