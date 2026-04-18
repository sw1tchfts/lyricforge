from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Settings:
    genius_access_token: str | None
    db_path: Path
    log_level: str

    @property
    def db_url(self) -> str:
        return f"sqlite:///{self.db_path}"


def load_settings() -> Settings:
    db_path_env = os.getenv("LYRICFORGE_DB_PATH")
    db_path = Path(db_path_env) if db_path_env else PROJECT_ROOT / "lyricforge.db"
    return Settings(
        genius_access_token=os.getenv("GENIUS_ACCESS_TOKEN") or None,
        db_path=db_path,
        log_level=os.getenv("LYRICFORGE_LOG_LEVEL", "info"),
    )


settings = load_settings()
