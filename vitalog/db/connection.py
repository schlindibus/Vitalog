"""Verbindung oeffnen und Migrationen anwenden."""

from __future__ import annotations

import sqlite3

from .. import config
from .migrations import MIGRATIONS


def connect(path: str | None = None, *, apply_migrations: bool = True) -> sqlite3.Connection:
    """Oeffnet die Datenbank (Standard: VITALOG_DB) und bringt das Schema auf den neuesten Stand."""
    conn = sqlite3.connect(path or config.db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    if apply_migrations:
        migrate(conn)
    return conn


def current_version(conn: sqlite3.Connection) -> int:
    conn.execute("CREATE TABLE IF NOT EXISTS schema_version (version INTEGER NOT NULL)")
    row = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
    return row[0] or 0


def migrate(conn: sqlite3.Connection) -> int:
    """Wendet alle noch fehlenden Migrationen in Reihenfolge an. Gibt die neue Version zurueck."""
    version = current_version(conn)
    for number, sql in enumerate(MIGRATIONS, start=1):
        if number <= version:
            continue
        with conn:
            conn.executescript(sql)
            conn.execute("INSERT INTO schema_version (version) VALUES (?)", (number,))
        version = number
    return version
