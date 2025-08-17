from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Optional

from playwright.async_api import async_playwright, BrowserContext


LINKEDIN_HOME = "https://www.linkedin.com/feed/"


async def ensure_persistent_browser(first_run: bool, user_data_dir: str) -> BrowserContext:
    """Create a persistent Playwright context. If first_run, show window and wait for manual login."""
    Path(user_data_dir).mkdir(parents=True, exist_ok=True)
    pw = await async_playwright().start()
    browser = await pw.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        headless=not first_run,
        args=["--disable-blink-features=AutomationControlled"],
    )
    page = await browser.new_page()
    await page.goto(LINKEDIN_HOME)
    if first_run:
        print("Please complete LinkedIn login in the opened browser, then press Enter here...")
        try:
            await asyncio.get_event_loop().run_in_executor(None, input)
        except KeyboardInterrupt:
            pass
    return browser

