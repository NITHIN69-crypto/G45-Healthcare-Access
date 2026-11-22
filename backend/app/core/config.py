"""Environment-backed application settings."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env", override=False)


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("G45_APP_NAME", "G45 Healthcare Access Research API")
    app_version: str = os.getenv("G45_APP_VERSION", "0.1.0")
    database_path: Path = Path(os.getenv("G45_DATABASE_PATH", str(PROJECT_ROOT / "data" / "g45_backend.sqlite3")))
    api_key: str = os.getenv("G45_API_KEY", "")
    cors_origins: tuple[str, ...] = tuple(
        value.strip() for value in os.getenv("G45_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if value.strip()
    )
    model_artifact: Path = Path(os.getenv("G45_MODEL_ARTIFACT", str(PROJECT_ROOT / "artifacts/phase4/reference_lca_k3.json")))
    report_root: Path = PROJECT_ROOT / "reports"
    log_level: str = os.getenv("G45_LOG_LEVEL", "INFO")


settings = Settings()
