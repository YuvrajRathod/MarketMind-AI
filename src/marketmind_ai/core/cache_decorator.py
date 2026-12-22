import inspect
import logging

from functools import wraps
from threading import Lock

from marketmind_ai.core.cache import (
    get_cached,
    set_cached,
    generate_cache_key,
)


logger = logging.getLogger(__name__)

# Bounded lock pool for concurrent request deduplication.
_LOCKS = [Lock() for _ in range(64)]


def cached_provider(
    namespace: str,
    ttl_seconds: int,
):

    def decorator(func):

        signature = inspect.signature(func)

        @wraps(func)
        def wrapper(*args, **kwargs):

            bound = signature.bind(*args, **kwargs)
            bound.apply_defaults()

            parameters = {
                "provider": func.__module__,
                "function": func.__name__,
                "arguments": dict(bound.arguments),
                "cache_version": 1,
            }

            try:
                key = generate_cache_key(
                    namespace,
                    parameters,
                )
            except (TypeError, ValueError):
                return func(*args, **kwargs)

            lock = _LOCKS[
                int(key.rsplit(":", 1)[1][:8], 16)
                % len(_LOCKS)
            ]

            with lock:

                try:
                    cached = get_cached(
                        namespace,
                        parameters,
                    )
                except Exception as exc:
                    logger.warning(
                        "Cache read failed: %s", exc
                    )
                    cached = None

                if cached is not None:

                    result = cached["data"]

                    if isinstance(result, dict):
                        return {
                            **result,
                            "cache_hit": True,
                            "cache_age_seconds": cached[
                                "cache_age_seconds"
                            ],
                            "cached_at": cached["cached_at"],
                        }

                    return result

                result = func(*args, **kwargs)

                if not isinstance(result, dict):
                    return result

                cacheable = (
                    not result.get("error")
                    and not result.get("errors")
                    and result.get("status") in {
                        "success", None
                    }
                )

                if cacheable:

                    try:
                        set_cached(
                            namespace=namespace,
                            parameters=parameters,
                            data=result,
                            ttl_seconds=ttl_seconds,
                        )
                    except Exception as exc:
                        logger.warning(
                            "Cache write failed: %s", exc
                        )

                return {
                    **result,
                    "cache_hit": False,
                    "cache_age_seconds": 0,
                }

        return wrapper

    return decorator
