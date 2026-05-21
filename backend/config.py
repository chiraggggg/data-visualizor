"""
Centralized configuration using Pydantic Settings v2.
All values are loaded from environment variables / .env file.
"""

from functools import lru_cache
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── ChatLLM / RouteLLM ────────────────────────────────────────────────────
    chatllm_api_key: str = Field(..., description="ChatLLM API key")
    chatllm_base_url: str = Field(
        default="https://routellm.abacus.ai/v1",
        description="ChatLLM OpenAI-compatible base URL",
    )
    chatllm_llm_model: str = Field(default="route-llm")
    chatllm_embed_model: str = Field(default="text-embedding-3-small")
    chatllm_embed_dimension: int = Field(default=1536)
    embedding_provider: str = Field(
        default="chatllm",
        description="Embedding provider: chatllm or sentence_transformers",
    )
    sentence_transformers_model: str = Field(
        default="sentence-transformers/all-MiniLM-L6-v2",
        description="SentenceTransformers model name when using the sentence_transformers provider",
    )
    sentence_transformers_batch_size: int = Field(
        default=32,
        description="Batch size for sentence_transformers encoding",
    )

    # ── Pinecone ──────────────────────────────────────────────────────────────
    pinecone_api_key: str = Field(..., description="Pinecone API key")
    pinecone_index_name: str = Field(default="visual-intelligence")
    pinecone_cloud: str = Field(default="aws")
    pinecone_region: str = Field(default="us-east-1")

    # ── App ───────────────────────────────────────────────────────────────────
    app_env: str = Field(default="development")
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8000)
    log_level: str = Field(default="INFO")

    # ── SQLite ────────────────────────────────────────────────────────────────
    sqlite_db_path: Path = Field(default=Path("./data/memory.db"))

    # ── Web Research ──────────────────────────────────────────────────────────
    max_search_results: int = Field(default=10)
    max_crawl_pages: int = Field(default=5)
    crawl_timeout: int = Field(default=30)

    # ── Agent ─────────────────────────────────────────────────────────────────
    max_agent_iterations: int = Field(default=10)
    agent_timeout: int = Field(default=120)
    chunk_size: int = Field(default=512)
    chunk_overlap: int = Field(default=64)
    top_k_retrieval: int = Field(default=6)

    @field_validator("sqlite_db_path", mode="before")
    @classmethod
    def ensure_db_dir(cls, v: str | Path) -> Path:
        path = Path(v)
        path.parent.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_production(self) -> bool:
        return self.app_env.lower() == "production"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached singleton — import this everywhere."""
    return Settings()  # type: ignore[call-arg]