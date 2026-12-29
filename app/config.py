from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "RAG Chatbot for Business"
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    log_level: str = "INFO"
    cors_origins: str = "http://localhost:8000,http://127.0.0.1:8000"

    api_key: str = "change-me-to-a-long-random-secret"
    default_tenant_id: str = "demo"
    rate_limit_per_minute: int = 60

    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 1024
    llm_timeout_seconds: int = 60

    embedding_provider: str = "openai"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimensions: int = 1536

    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"

    azure_openai_api_key: str = ""
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_chat_deployment: str = ""
    azure_openai_embedding_deployment: str = ""

    groq_api_key: str = ""
    groq_base_url: str = "https://api.groq.com/openai/v1"

    ollama_base_url: str = "http://localhost:11434"

    vector_store: str = "chroma"
    chroma_persist_dir: str = "./data/chroma"
    retrieval_top_k: int = 6
    retrieval_score_threshold: float = 0.25
    retrieval_mmr: bool = True
    retrieval_fetch_k: int = 20
    chunk_size: int = 900
    chunk_overlap: int = 150

    upload_dir: str = "./data/uploads"
    sqlite_path: str = "./data/sqlite/rag.db"
    max_upload_mb: int = 25
    allowed_extensions: str = ".pdf,.md,.txt,.html,.htm,.docx,.csv"

    max_history_turns: int = 8
    enable_query_rewrite: bool = True
    enable_streaming: bool = True

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _strip_origins(cls, value: str) -> str:
        return value or ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def allowed_extension_set(self) -> set[str]:
        return {item.strip().lower() for item in self.allowed_extensions.split(",") if item.strip()}

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def sqlite_url(self) -> str:
        path = Path(self.sqlite_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        return f"sqlite+aiosqlite:///{path.as_posix()}"

    def ensure_directories(self) -> None:
        for directory in (
            self.chroma_persist_dir,
            self.upload_dir,
            str(Path(self.sqlite_path).parent),
            "./data/logs",
        ):
            Path(directory).mkdir(parents=True, exist_ok=True)


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.ensure_directories()
    return settings
