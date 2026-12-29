"""CLI: vitalog plan import|add|list|week|delete"""

from __future__ import annotations

import json
from datetime import date, timedelta

from ..core import sports
from ..db import connect
from . import store
from .model import GYM_FOCUS, INTENSITIES, PlanError


def week_bounds(day: str | None) -> tuple[str, str]:
    """Montag bis naechster Montag (exklusiv) der Woche, in der `day` liegt."""
    d = date.fromisoformat(day) if day else date.today()
    monday = d - timedelta(days=d.weekday())
    return monday.isoformat(), (monday + timedelta(days=7)).isoformat()


def format_session(row) -> str:
    parts = [row["date"], sports.LABELS.get(row["sport"], row["sport"])]
    if row["duration_s"]:
        parts.append(f"{row['duration_s'] // 60} min")
    if row["distance_m"]:
        parts.append(f"{row['distance_m'] / 1000:g} km")
    parts += [v for v in (row["intensity"], row["focus"], row["notes"]) if v]
    return f"[{row['id']}] " + " | ".join(parts)


def register(subparsers) -> None:
    parser = subparsers.add_parser("plan", help="Trainingsplaene verwalten")
    parser.add_argument("--db", help="Pfad zur Datenbank")
    sub = parser.add_subparsers(dest="plan_command", required=True)

    p = sub.add_parser("import", help="Plan aus JSON-Datei anlegen")
    p.add_argument("file")
    p.set_defaults(handler=_import)

    p = sub.add_parser("add", help="Einheit zu einem Plan hinzufuegen")
    p.add_argument("plan_id", type=int)
    p.add_argument("date")
    p.add_argument("sport", choices=sports.ALL)
    p.add_argument("--duration-min", type=float)
    p.add_argument("--distance-km", type=float)
    p.add_argument("--intensity", choices=INTENSITIES)
    p.add_argument("--focus", choices=GYM_FOCUS)
    p.add_argument("--notes")
    p.set_defaults(handler=_add)

    p = sub.add_parser("list", help="Plaene anzeigen")
    p.set_defaults(handler=_list)

    p = sub.add_parser("week", help="Geplante Einheiten einer Woche")
    p.add_argument("--date", help="ein Tag der Woche (Standard: heute)")
    p.set_defaults(handler=_week)

    p = sub.add_parser("delete", help="Geplante Einheit loeschen")
    p.add_argument("session_id", type=int)
    p.set_defaults(handler=_delete)


def _import(args) -> int:
    with open(args.file, encoding="utf-8") as fh:
        raw = json.load(fh)
    try:
        plan_id = store.create_plan(connect(args.db), raw)
    except PlanError as exc:
        print(f"Fehler: {exc}")
        return 1
    print(f"Plan {plan_id} angelegt")
    return 0


def _add(args) -> int:
    raw = {"date": args.date, "sport": args.sport, "duration_min": args.duration_min,
           "distance_km": args.distance_km, "intensity": args.intensity,
           "focus": args.focus, "notes": args.notes}
    try:
        session_id = store.add_session(connect(args.db), args.plan_id, raw)
    except PlanError as exc:
        print(f"Fehler: {exc}")
        return 1
    print(f"Einheit {session_id} angelegt")
    return 0


def _list(args) -> int:
    for row in store.list_plans(connect(args.db)):
        print(f"[{row['id']}] {row['name']} {row['start_date']} bis {row['end_date']} {row['goal'] or ''}".rstrip())
    return 0


def _week(args) -> int:
    start, end = week_bounds(args.date)
    print(f"Woche {start}")
    for row in store.list_sessions(connect(args.db), start=start, end=end):
        print("  " + format_session(row))
    return 0


def _delete(args) -> int:
    store.delete_session(connect(args.db), args.session_id)
    return 0
