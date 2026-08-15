"""Application configuration using pydantic-settings."""

from enum import Enum
from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Environment(str, Enum):
    DEVELOPMENT = "development"
    TEST = "test"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Environment
    environment: Environment = Environment.DEVELOPMENT

    # Database
    database_url: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/interview_agent"
    database_url_sync: str = "postgresql://postgres:postgres@localhost:5432/interview_agent"

    # AI Provider
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Voice Provider
    elevenlabs_api_key: str = ""
    elevenlabs_agent_id: str = ""

    # Observability
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "http://localhost:3001"

    # Vector Store
    chroma_url: str = "http://localhost:8100"

    # Backend
    backend_host: str = "0.0.0.0"
    backend_port: int = 8000
    backend_cors_origins: str = "http://localhost:3000"

    # File Upload
    max_upload_size_mb: int = 10
    allowed_file_types: str = "application/pdf"

    # Security
    secret_key: str = "change-me-in-production-use-a-random-string"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 480  # 8 hours

    # Deepgram
    deepgram_api_key: str = ""

    # Greenhouse
    greenhouse_base_url: str = "https://boards.greenhouse.io"

    # Voice orchestration
    stt_provider: str = "deepgram"  # deepgram | mock
    tts_provider: str = "elevenlabs"  # elevenlabs | mock
    voice_orchestration_mode: str = "direct"  # direct | flowise | n8n

    @property
    def is_development(self) -> bool:
        return self.environment == Environment.DEVELOPMENT

    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION

    @property
    def has_gemini(self) -> bool:
        return bool(self.gemini_api_key)

    @property
    def has_elevenlabs(self) -> bool:
        return bool(self.elevenlabs_api_key)

    @property
    def has_deepgram(self) -> bool:
        return bool(self.deepgram_api_key)

    @property
    def has_langfuse(self) -> bool:
        return bool(self.langfuse_public_key and self.langfuse_secret_key)

    @property
    def cors_origins(self) -> list[str]:
        return [origin.strip() for origin in self.backend_cors_origins.split(",")]

    @property
    def max_upload_size_bytes(self) -> int:
        return self.max_upload_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
