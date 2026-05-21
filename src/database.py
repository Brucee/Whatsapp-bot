import sqlite3
from pathlib import Path
from typing import Any

from config import ROOT, Settings


def connect(settings: Settings) -> sqlite3.Connection:
    if settings.db_driver != "sqlite":
        raise NotImplementedError("MySQL is planned, SQLite is the default for the first MVP.")

    settings.sqlite_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(settings.sqlite_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(settings: Settings) -> None:
    schema = (ROOT / "data" / "schema.sql").read_text(encoding="utf-8")
    with connect(settings) as conn:
        conn.executescript(schema)
        ensure_schema(conn)


def ensure_schema(conn: sqlite3.Connection) -> None:
    columns = {
        row["name"]
        for row in conn.execute("PRAGMA table_info(messages)").fetchall()
    }
    if "visible" not in columns:
        conn.execute("ALTER TABLE messages ADD COLUMN visible INTEGER NOT NULL DEFAULT 1")
        conn.commit()


def get_setting(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return str(row["value"]) if row else default


def set_setting(conn: sqlite3.Connection, key: str, value: Any) -> None:
    conn.execute(
        "INSERT INTO settings (key, value) VALUES (?, ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (key, str(value)),
    )
    conn.commit()
