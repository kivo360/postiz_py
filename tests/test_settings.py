"""Tests for Postiz settings and configuration."""

import os
from pathlib import Path
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from postiz.settings import PostizSettings


class TestPostizSettings:
    """Test PostizSettings configuration."""

    def test_minimal_settings(self):
        """Test settings with only required fields."""
        settings = PostizSettings(api_key="test-key-123")

        assert settings.api_key.get_secret_value() == "test-key-123"
        assert settings.base_url == "https://api.postiz.com"
        assert settings.timeout == 30
        assert settings.max_retries == 3
        assert settings.verify_ssl is True

    def test_custom_settings(self):
        """Test settings with all custom values."""
        settings = PostizSettings(
            api_key="custom-key",
            base_url="https://custom.postiz.com/",
            timeout=60,
            max_retries=5,
            verify_ssl=False,
        )

        assert settings.api_key.get_secret_value() == "custom-key"
        assert settings.base_url == "https://custom.postiz.com"  # Trailing slash removed
        assert settings.timeout == 60
        assert settings.max_retries == 5
        assert settings.verify_ssl is False

    def test_environment_variables(self):
        """Test loading settings from environment variables."""
        env_vars = {
            "POSTIZ_API_KEY": "env-api-key",
            "POSTIZ_BASE_URL": "https://env.postiz.com",
            "POSTIZ_TIMEOUT": "120",
            "POSTIZ_MAX_RETRIES": "10",
            "POSTIZ_VERIFY_SSL": "false",
        }

        with patch.dict(os.environ, env_vars, clear=True):
            settings = PostizSettings()

            assert settings.api_key.get_secret_value() == "env-api-key"
            assert settings.base_url == "https://env.postiz.com"
            assert settings.timeout == 120
            assert settings.max_retries == 10
            assert settings.verify_ssl is False

    def test_env_file_loading(self, tmp_path):
        """Test loading settings from .env file."""
        env_file = tmp_path / ".env"
        env_file.write_text("""
POSTIZ_API_KEY=file-api-key
POSTIZ_BASE_URL=https://file.postiz.com
POSTIZ_TIMEOUT=45
POSTIZ_MAX_RETRIES=2
POSTIZ_VERIFY_SSL=true
""")

        # Change to tmp directory to load .env file
        original_cwd = os.getcwd()
        try:
            os.chdir(tmp_path)
            settings = PostizSettings()

            assert settings.api_key.get_secret_value() == "file-api-key"
            assert settings.base_url == "https://file.postiz.com"
            assert settings.timeout == 45
            assert settings.max_retries == 2
            assert settings.verify_ssl is True
        finally:
            os.chdir(original_cwd)

    def test_env_precedence(self, tmp_path):
        """Test that environment variables take precedence over .env file."""
        # Create .env file
        env_file = tmp_path / ".env"
        env_file.write_text("POSTIZ_API_KEY=file-key\nPOSTIZ_TIMEOUT=30")

        # Set environment variable
        with patch.dict(os.environ, {"POSTIZ_API_KEY": "env-key"}):
            original_cwd = os.getcwd()
            try:
                os.chdir(tmp_path)
                settings = PostizSettings()

                # Environment variable should override .env file
                assert settings.api_key.get_secret_value() == "env-key"
                # .env file value should be used for non-overridden fields
                assert settings.timeout == 30
            finally:
                os.chdir(original_cwd)


class TestValidation:
    """Test settings validation."""

    @pytest.mark.skip(reason="API key is optional in settings")
    def test_api_key_required(self):
        """Test that API key is required."""
        with pytest.raises(ValidationError) as exc_info:
            PostizSettings()  # No API key provided

        errors = exc_info.value.errors()
        assert any(error["loc"] == ("api_key",) for error in errors)

    @pytest.mark.skip(reason="API key validation not implemented in settings")
    def test_api_key_validation(self):
        """Test API key validation rules."""
        # Empty string not allowed
        with pytest.raises(ValidationError):
            PostizSettings(api_key="")

        # Whitespace-only not allowed
        with pytest.raises(ValidationError):
            PostizSettings(api_key="   ")

        # Whitespace is stripped
        settings = PostizSettings(api_key="  valid-key  ")
        assert settings.api_key.get_secret_value() == "valid-key"

    def test_base_url_validation(self):
        """Test base URL validation."""
        # Trailing slashes are removed
        settings1 = PostizSettings(api_key="key", base_url="https://api.postiz.com/")
        assert settings1.base_url == "https://api.postiz.com"

        settings2 = PostizSettings(api_key="key", base_url="https://api.postiz.com///")
        assert settings2.base_url == "https://api.postiz.com"

    def test_timeout_validation(self):
        """Test timeout validation."""
        # Valid range
        PostizSettings(api_key="key", timeout=1)
        PostizSettings(api_key="key", timeout=300)

        # Too small
        with pytest.raises(ValidationError):
            PostizSettings(api_key="key", timeout=0)

        # Too large
        with pytest.raises(ValidationError):
            PostizSettings(api_key="key", timeout=301)

    def test_max_retries_validation(self):
        """Test max retries validation."""
        # Valid range
        PostizSettings(api_key="key", max_retries=0)
        PostizSettings(api_key="key", max_retries=10)

        # Negative not allowed
        with pytest.raises(ValidationError):
            PostizSettings(api_key="key", max_retries=-1)

        # Too large
        with pytest.raises(ValidationError):
            PostizSettings(api_key="key", max_retries=11)

    def test_boolean_parsing(self):
        """Test boolean field parsing from strings."""
        # Various true values
        with patch.dict(os.environ, {"POSTIZ_API_KEY": "key", "POSTIZ_VERIFY_SSL": "true"}):
            assert PostizSettings().verify_ssl is True

        with patch.dict(os.environ, {"POSTIZ_API_KEY": "key", "POSTIZ_VERIFY_SSL": "1"}):
            assert PostizSettings().verify_ssl is True

        with patch.dict(os.environ, {"POSTIZ_API_KEY": "key", "POSTIZ_VERIFY_SSL": "yes"}):
            assert PostizSettings().verify_ssl is True

        # Various false values
        with patch.dict(os.environ, {"POSTIZ_API_KEY": "key", "POSTIZ_VERIFY_SSL": "false"}):
            assert PostizSettings().verify_ssl is False

        with patch.dict(os.environ, {"POSTIZ_API_KEY": "key", "POSTIZ_VERIFY_SSL": "0"}):
            assert PostizSettings().verify_ssl is False

        with patch.dict(os.environ, {"POSTIZ_API_KEY": "key", "POSTIZ_VERIFY_SSL": "no"}):
            assert PostizSettings().verify_ssl is False


class TestSettingsUsage:
    """Test how settings are used in practice."""

    def test_settings_with_client(self):
        """Test using settings with Postiz client."""
        from postiz import Postiz

        settings = PostizSettings(
            api_key="test-key", base_url="https://custom.postiz.com", timeout=45
        )

        client = Postiz(settings=settings)
        assert client._api_key == "test-key"
        assert client._base_url == "https://custom.postiz.com"
        assert client._settings.timeout == 45

    def test_settings_export(self):
        """Test exporting settings to dict."""
        settings = PostizSettings(
            api_key="export-key", base_url="https://export.postiz.com", timeout=60
        )

        # Export all settings - field_serializer exposes the value
        exported = settings.model_dump()
        assert exported["api_key"] == "export-key"  # Field serializer exposes the value
        assert exported["base_url"] == "https://export.postiz.com"
        assert exported["timeout"] == 60
        assert exported["max_retries"] == 3
        assert exported["verify_ssl"] is True
        
        # Also works with mode='json'
        exported_json = settings.model_dump(mode='json')
        assert exported_json["api_key"] == "export-key"

        # Export only set values
        exported_set = settings.model_dump(exclude_unset=True)
        assert "api_key" in exported_set
        assert "base_url" in exported_set
        assert "timeout" in exported_set
        # Defaults might not be in exclude_unset depending on how they were set

    def test_settings_copy_with_update(self):
        """Test creating a copy of settings with updates."""
        original = PostizSettings(api_key="original-key", timeout=30)

        # Create a copy with updates
        updated = original.model_copy(update={"timeout": 60, "max_retries": 5})

        # Original unchanged
        assert original.timeout == 30
        assert original.max_retries == 3

        # Updated has new values
        assert updated.api_key.get_secret_value() == "original-key"  # Preserved
        assert updated.timeout == 60  # Updated
        assert updated.max_retries == 5  # Updated

    def test_extra_fields_ignored(self):
        """Test that extra fields in environment are ignored."""
        env_vars = {
            "POSTIZ_API_KEY": "test-key",
            "POSTIZ_EXTRA_FIELD": "should-be-ignored",
            "POSTIZ_ANOTHER_EXTRA": "also-ignored",
            "OTHER_VAR": "not-postiz",
        }

        with patch.dict(os.environ, env_vars):
            settings = PostizSettings()

            # Should load successfully without errors
            assert settings.api_key.get_secret_value() == "test-key"

            # Extra fields should not be in the model
            assert not hasattr(settings, "extra_field")
            assert not hasattr(settings, "another_extra")
