"""The app database: one SQLite file (DATA_DIR/wikichat.db) for settings chosen in the web app
(the model per role) and, through chat_store.py, the saved conversations.

There are no users: WikiChat has no login and is meant for localhost or a trusted network.
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS app_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL
);
"""


class AppDB:
    def __init__(self, path: Path):
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        self._db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self._db.row_factory = sqlite3.Row
        self._db.executescript(SCHEMA)

    def close(self) -> None:
        self._db.close()

    def _q(self, sql: str, *args) -> list[sqlite3.Row]:
        with self._lock:
            return self._db.execute(sql, args).fetchall()

    def get_settings(self, prefix: str = "") -> dict[str, str]:
        rows = self._q("SELECT key, value FROM app_settings WHERE key LIKE ?", f"{prefix}%")
        return {r["key"]: r["value"] for r in rows}

    def set_setting(self, key: str, value: str) -> None:
        self._q("""INSERT INTO app_settings (key, value, updated_at) VALUES (?, ?, ?)
                   ON CONFLICT(key) DO UPDATE SET value = excluded.value, updated_at = excluded.updated_at""",
                key, value, datetime.now(timezone.utc).isoformat(timespec="seconds"))

    def delete_setting(self, key: str) -> None:
        self._q("DELETE FROM app_settings WHERE key = ?", key)


_db: AppDB | None = None
_pinned = False  # set_db() was used: keep that database regardless of settings


def app_db() -> AppDB:
    """The process-wide database at DATA_DIR/wikichat.db (reopened if DATA_DIR changes)."""
    global _db
    from app.config import get_settings
    if _pinned and _db is not None:
        return _db
    path = get_settings().db_path
    if _db is None or _db.path != path:
        if _db is not None:
            _db.close()
        _db = AppDB(path)
    return _db


def set_db(db: AppDB | None) -> None:
    """Tests point the app at a temporary database (None goes back to DATA_DIR)."""
    global _db, _pinned
    _db, _pinned = db, db is not None
