"""Application configuration loaded from environment variables."""

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Runtime settings for the Vihaan AI RAG backend."""

    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    admin_api_key: str = ""

    embedding_model: str = "all-MiniLM-L6-v2"
    chroma_persist_dir: str = str(BACKEND_DIR / "chroma_db")
    chroma_collection_name: str = "vihaan_portfolio"
    knowledge_base_path: str = str(BACKEND_DIR / "data" / "knowledge_base.json")
    resume_pdf_path: str = str(BACKEND_DIR.parent / "Resume.pdf")

    cors_origins: str = (
        "https://vihaanvarshney.com,https://www.vihaanvarshney.com,"
        "http://localhost:8000,http://127.0.0.1:8000,http://localhost:8080,http://127.0.0.1:8080,http://localhost:5500"
    )

    rate_limit_requests: int = 20
    rate_limit_window_seconds: int = 60

    chunk_size: int = 450
    chunk_overlap: int = 80
    top_k_results: int = 6

    def parsed_cors_origins(self) -> List[str]:
        """Return a clean list of allowed CORS origin strings."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
