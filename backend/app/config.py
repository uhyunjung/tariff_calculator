import os
from pathlib import Path

from dotenv import load_dotenv
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# .env is always loaded from backend/ folder (no matter where uvicorn is run from)
_BACKEND_DIR = Path(__file__).resolve().parent.parent
_ENV_FILE = _BACKEND_DIR / ".env"
if _ENV_FILE.exists():
    load_dotenv(_ENV_FILE, override=True)


def _read_openai_key() -> str:
    return (os.getenv("OPENAI_API_KEY") or "").strip()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=_ENV_FILE if _ENV_FILE.exists() else None,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = ""
    openai_api_key: str = ""
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @field_validator("openai_api_key", mode="before")
    @classmethod
    def fill_openai_key(cls, v: str) -> str:
        if v and str(v).strip():
            return str(v).strip()
        return _read_openai_key()

    @property
    def cors_list(self) -> list[str]:
        origins = [x.strip() for x in self.cors_origins.split(",") if x.strip()]
        return origins if origins else ["http://localhost:3000", "http://127.0.0.1:3000"]
