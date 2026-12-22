import json
import logging
import time
import uuid

from contextvars import ContextVar
from datetime import datetime, timezone
from functools import wraps
from logging.handlers import RotatingFileHandler
from pathlib import Path


LOG_DIR = Path("data/logs")
LOG_FILE = LOG_DIR / "marketmind.log"

REQUEST_ID = ContextVar(
    "request_id",
    default="system",
)


class JSONFormatter(logging.Formatter):

    def format(self, record):

        event = {
            "timestamp": datetime.fromtimestamp(
                record.created,
                timezone.utc,
            ).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "request_id": REQUEST_ID.get(),
            "message": record.getMessage(),
        }

        for field in [
            "operation",
            "duration_ms",
            "status",
            "cache_hit",
            "error_type",
        ]:

            if hasattr(record, field):
                event[field] = getattr(record, field)

        return json.dumps(
            event,
            ensure_ascii=False,
        )


def configure_logging():

    LOG_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    logger = logging.getLogger("marketmind_ai")
    logger.setLevel(logging.INFO)
    logger.propagate = False

    if not logger.handlers:

        handler = RotatingFileHandler(
            LOG_FILE,
            maxBytes=5 * 1024 * 1024,
            backupCount=3,
            encoding="utf-8",
        )

        handler.setFormatter(JSONFormatter())

        logger.addHandler(handler)

    return logger


def start_request():

    return REQUEST_ID.set(
        uuid.uuid4().hex
    )


def end_request(token):

    REQUEST_ID.reset(token)


def track_operation(operation: str):

    def decorator(func):

        @wraps(func)
        def wrapper(*args, **kwargs):

            logger = configure_logging()

            start = time.perf_counter()

            try:

                result = func(*args, **kwargs)

                metadata = {
                    "operation": operation,
                    "duration_ms": round(
                        (time.perf_counter() - start)
                        * 1000,
                        2,
                    ),
                    "status": "completed",
                }

                if isinstance(result, dict):

                    metadata["status"] = result.get(
                        "status",
                        "completed",
                    )

                    if "error" in result and result["error"]:
                        metadata["status"] = "error"

                    if "cache_hit" in result:

                        metadata["cache_hit"] = result[
                            "cache_hit"
                        ]

                logger.info(
                    "Operation completed",
                    extra=metadata,
                )

                return result

            except Exception as exc:

                logger.error(
                    "Operation failed",
                    extra={
                        "operation": operation,
                        "status": "error",
                        "error_type": type(exc).__name__,
                        "duration_ms": round(
                            (time.perf_counter() - start)
                            * 1000,
                            2,
                        ),
                    },
                )

                raise

        return wrapper

    return decorator
