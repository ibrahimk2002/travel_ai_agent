from __future__ import annotations

import os
from typing import List

from pydantic import BaseModel
from dotenv import load_dotenv


class AppConfig(BaseModel):
    POST_CAP_PER_RUN: int = 200
    RUN_TIMES_LOCAL: str = "07:00,13:00,19:00"
    TIMEZONE: str = "America/Toronto"

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASS: str = ""
    EMAIL_FROM: str = ""
    EMAIL_TO: str = ""

    EMBEDDINGS_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    SUMMARIZER_MODEL: str = "sshleifer/distilbart-cnn-12-6"

    RAW_HTML_TTL_DAYS: int = 3
    INCLUDE_THRESHOLD: int = 75
    MAYBE_THRESHOLD: int = 60

    USER_DATA_DIR: str = ".playwright"
    DATABASE_URL: str = "sqlite+aiosqlite:///./feedsense.db"
    LOG_LEVEL: str = "INFO"

    @property
    def run_times(self) -> List[str]:
        return [t.strip() for t in self.RUN_TIMES_LOCAL.split(",") if t.strip()]


def load_config() -> AppConfig:
    load_dotenv()
    return AppConfig(**{k: v for k, v in os.environ.items() if k in AppConfig.model_fields})

