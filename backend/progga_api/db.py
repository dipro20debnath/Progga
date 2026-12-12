"""SQLite storage with versioned migrations.

All access goes through :class:`Database`. Each request opens a short-lived connection, which keeps
SQLite usage thread-safe under FastAPI's threadpool without a global lock.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

# Each entry is (version, sql). Never edit a shipped migration: append a new one.
MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        CREATE TABLE settings (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );
        CREATE TABLE conversations (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            title      TEXT NOT NULL DEFAULT 'New chat',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE TABLE messages (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            conversation_id INTEGER NOT NULL REFERENCES conversations(id) ON DELETE CASCADE,
            role            TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
            content         TEXT NOT NULL,
            model           TEXT,
            created_at      TEXT NOT NULL
        );
        CREATE INDEX idx_messages_conv ON messages(conversation_id, id);
        CREATE TABLE memories (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            category   TEXT NOT NULL,
            content    TEXT NOT NULL,
            source     TEXT NOT NULL DEFAULT 'user',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """,
    ),
    (
        2,
        # The exact text sent to the model for a message (user text + the app's [Note: …]). Re-sending past
        # turns byte-identically lets Ollama reuse its prompt cache; NULL means "same as content".
        "ALTER TABLE messages ADD COLUMN prompt_content TEXT;",
    ),
]


def now_iso() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


class Database:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def connect(self) -> Iterator[sqlite3.Connection]:
        conn = sqlite3.connect(self.path, timeout=10)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    # ---------------------------------------------------------------- migrations
    def migrate(self) -> int:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
            row = conn.execute("SELECT MAX(version) AS v FROM schema_version").fetchone()
            current = row["v"] or 0
            for version, sql in MIGRATIONS:
                if version > current:
                    conn.executescript(sql)
                    conn.execute("INSERT INTO schema_version (version) VALUES (?)", (version,))
                    current = version
            return current

    def schema_version(self) -> int:
        with self.connect() as conn:
            row = conn.execute("SELECT MAX(version) AS v FROM schema_version").fetchone()
            return row["v"] or 0

    # ---------------------------------------------------------------- settings (JSON values)
    def get_setting(self, key: str, default: Any = None) -> Any:
        with self.connect() as conn:
            row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
        return json.loads(row["value"]) if row else default

    def set_setting(self, key: str, value: Any) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO settings (key, value) VALUES (?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
                (key, json.dumps(value, ensure_ascii=False)),
            )

    # ---------------------------------------------------------------- conversations
    def create_conversation(self, title: str = "New chat") -> int:
        ts = now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO conversations (title, created_at, updated_at) VALUES (?, ?, ?)", (title, ts, ts)
            )
            return int(cur.lastrowid)

    def list_conversations(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT c.*, (SELECT COUNT(*) FROM messages m WHERE m.conversation_id = c.id) AS message_count "
                "FROM conversations c ORDER BY updated_at DESC, id DESC"
            ).fetchall()
        return [dict(r) for r in rows]

    def get_conversation(self, conv_id: int) -> dict[str, Any] | None:
        with self.connect() as conn:
            row = conn.execute("SELECT * FROM conversations WHERE id = ?", (conv_id,)).fetchone()
        return dict(row) if row else None

    def rename_conversation(self, conv_id: int, title: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE conversations SET title = ? WHERE id = ?", (title, conv_id))

    def delete_conversation(self, conv_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM conversations WHERE id = ?", (conv_id,))
            return cur.rowcount > 0

    def add_message(
        self,
        conv_id: int,
        role: str,
        content: str,
        model: str | None = None,
        prompt_content: str | None = None,
    ) -> int:
        ts = now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO messages (conversation_id, role, content, model, created_at, prompt_content) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (conv_id, role, content, model, ts, prompt_content),
            )
            conn.execute("UPDATE conversations SET updated_at = ? WHERE id = ?", (ts, conv_id))
            return int(cur.lastrowid)

    def get_messages(self, conv_id: int, limit: int | None = None) -> list[dict[str, Any]]:
        with self.connect() as conn:
            if limit:
                rows = conn.execute(
                    "SELECT * FROM (SELECT * FROM messages WHERE conversation_id = ? ORDER BY id DESC LIMIT ?) "
                    "ORDER BY id ASC",
                    (conv_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id ASC", (conv_id,)
                ).fetchall()
        return [dict(r) for r in rows]

    # ---------------------------------------------------------------- memories
    def add_memory(self, category: str, content: str, source: str = "user") -> int:
        ts = now_iso()
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO memories (category, content, source, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (category, content, source, ts, ts),
            )
            return int(cur.lastrowid)

    def list_memories(self) -> list[dict[str, Any]]:
        with self.connect() as conn:
            rows = conn.execute("SELECT * FROM memories ORDER BY updated_at DESC, id DESC").fetchall()
        return [dict(r) for r in rows]

    def update_memory(self, mem_id: int, category: str, content: str) -> bool:
        with self.connect() as conn:
            cur = conn.execute(
                "UPDATE memories SET category = ?, content = ?, updated_at = ? WHERE id = ?",
                (category, content, now_iso(), mem_id),
            )
            return cur.rowcount > 0

    def delete_memory(self, mem_id: int) -> bool:
        with self.connect() as conn:
            cur = conn.execute("DELETE FROM memories WHERE id = ?", (mem_id,))
            return cur.rowcount > 0

    def delete_all_memories(self) -> int:
        with self.connect() as conn:
            return conn.execute("DELETE FROM memories").rowcount

    # ---------------------------------------------------------------- backup / export
    def backup_to(self, dest: Path) -> Path:
        dest.parent.mkdir(parents=True, exist_ok=True)
        src = sqlite3.connect(self.path)
        try:
            out = sqlite3.connect(dest)
            try:
                src.backup(out)
            finally:
                out.close()
        finally:
            src.close()
        return dest

    def export_all(self) -> dict[str, Any]:
        convs = self.list_conversations()
        return {
            "exported_at": now_iso(),
            "schema_version": self.schema_version(),
            "profile": self.get_setting("profile"),
            "memories": self.list_memories(),
            "conversations": [{**c, "messages": self.get_messages(c["id"])} for c in convs],
        }
