from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # LLM — DeepSeek
    deepseek_api_key: SecretStr
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-v4-pro"

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/cloud_agent"

    # Redis
    redis_url: str = "redis://localhost:6379/0"

    # Docker (remote daemon on VM)
    docker_host: str = "unix:///var/run/docker.sock"

    # MinIO
    minio_endpoint: str = "localhost:9000"
    minio_access_key: SecretStr = SecretStr("minioadmin")
    minio_secret_key: SecretStr = SecretStr("minioadmin")
    minio_bucket: str = "agent-artifacts"
    minio_secure: bool = False


settings = Settings()
