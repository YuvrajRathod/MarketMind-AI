import logging
import random
import time

from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from functools import wraps
from threading import Lock

import httpx


logger = logging.getLogger(__name__)

RETRYABLE_STATUS_CODES = {
    408, 429, 500, 502, 503, 504
}

MAX_RETRY_DELAY = 30


class RateLimiter:

    def __init__(self, min_interval: float):

        self.min_interval = min_interval
        self.next_allowed_at = 0.0
        self.lock = Lock()

    def acquire(self):

        with self.lock:

            now = time.monotonic()

            scheduled_at = max(
                now,
                self.next_allowed_at,
            )

            self.next_allowed_at = (
                scheduled_at + self.min_interval
            )

        delay = scheduled_at - now

        if delay > 0:
            time.sleep(delay)


_LIMITERS = {}
_LIMITERS_LOCK = Lock()


def get_rate_limiter(
    provider: str,
    min_interval: float,
):

    with _LIMITERS_LOCK:

        if provider not in _LIMITERS:

            _LIMITERS[provider] = RateLimiter(
                min_interval
            )

        return _LIMITERS[provider]


def get_retry_after(exc) -> float | None:

    response = getattr(exc, "response", None)

    if response is None:
        return None

    value = response.headers.get("Retry-After")

    if not value:
        return None

    try:
        return max(0.0, float(value))

    except ValueError:

        try:

            retry_at = parsedate_to_datetime(value)

            if retry_at.tzinfo is None:
                retry_at = retry_at.replace(
                    tzinfo=timezone.utc
                )

            return max(
                0.0,
                (
                    retry_at
                    - datetime.now(timezone.utc)
                ).total_seconds(),
            )

        except (TypeError, ValueError):
            return None


def is_retryable_exception(exc) -> bool:

    if isinstance(exc, httpx.HTTPStatusError):

        return (
            exc.response.status_code
            in RETRYABLE_STATUS_CODES
        )

    return isinstance(
        exc,
        (
            httpx.TransportError,
            TimeoutError,
            ConnectionError,
        ),
    )


def resilient_provider(
    provider: str,
    min_interval: float = 1.0,
    max_attempts: int = 2,
):

    if min_interval < 0 or max_attempts < 1:
        raise ValueError("Invalid resilience settings")

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            limiter = get_rate_limiter(
                provider,
                min_interval,
            )

            for attempt in range(1, max_attempts + 1):

                limiter.acquire()

                try:

                    return func(*args, **kwargs)

                except Exception as exc:

                    if (
                        not is_retryable_exception(exc)
                        or attempt == max_attempts
                    ):
                        raise

                    retry_after = get_retry_after(exc)

                    if (
                        retry_after is not None
                        and retry_after > MAX_RETRY_DELAY
                    ):
                        raise

                    delay = min(
                        MAX_RETRY_DELAY,
                        (2 ** (attempt - 1))
                        + random.uniform(0, 0.5),
                    )

                    if retry_after is not None:
                        delay = max(delay, retry_after)

                    logger.warning(
                        "%s attempt %s failed. "
                        "Retrying in %.2f seconds.",
                        provider,
                        attempt,
                        delay,
                    )

                    time.sleep(delay)

        return wrapper

    return decorator
