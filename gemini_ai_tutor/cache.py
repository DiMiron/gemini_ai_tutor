import hashlib
import json

from datetime import datetime, timezone, timedelta

from config import CACHE_TTL_HOURS
from database import get_connection


def make_cache_key(prompt):

    normalized = json.dumps(
        prompt,
        ensure_ascii=False,
        sort_keys=True
    )

    return hashlib.sha256(
        normalized.encode("utf-8")
    ).hexdigest()


def get_cached_answer(prompt):

    key = make_cache_key(prompt)

    with get_connection() as conn:

        row = conn.execute(
            """
            SELECT response, created_at
            FROM cache
            WHERE cache_key = ?
            """,
            (key,)
        ).fetchone()

    if not row:
        return None

    created = datetime.fromisoformat(row["created_at"])

    if datetime.now(timezone.utc) - created > timedelta(
        hours=CACHE_TTL_HOURS
    ):
        with get_connection() as conn:
            conn.execute(
                "DELETE FROM cache WHERE cache_key = ?",
                (key,)
            )

        return None

    return row["response"]


def save_cached_answer(prompt, response):

    key = make_cache_key(prompt)

    with get_connection() as conn:

        conn.execute(
            """
            INSERT OR REPLACE INTO cache
            (cache_key, response, created_at)
            VALUES (?, ?, ?)
            """,
            (
                key,
                response,
                datetime.now(timezone.utc).isoformat()
            )
        )
