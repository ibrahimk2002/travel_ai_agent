from __future__ import annotations

import asyncio
import random
from typing import Optional

import typer
from rich import print
from rich.table import Table

from feedsense.core.config import AppConfig, load_config
from feedsense.core.logging import get_logger, with_run_id
from feedsense.core.scheduler import maybe_start_scheduler
from feedsense.ingestion.browser import ensure_persistent_browser
from feedsense.ingestion.scraper import scrape_home_feed
from feedsense.analysis.skills import build_resume_profile
from feedsense.analysis.embed import EmbeddingService
from feedsense.analysis.classify import classify_post
from feedsense.analysis.rank import score_post
from feedsense.analysis.summarize import summarizer
from feedsense.storage.db import init_db, get_session
from feedsense.storage.models import Post, Analysis, Summary
from feedsense.storage.ttl import purge_raw_html_older_than
from feedsense.digest.render_email import render_digest_html
from feedsense.digest.send_email import send_email

# Optional: simple orchestration using LangChain runnables
from langchain_core.runnables import RunnableLambda, RunnableSequence


app = typer.Typer(add_completion=False, help="FeedSense AI CLI")


@app.command()
def harvest(first_run: bool = typer.Option(False, help="Open visible browser and pause for manual login")) -> None:
    """Harvest LinkedIn home feed (read-only)."""
    config = load_config()
    logger = get_logger()
    run = with_run_id()
    logger.info({"event": "harvest_start", "run": run})

    async def _run() -> None:
        await init_db()
        browser = await ensure_persistent_browser(first_run=first_run, user_data_dir=config.USER_DATA_DIR)
        async with browser:
            await scrape_home_feed(browser, post_cap=config.POST_CAP_PER_RUN, random_wait_range=(1.5, 3.5))

    asyncio.run(_run())
    logger.info({"event": "harvest_end", "run": run})


@app.command()
def analyze() -> None:
    """Analyze harvested posts: classify, embed, rank, and summarize."""
    config = load_config()
    logger = get_logger()
    run = with_run_id()

    async def _run() -> None:
        await init_db()
        resume_profile = await build_resume_profile()
        embedder = await EmbeddingService.create(config.EMBEDDINGS_MODEL)

        # LangChain runnable pipeline for a single post
        classify_r = RunnableLambda(classify_post)
        score_r = RunnableLambda(lambda x: score_post(x, resume_profile, embedder))
        summarize_r = RunnableLambda(lambda x: summarizer(x))
        pipeline = RunnableSequence(classify_r, score_r, summarize_r)

        async for session in get_session():
            posts = session.query(Post).all()
            for post in posts:
                existing = session.query(Analysis).filter(Analysis.post_id == post.id).first()
                if existing:
                    continue
                result = pipeline.invoke({"post": post})
                a = result["analysis"]
                s = result["summary"]
                analysis = Analysis(
                    post_id=post.id,
                    category=a.get("category"),
                    confidence=int((a.get("confidence") or 0) * 100),
                    score=int(a.get("score") or 0),
                    features_json=str(a.get("features")),
                    evidence=s.get("evidence"),
                )
                summary = Summary(
                    post_id=post.id,
                    title=s.get("title"),
                    bullets_json=str(s.get("bullets")),
                    action_json=str(s.get("action")),
                    link=s.get("link"),
                )
                session.add(analysis)
                session.add(summary)
                session.commit()

        # Persist FAISS index
        await embedder.persist()

    asyncio.run(_run())
    logger.info({"event": "analyze_done", "run": run})


@app.command()
def digest(
    maybe: bool = typer.Option(False, "--maybe/--no-maybe", help="Include Maybe bucket"),
    mock: bool = typer.Option(False, help="Use mocked fixtures to render a sample digest"),
) -> None:
    """Render and email digest from latest analyses."""
    config = load_config()
    logger = get_logger()
    run = with_run_id()

    async def _run() -> None:
        await init_db()
        if mock:
            html = render_digest_html(None, mocked=True, include_maybe=maybe)
        else:
            async for session in get_session():
                # Build join-like payloads with latest summaries per post
                analyses = session.query(Analysis).order_by(Analysis.score.desc()).limit(50).all()
                items = []
                for a in analyses:
                    s = session.query(Summary).filter(Summary.post_id == a.post_id).order_by(Summary.id.desc()).first()
                    if not s:
                        continue
                    items.append({
                        "analysis": {"category": a.category, "score": a.score},
                        "summary": {
                            "title": s.title,
                            "bullets": eval(s.bullets_json) if s.bullets_json else [],
                            "action": eval(s.action_json) if s.action_json else {},
                            "evidence": a.evidence,
                            "link": s.link,
                        }
                    })
                items = items[:15]
                html = render_digest_html(items, mocked=False, include_maybe=maybe)
                break
        send_email(
            host=config.SMTP_HOST,
            port=config.SMTP_PORT,
            username=config.SMTP_USER,
            password=config.SMTP_PASS,
            email_from=config.EMAIL_FROM,
            email_to=config.EMAIL_TO,
            subject="FeedSense Daily Digest",
            html=html,
        )

    asyncio.run(_run())
    logger.info({"event": "digest_sent", "run": run})


@app.command()
def run_all(first_run: bool = typer.Option(False, help="Open visible browser and pause for manual login")) -> None:
    """Run harvest → analyze → digest."""
    harvest(first_run=first_run)
    analyze()
    digest(maybe=True, mock=False)


@app.command()
def purge_raw() -> None:
    """Purge raw HTML older than TTL days."""
    config = load_config()
    asyncio.run(purge_raw_html_older_than(config.RAW_HTML_TTL_DAYS))


@app.command()
def schedule() -> None:
    """Start optional scheduler that triggers run-all at configured local times."""
    config = load_config()
    maybe_start_scheduler(config)


if __name__ == "__main__":
    app()

