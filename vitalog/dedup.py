"""Zusammenfuehrung anwenden (Datenbank) und CLI `vitalog dedup`."""

from __future__ import annotations

import sqlite3

from . import config
from .core.dedup import find_merges
from .db import connect
from .db import repository as repo


def run_dedup(conn: sqlite3.Connection, *, user_id: int = config.DEFAULT_USER_ID) -> int:
    activities = [dict(row) for row in repo.list_activities(conn, user_id=user_id)]
    merges = find_merges(activities)
    for duplicate_id, primary_id in merges:
        repo.merge_activity(conn, duplicate_id, primary_id)
    return len(merges)


def register(subparsers) -> None:
    parser = subparsers.add_parser("dedup", help="Dubletten zwischen Quellen zusammenfuehren")
    parser.add_argument("--db", help="Pfad zur Datenbank")
    parser.set_defaults(handler=_run)


def _run(args) -> int:
    print(f"Zusammengefuehrt: {run_dedup(connect(args.db))}")
    return 0
