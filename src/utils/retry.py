"""Retry helpers (pattern from Backend_AI_V1)."""

import time
from collections.abc import Callable
from typing import TypeVar

from src.utils.logger import get_logger

T = TypeVar("T")
logger = get_logger("retry")


def retry_with_backoff(
    fn: Callable[[], T],
    *,
    max_attempts: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 30.0,
    exceptions: tuple[type[Exception], ...] = (Exception,),
    label: str = "operation",
) -> T:
    last_exc: Exception | None = None
    for attempt in range(max_attempts):
        try:
            return fn()
        except exceptions as e:
            last_exc = e
            if attempt >= max_attempts - 1:
                break
            delay = min(base_delay * (2**attempt), max_delay)
            logger.warning(
                "%s failed (attempt %s/%s): %s; retry in %.1fs",
                label,
                attempt + 1,
                max_attempts,
                e,
                delay,
            )
            time.sleep(delay)
    assert last_exc is not None
    raise last_exc
