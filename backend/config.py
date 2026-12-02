"""
config.py
---------
Centralized application configuration.

All environment-dependent values (API keys, model names, paths, RAG
hyperparameters) are loaded from the `.env` file here, so the rest of the
codebase never touches `os.environ` directly. This keeps configuration
in one auditable place and makes the system easy to explain during a viva.
"""

from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    # --- Gemini ---
    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.5-flash"

    # --- Embeddings ---
    embedding_model: str = "all-MiniLM-L6-v2"

    # --- RAG ---
    chunk_size: int = 800
    chunk_overlap: int = 120
    top_k_results: int = 4

    # --- Paths ---
    dataset_dir: str = "dataset"
    vectorstore_dir: str = "vectorstore"

    # --- Database ---
    database_url: str = ""

    # --- Server ---
    host: str = "127.0.0.1"
    port: int = 8000
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    @property
    def base_dir(self) -> Path:
        return Path(__file__).resolve().parent

    @property
    def dataset_path(self) -> Path:
        return self.base_dir / self.dataset_dir

    @property
    def vectorstore_path(self) -> Path:
        return self.base_dir / self.vectorstore_dir


# Singleton settings instance imported across the app.
settings = Settings()
