from __future__ import annotations

from contextlib import asynccontextmanager
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from feedsense.core.config import load_config
from feedsense.storage.models import Base, ensure_indexes


_engine = None
_Session = None


async def init_db() -> None:
    global _engine, _Session
    config = load_config()
    # Use synchronous SQLite for simplicity in this MVP
    url = config.DATABASE_URL.replace("+aiosqlite", "")
    _engine = create_engine(url, future=True)
    Base.metadata.create_all(_engine)
    ensure_indexes(_engine)
    _Session = sessionmaker(bind=_engine)


@asynccontextmanager
async def get_session():
    if _Session is None:
        await init_db()
    session = _Session()
    try:
        yield session
    finally:
        session.close()

