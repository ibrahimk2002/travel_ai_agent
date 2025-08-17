from __future__ import annotations

import json
import logging
import time
import uuid
from typing import Any, Dict


_logger: logging.Logger | None = None


def get_logger() -> logging.Logger:
    global _logger
    if _logger is None:
        _logger = logging.getLogger("feedsense")
        _logger.setLevel(logging.INFO)
        handler = logging.StreamHandler()
        formatter = logging.Formatter("%(message)s")
        handler.setFormatter(formatter)
        _logger.addHandler(handler)
        _logger.propagate = False
    return _logger


def with_run_id() -> str:
    run_id = uuid.uuid4().hex[:8]
    return run_id


def log_struct(event: str, **kwargs: Any) -> None:
    payload: Dict[str, Any] = {"ts": time.time(), "event": event, **kwargs}
    get_logger().info(json.dumps(payload))

