from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    demo_mode: bool = False
    model_name: str = "claude-haiku-5-5"
    max_tokens: int = 16000
    max_retries: int = 2
    database_path: str = "data/app.db"
    knowledge_base_dir: str = "knowledge_base"
    pdf_font_dir: str = "/usr/share/fonts/truetype/dejavu"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:8080"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
