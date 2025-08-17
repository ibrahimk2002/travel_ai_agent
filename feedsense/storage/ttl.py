from __future__ import annotations

from datetime import datetime, timedelta, timezone

from feedsense.storage.db import get_session
from feedsense.storage.models import Post


async def purge_raw_html_older_than(days: int) -> int:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    deleted = 0
    async for session in get_session():
        posts = (
            session.query(Post)
            .filter(Post.captured_at < cutoff)
            .filter(Post.raw_html.isnot(None))
            .all()
        )
        for p in posts:
            p.raw_html = None
            session.add(p)
            deleted += 1
        session.commit()
    return deleted

