"""A simple server-enforced daily cap on AI requests (single process, in memory).

This protects free-tier quotas in a single-instance deployment. A multi-instance
deployment would need a shared store (for example the database or Redis).
"""

import threading
from datetime import UTC, date, datetime

from app.core.config import get_settings
from app.core.errors import AppError

_lock = threading.Lock()
_state: dict[str, object] = {"day": None, "count": 0}


def consume(units: int = 1) -> None:
    limit = get_settings().daily_ai_request_limit
    today: date = datetime.now(UTC).date()
    with _lock:
        if _state["day"] != today:
            _state["day"] = today
            _state["count"] = 0
        count = int(_state["count"])  # type: ignore[arg-type]
        if count + units > limit:
            raise AppError(
                429,
                "daily_limit_reached",
                "The daily AI request limit for this server has been reached. "
                "Please try again tomorrow or explore the sample demo.",
            )
        _state["count"] = count + units


def reset() -> None:
    with _lock:
        _state["day"] = None
        _state["count"] = 0
