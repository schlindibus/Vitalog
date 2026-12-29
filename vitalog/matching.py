"""Soll/Ist anwenden (Datenbank) und CLI `vitalog match`."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from . import config
from .core import matching, sports, timeutil
from .db import connect
from .db import repository as repo
from .planning import store
from .planning.commands import week_bounds


def run_matching(conn: sqlite3.Connection, start: str, end: str, *,
                 user_id: int = config.DEFAULT_USER_ID) -> int:
    """Berechnet automatische Zuordnungen fuer lokale Tage [start, end) neu. Manuelle bleiben."""
    planned = [dict(r) for r in store.list_sessions(conn, user_id=user_id, start=start, end=end)]
    utc_start, utc_end = timeutil.utc_bounds(start, end)
    activities = [dict(r) for r in repo.list_activities(conn, user_id=user_id, start=utc_start, end=utc_end)]

    planned_ids = [p["id"] for p in planned]
    with conn:
        if planned_ids:
            marks = ",".join("?" * len(planned_ids))
            conn.execute(f"DELETE FROM session_match WHERE manual = 0 AND planned_session_id IN ({marks})",
                         planned_ids)
        manual = conn.execute("SELECT planned_session_id, activity_id FROM session_match "
                              "WHERE user_id = ? AND manual = 1", (user_id,)).fetchall()
        taken_activities = {r["activity_id"] for r in manual}
        fixed_planned = {r["planned_session_id"] for r in manual}

        tz = timeutil.local_tz()
        free_planned = [p for p in planned if p["id"] not in fixed_planned]
        free_activities = [a for a in activities if a["id"] not in taken_activities]
        pairs = matching.match(free_planned, free_activities,
                               day_of=lambda a: timeutil.local_date(a["start_time"], tz))
        conn.executemany(
            "INSERT INTO session_match (user_id, planned_session_id, activity_id, score) VALUES (?, ?, ?, ?)",
            [(user_id, pid, aid, s) for pid, aid, s in pairs],
        )
    return len(pairs)


def link(conn: sqlite3.Connection, planned_id: int, activity_id: int, *,
         user_id: int = config.DEFAULT_USER_ID) -> None:
    with conn:
        conn.execute("DELETE FROM session_match WHERE activity_id = ?", (activity_id,))
        conn.execute("INSERT INTO session_match (user_id, planned_session_id, activity_id, score, manual) "
                     "VALUES (?, ?, ?, 1.0, 1)", (user_id, planned_id, activity_id))


def unlink(conn: sqlite3.Connection, activity_id: int) -> None:
    with conn:
        conn.execute("DELETE FROM session_match WHERE activity_id = ?", (activity_id,))


def compliance(conn: sqlite3.Connection, start: str, end: str, *, today: str | None = None,
               user_id: int = config.DEFAULT_USER_ID) -> list[dict[str, Any]]:
    """Je geplanter Einheit: Plan, zugeordnete Aktivitaeten und Status."""
    today = today or date.today().isoformat()
    result = []
    for row in store.list_sessions(conn, user_id=user_id, start=start, end=end):
        p = dict(row)
        matched = [dict(a) for a in conn.execute(
            "SELECT a.* FROM session_match m JOIN activity a ON a.id = m.activity_id "
            "WHERE m.planned_session_id = ? ORDER BY a.start_time", (p["id"],))]
        result.append({"planned": p, "activities": matched, **matching.status(p, matched, today)})
    return result


STATE_LABEL = {"done": "erledigt", "partial": "teilweise", "missed": "verpasst", "open": "offen"}


def register(subparsers) -> None:
    parser = subparsers.add_parser("match", help="Soll/Ist: Aktivitaeten geplanten Einheiten zuordnen")
    parser.add_argument("--db", help="Pfad zur Datenbank")
    parser.add_argument("--date", help="ein Tag der Woche (Standard: heute)")
    sub = parser.add_subparsers(dest="match_command")
    p = sub.add_parser("link", help="Aktivitaet manuell zuordnen")
    p.add_argument("planned_id", type=int)
    p.add_argument("activity_id", type=int)
    p.set_defaults(handler=_link)
    p = sub.add_parser("unlink", help="Zuordnung einer Aktivitaet entfernen")
    p.add_argument("activity_id", type=int)
    p.set_defaults(handler=_unlink)
    parser.set_defaults(handler=_week)


def _week(args) -> int:
    conn = connect(args.db)
    start, end = week_bounds(args.date)
    run_matching(conn, start, end)
    print(f"Woche {start}")
    for item in compliance(conn, start, end):
        p = item["planned"]
        ratio = f" {int(item['ratio'] * 100)} %" if item["ratio"] is not None else ""
        acts = ", ".join(str(a["id"]) for a in item["activities"])
        print(f"  [{p['id']}] {p['date']} {sports.LABELS.get(p['sport'], p['sport'])}: "
              f"{STATE_LABEL[item['state']]}{ratio}" + (f" (Aktivitaet {acts})" if acts else ""))
    return 0


def _link(args) -> int:
    link(connect(args.db), args.planned_id, args.activity_id)
    return 0


def _unlink(args) -> int:
    unlink(connect(args.db), args.activity_id)
    return 0
