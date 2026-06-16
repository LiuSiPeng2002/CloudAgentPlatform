import pytest
from pydantic import ValidationError
from src.shared.config import Settings


class TestSettings:
    def test_default_values(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "test-key")
        settings = Settings()
        assert settings.deepseek_base_url == "https://api.deepseek.com"
        assert settings.deepseek_model == "deepseek-v4-pro"
        assert settings.minio_bucket == "agent-artifacts"
        assert settings.deepseek_api_key.get_secret_value() == "test-key"

    def test_custom_values(self, monkeypatch):
        monkeypatch.setenv("DEEPSEEK_API_KEY", "custom-key")
        monkeypatch.setenv("DEEPSEEK_MODEL", "deepseek-v4-flash")
        settings = Settings()
        assert settings.deepseek_model == "deepseek-v4-flash"

    def test_missing_api_key_raises(self, monkeypatch):
        monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
        with pytest.raises(ValidationError):
            Settings(_env_file=None)
