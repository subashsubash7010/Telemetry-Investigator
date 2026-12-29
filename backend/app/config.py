"""Application configuration. Values can be overridden with environment variables or a .env file."""
from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def _csv_list(value: str) -> list[str]:
    return [item.strip() for item in value.split(",") if item.strip()]


class Settings:
    """Plain settings container (read once at import time)."""

    APP_NAME: str = "Spacecraft Telemetry Anomaly Investigation API"
    APP_VERSION: str = "1.0.0"

    def __init__(self) -> None:
        self.DATA_DIR: Path = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data"))).resolve()
        default_db = f"sqlite:///{(self.DATA_DIR / 'telemetry.db').as_posix()}"
        self.DATABASE_URL: str = os.getenv("DATABASE_URL", default_db)
        self.CORS_ORIGINS: list[str] = _csv_list(
            os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173")
        )
        self.MAX_UPLOAD_MB: int = int(os.getenv("MAX_UPLOAD_MB", "20"))
        self.MIN_ROWS: int = int(os.getenv("MIN_ROWS", "50"))
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

    @property
    def datasets_dir(self) -> Path:
        return self.DATA_DIR / "datasets"

    @property
    def analyses_dir(self) -> Path:
        return self.DATA_DIR / "analyses"

    def ensure_dirs(self) -> None:
        for path in (self.DATA_DIR, self.datasets_dir, self.analyses_dir):
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()
