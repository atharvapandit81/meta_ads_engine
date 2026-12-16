"""Resilient Gemini API call helper with automatic retry on transient 503/429 spikes."""

import time
from typing import Callable, TypeVar

T = TypeVar("T")


def call_with_retry(fn: Callable[[], T], max_attempts: int = 3, base_delay_s: float = 1.5) -> T:
    """Retry transient Gemini 503 UNAVAILABLE / 429 RESOURCE_EXHAUSTED errors with backoff."""
    last_exc: Exception | None = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_exc = exc
            msg = str(exc).upper()
            is_transient = "503" in msg or "UNAVAILABLE" in msg or "429" in msg or "RESOURCE_EXHAUSTED" in msg
            if not is_transient or attempt == max_attempts:
                raise
            time.sleep(base_delay_s * attempt)
    assert last_exc is not None
    raise last_exc
