import sqlite3

from datetime import datetime, timezone
from config import DATABASE_PATH


def get_connection():
    DATABASE_PATH.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row

    return conn


def init_db():

    with get_connection() as conn:

        conn.executescript("""
            CREATE TABLE IF NOT EXISTS chats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                chat_id INTEGER NOT NULL,
                role TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY(chat_id)
                    REFERENCES chats(id)
            );

            CREATE TABLE IF NOT EXISTS cache (
                cache_key TEXT PRIMARY KEY,
                response TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
        """)


def create_chat(title="Нова розмова"):

    with get_connection() as conn:

        cursor = conn.execute(
            """
            INSERT INTO chats (title, created_at)
            VALUES (?, ?)
            """,
            (
                title,
                datetime.now(timezone.utc).isoformat()
            )
        )

        return cursor.lastrowid


def get_chats():

    with get_connection() as conn:

        return conn.execute(
            """
            SELECT * FROM chats
            ORDER BY id DESC
            """
        ).fetchall()


def save_message(chat_id, role, content):

    with get_connection() as conn:

        conn.execute(
            """
            INSERT INTO messages
            (chat_id, role, content, created_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                chat_id,
                role,
                content,
                datetime.now(timezone.utc).isoformat()
            )
        )


def get_messages(chat_id, limit=100):

    with get_connection() as conn:

        rows = conn.execute(
            """
            SELECT role, content
            FROM messages
            WHERE chat_id = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (chat_id, limit)
        ).fetchall()

        return list(reversed(rows))
