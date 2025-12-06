"""Application settings loaded from environment variables (see .env.example)."""

from enum import StrEnum
from functools import lru_cache
from pathlib import Path
from typing import Annotated

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[2]
REPO_DIR = BACKEND_DIR.parent


class AppMode(StrEnum):
    DEMO = "demo"  # bundled sample only, precomputed answers, no AI calls
    LIVE = "live"  # real ingestion + Gemini
    LOCAL = "local"  # real ingestion + Ollama


class ProviderName(StrEnum):
    GEMINI = "gemini"
    OLLAMA = "ollama"
    MOCK = "mock"  # deterministic offline provider for tests and development


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_DIR / ".env", BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_mode: AppMode = AppMode.DEMO
    # Optional override. When empty, the provider follows the mode
    # (live -> gemini, local -> ollama). Demo mode never calls a provider.
    ai_provider: ProviderName | None = None

    database_url: str = f"sqlite:///{(BACKEND_DIR / 'data' / 'documind.db').as_posix()}"
    storage_dir: Path = BACKEND_DIR / "data" / "uploads"
    samples_dir: Path = REPO_DIR / "samples"

    gemini_api_key: str = ""
    ollama_base_url: str = "http://localhost:11434"

    llm_model: str = ""
    embedding_model: str = ""
    embedding_dimensions: int = 768

    max_upload_mb: int = 20
    max_document_pages: int = 100
    rag_top_k: int = Field(default=6, ge=1, le=20)
    chunk_size_tokens: int = 600
    chunk_overlap_tokens: int = 100
    ai_timeout_seconds: float = 60.0
    daily_ai_request_limit: int = 300

    # NoDecode: accept a plain comma-separated value instead of JSON.
    cors_origins: Annotated[list[str], NoDecode] = ["http://localhost:3000"]

    @field_validator("ai_provider", mode="before")
    @classmethod
    def _empty_provider(cls, value: object) -> object:
        return None if value in ("", None) else value

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _split_origins(cls, value: object) -> object:
        if isinstance(value, str) and not value.startswith("["):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def provider(self) -> ProviderName | None:
        if self.app_mode is AppMode.DEMO:
            return None
        if self.ai_provider is not None:
            return self.ai_provider
        return ProviderName.GEMINI if self.app_mode is AppMode.LIVE else ProviderName.OLLAMA

    @property
    def resolved_llm_model(self) -> str:
        if self.llm_model:
            return self.llm_model
        return (
            {
                ProviderName.GEMINI: "gemini-3.5-flash-lite",
                ProviderName.OLLAMA: "llama3.2:3b",
                ProviderName.MOCK: "mock-llm",
            }.get(self.provider, "none")
            if self.provider
            else "none"
        )

    @property
    def resolved_embedding_model(self) -> str:
        if self.embedding_model:
            return self.embedding_model
        return (
            {
                ProviderName.GEMINI: "gemini-embedding-001",
                ProviderName.OLLAMA: "nomic-embed-text",
                ProviderName.MOCK: "mock-embedding",
            }.get(self.provider, "none")
            if self.provider
            else "none"
        )

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    return Settings()
