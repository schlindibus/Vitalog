"""Plaene speichern und lesen."""

from __future__ import annotations

import sqlite3
from typing import Any

from .. import config
from .model import normalize_plan, normalize_session

SESSION_FIELDS = ("date", "sport", "duration_s", "distance_m", "intensity", "focus", "notes")


def create_plan(conn: sqlite3.Connection, raw: dict[str, Any], *,
                user_id: int = config.DEFAULT_USER_ID) -> int:
    """Legt einen Plan samt Einheiten an (Eingabeformat siehe Skill planning)."""
    plan, sessions = normalize_plan(raw)
    with conn:
        cur = conn.execute(
            "INSERT INTO plan (user_id, name, start_date, end_date, goal) VALUES (?, ?, ?, ?, ?)",
            (user_id, plan["name"], plan["start_date"], plan["end_date"], plan["goal"]),
        )
        plan_id = cur.lastrowid
        for session in sessions:
            _insert_session(conn, plan_id, session, user_id)
    return plan_id


def add_session(conn: sqlite3.Connection, plan_id: int, raw: dict[str, Any], *,
                user_id: int = config.DEFAULT_USER_ID) -> int:
    session = normalize_session(raw)
    with conn:
        return _insert_session(conn, plan_id, session, user_id)


def _insert_session(conn, plan_id, session, user_id) -> int:
    cur = conn.execute(
        f"INSERT INTO planned_session (user_id, plan_id, {', '.join(SESSION_FIELDS)}) "
        f"VALUES (?, ?, {', '.join('?' for _ in SESSION_FIELDS)})",
        (user_id, plan_id, *(session[f] for f in SESSION_FIELDS)),
    )
    return cur.lastrowid


def delete_session(conn: sqlite3.Connection, session_id: int, *,
                   user_id: int = config.DEFAULT_USER_ID) -> None:
    with conn:
        conn.execute("DELETE FROM planned_session WHERE id = ? AND user_id = ?", (session_id, user_id))


def list_plans(conn: sqlite3.Connection, *, user_id: int = config.DEFAULT_USER_ID) -> list[sqlite3.Row]:
    return conn.execute("SELECT * FROM plan WHERE user_id = ? ORDER BY start_date", (user_id,)).fetchall()


def list_sessions(conn: sqlite3.Connection, *, user_id: int = config.DEFAULT_USER_ID,
                  start: str | None = None, end: str | None = None,
                  plan_id: int | None = None) -> list[sqlite3.Row]:
    """Geplante Einheiten im Zeitraum [start, end)."""
    sql = "SELECT * FROM planned_session WHERE user_id = ?"
    args: list[Any] = [user_id]
    if plan_id is not None:
        sql += " AND plan_id = ?"
        args.append(plan_id)
    if start:
        sql += " AND date >= ?"
        args.append(start)
    if end:
        sql += " AND date < ?"
        args.append(end)
    return conn.execute(sql + " ORDER BY date, id", args).fetchall()
