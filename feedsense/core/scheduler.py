from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo

from apscheduler.schedulers.background import BackgroundScheduler

from feedsense.core.config import AppConfig
from feedsense.core.logging import get_logger


def maybe_start_scheduler(config: AppConfig, job=None) -> None:
    tz = ZoneInfo(config.TIMEZONE)
    scheduler = BackgroundScheduler(timezone=str(tz))
    for t in config.run_times:
        hour, minute = [int(x) for x in t.split(":")]
        if job is None:
            # Defer import to avoid cycle
            from feedsense.cli.main import run_all as _run_all
            scheduler.add_job(_run_all, "cron", hour=hour, minute=minute, args=[False])
        else:
            scheduler.add_job(job, "cron", hour=hour, minute=minute)
    scheduler.start()
    get_logger().info({"event": "scheduler_started", "times": config.run_times, "tz": config.TIMEZONE})
    try:
        import time as _time
        while True:
            _time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()

