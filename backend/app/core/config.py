from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_env: str = "development"
    database_url: str
    cors_origins: list[str] = ["http://localhost:5173"]
    supabase_url: str | None = None
    supabase_service_role_key: str | None = None
    hf_api_token: str | None = None
    hf_codellama_model: str = "codellama/CodeLlama-13b-Instruct-hf"
    groq_api_key: str | None = None
    groq_model: str = "llama-3.3-70b-versatile"
    embedding_model: str = "microsoft/codebert-base"
    max_chunk_chars: int = 3200
    chunk_overlap_lines: int = 8

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()
