"""RAG configuration via environment variables."""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from db.config import load_dotenv

LLMProvider = Literal["openai", "gemini"]

DEFAULT_OPENAI_LLM = "gpt-4o-mini"
DEFAULT_GEMINI_LLM = "gemini-1.5-flash"
DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"


class RagSettings(BaseSettings):
    """Settings for RAG embedding, retrieval, and generation."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    llm_provider: LLMProvider = Field(default="openai", alias="LLM_PROVIDER")
    openai_api_key: str | None = Field(default=None, alias="OPENAI_API_KEY")
    gemini_api_key: str | None = Field(default=None, alias="GEMINI_API_KEY")
    llm_model: str | None = Field(default=None, alias="LLM_MODEL")
    embedding_model: str = Field(default=DEFAULT_EMBEDDING_MODEL, alias="EMBEDDING_MODEL")
    rag_top_k: int = Field(default=5, alias="RAG_TOP_K", ge=1, le=50)
    rag_candidates: int = Field(default=20, alias="RAG_CANDIDATES", ge=1, le=100)
    rag_rrf_k: int = Field(default=60, alias="RAG_RRF_K", ge=1, le=200)
    rag_batch_size: int = Field(default=100, alias="RAG_BATCH_SIZE", ge=1, le=512)

    @field_validator("llm_provider", mode="before")
    @classmethod
    def normalize_provider(cls, value: object) -> str:
        """Normalize provider name from environment."""
        if value is None:
            return "openai"
        return str(value).strip().lower()

    @property
    def resolved_llm_model(self) -> str:
        """Return explicit LLM model or provider default."""
        if self.llm_model:
            return self.llm_model
        if self.llm_provider == "gemini":
            return DEFAULT_GEMINI_LLM
        return DEFAULT_OPENAI_LLM


@lru_cache(maxsize=1)
def get_rag_settings() -> RagSettings:
    """Load RAG settings once, honoring existing environment variables."""
    load_dotenv()
    return RagSettings()
