"""Application settings loaded strictly from environment variables."""

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR.parent / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    krishikavach_env: str = "development"
    production_strict_mode: bool = False
    krishikavach_db_path: str = str(BASE_DIR / "data" / "krishikavach.db")
    krishikavach_admin_token: str = "demo-admin-token"
    krishikavach_cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    krishikavach_rate_limit_per_min: int = 40
    krishikavach_max_upload_bytes: int = 5 * 1024 * 1024  # 5 MB
    krishikavach_max_db_age_days: int = 180

    # Configurable AI / OCR / Voice providers
    ai_provider: str = "mock"
    ai_base_url: str = "http://localhost:11434/v1"
    ai_api_key: str = ""
    ai_model: str = "qwen2.5:7b-instruct"

    ocr_provider: str = "mock"
    ocr_api_key: str = ""
    ocr_model: str = "gemini-2.5-flash"

    voice_provider: str = "mock"
    voice_api_key: str = ""
    voice_api_url: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.krishikavach_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
