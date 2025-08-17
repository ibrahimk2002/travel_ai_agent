from __future__ import annotations

import asyncio
import random
import time
from datetime import datetime, timezone
from typing import Iterable, Tuple

from playwright.async_api import BrowserContext

from feedsense.core.constants import MAX_POSTS_PER_RUN
from feedsense.storage.db import get_session
from feedsense.storage.models import Post
from feedsense.ingestion.parser import parse_posts_from_html


async def _random_wait(wait_range: Tuple[float, float]) -> None:
    delay = random.uniform(*wait_range)
    await asyncio.sleep(delay)


async def scrape_home_feed(
    browser: BrowserContext,
    post_cap: int = MAX_POSTS_PER_RUN,
    random_wait_range: Tuple[float, float] = (1.5, 3.5),
) -> None:
    page = browser.pages[0] if browser.pages else await browser.new_page()
    await page.goto("https://www.linkedin.com/feed/")

    total_captured = 0
    seen_hashes: set[str] = set()

    async for session in get_session():
        while total_captured < post_cap:
            # Scroll and wait
            await page.evaluate("window.scrollBy(0, document.body.scrollHeight)")
            await _random_wait(random_wait_range)

            html = await page.content()
            posts = parse_posts_from_html(html)
            if not posts:
                break

            new_in_batch = 0
            for p in posts:
                if p.hash_norm in seen_hashes:
                    continue
                exists = (
                    session.query(Post)
                    .filter((Post.urn == p.urn) | (Post.hash_norm == p.hash_norm))
                    .first()
                )
                if exists:
                    continue
                session.add(p)
                session.commit()
                seen_hashes.add(p.hash_norm)
                new_in_batch += 1
                total_captured += 1
                if total_captured >= post_cap:
                    break
            if new_in_batch == 0:
                # likely reached already seen content
                break

