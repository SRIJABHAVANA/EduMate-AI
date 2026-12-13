from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "EduMate AI"
    environment: str = "development"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    secret_key: str = "local-development-only-change-this-secret"
    access_token_expire_minutes: int = 1440
    demo_login_enabled: bool = True
    database_url: str = "sqlite:///./edumate.db"
    storage_dir: Path = Path("./storage")
    max_upload_mb: int = 25
    ocr_enabled: bool = False
    chunk_size: int = 900
    chunk_overlap: int = 150
    retrieval_k: int = 5
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    openai_api_key: str | None = None
    google_api_key: str | None = None
    llm_base_url: str | None = None
    llm_api_key: str | None = None
    api_base_url: str = "http://localhost:8000"
    cors_origins: str = "http://localhost:8501"

    @field_validator("llm_provider")
    @classmethod
    def validate_llm_provider(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"openai", "gemini", "llama", "groq"}:
            raise ValueError("LLM_PROVIDER must be openai, gemini, llama, or groq")
        return normalized

    @field_validator("chunk_overlap")
    @classmethod
    def validate_chunk_overlap(cls, value: int, info) -> int:
        chunk_size = info.data.get("chunk_size", 900)
        if value < 0 or value >= chunk_size:
            raise ValueError("CHUNK_OVERLAP must be non-negative and smaller than CHUNK_SIZE")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    if settings.environment.lower() == "production":
        if (
            settings.secret_key == "local-development-only-change-this-secret"
            or len(settings.secret_key) < 32
        ):
            raise ValueError("Set a unique SECRET_KEY of at least 32 characters in production")
        if settings.database_url.startswith("sqlite"):
            raise ValueError("Configure DATABASE_URL with a persistent database in production")
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    return settings
