import hashlib
import json
import sqlite3
import time

from pathlib import Path
from datetime import datetime, timezone


CACHE_PATH = Path("data/cache/marketmind_cache.db")

CACHE_TTL = {
    "stock": 300,
    "ipo": 300,
    "gmp": 300,
    "news": 900,
    "fundamentals": 86400,
    "prospectus_discovery": 86400,
}


def get_connection():

    CACHE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    connection = sqlite3.connect(
        str(CACHE_PATH),
        timeout=30,
    )

    connection.row_factory = sqlite3.Row

    connection.execute(
        "PRAGMA journal_mode=WAL"
    )

    connection.execute("""
        CREATE TABLE IF NOT EXISTS cache_entries (
            cache_key TEXT PRIMARY KEY,
            namespace TEXT NOT NULL,
            payload TEXT NOT NULL,
            created_at REAL NOT NULL,
            expires_at REAL NOT NULL
        )
    """)

    connection.execute("""
        CREATE INDEX IF NOT EXISTS idx_cache_expiry
        ON cache_entries(expires_at)
    """)

    connection.commit()

    return connection


def generate_cache_key(
    namespace: str,
    parameters: dict,
) -> str:

    serialized = json.dumps(
        parameters,
        sort_keys=True,
        ensure_ascii=False,
    )

    digest = hashlib.sha256(
        serialized.encode("utf-8")
    ).hexdigest()

    return f"{namespace}:{digest}"


def get_cached(
    namespace: str,
    parameters: dict,
):

    key = generate_cache_key(
        namespace,
        parameters,
    )

    connection = get_connection()

    try:

        row = connection.execute(
            """
            SELECT payload, created_at, expires_at
            FROM cache_entries
            WHERE cache_key = ?
            """,
            (key,),
        ).fetchone()

        if row is None:
            return None

        now = time.time()

        if row["expires_at"] <= now:
            return None

        return {
            "data": json.loads(row["payload"]),
            "cache_hit": True,
            "cache_age_seconds": round(
                now - row["created_at"], 2
            ),
            "cached_at": datetime.fromtimestamp(
                row["created_at"],
                timezone.utc,
            ).isoformat(),
        }

    finally:
        connection.close()


def set_cached(
    namespace: str,
    parameters: dict,
    data,
    ttl_seconds: int | None = None,
):

    ttl = (
        ttl_seconds
        if ttl_seconds is not None
        else CACHE_TTL.get(namespace, 300)
    )

    if ttl <= 0:
        raise ValueError("Cache TTL must be positive")

    key = generate_cache_key(
        namespace,
        parameters,
    )

    payload = json.dumps(
        data,
        ensure_ascii=False,
        allow_nan=False,
    )

    now = time.time()

    connection = get_connection()

    try:

        connection.execute(
            """
            INSERT INTO cache_entries (
                cache_key,
                namespace,
                payload,
                created_at,
                expires_at
            )
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(cache_key)
            DO UPDATE SET
                namespace = excluded.namespace,
                payload = excluded.payload,
                created_at = excluded.created_at,
                expires_at = excluded.expires_at
            """,
            (
                key,
                namespace,
                payload,
                now,
                now + ttl,
            ),
        )

        connection.commit()

    finally:
        connection.close()


def clear_expired_cache() -> int:

    connection = get_connection()

    try:

        cursor = connection.execute(
            """
            DELETE FROM cache_entries
            WHERE expires_at <= ?
            """,
            (time.time(),),
        )

        connection.commit()

        return cursor.rowcount

    finally:
        connection.close()


def get_cache_stats() -> dict:

    connection = get_connection()

    try:

        now = time.time()

        rows = connection.execute(
            """
            SELECT
                namespace,
                COUNT(*) AS total,
                SUM(
                    CASE WHEN expires_at > ?
                    THEN 1 ELSE 0 END
                ) AS active
            FROM cache_entries
            GROUP BY namespace
            """,
            (now,),
        ).fetchall()

        namespaces = {
            row["namespace"]: {
                "total": row["total"],
                "active": row["active"],
                "expired": (
                    row["total"] - row["active"]
                ),
            }
            for row in rows
        }

        return {
            "storage_path": str(CACHE_PATH),
            "total_entries": sum(
                item["total"]
                for item in namespaces.values()
            ),
            "active_entries": sum(
                item["active"]
                for item in namespaces.values()
            ),
            "namespaces": namespaces,
        }

    finally:
        connection.close()
