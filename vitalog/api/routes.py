"""Routen der API. `handle()` ist ohne Netzwerk testbar; server.py bindet sie an HTTP."""

from __future__ import annotations

import re
import sqlite3
from datetime import date, timedelta
from typing import Any, Callable

from ..core import sports, timeutil
from ..db import repository as repo
from ..planning import store
from ..planning.model import GYM_FOCUS, INTENSITIES, PlanError
from ..report import build_report

Response = tuple[int, Any]
Handler = Callable[..., Response]

ROUTES: list[tuple[str, re.Pattern, Handler]] = []


def route(method: str, pattern: str):
    def decorator(func: Handler) -> Handler:
        ROUTES.append((method, re.compile(f"^{pattern}$"), func))
        return func
    return decorator


def handle(conn: sqlite3.Connection, method: str, path: str, query: dict[str, str],
           body: Any = None) -> Response:
    """Fuehrt eine Anfrage aus und gibt (HTTP-Status, JSON-Daten) zurueck."""
    for m, pattern, func in ROUTES:
        match = pattern.match(path)
        if match and m == method:
            try:
                return func(conn, query=query, body=body, **match.groupdict())
            except PlanError as exc:
                return 400, {"error": str(exc)}
            except (ValueError, KeyError) as exc:
                return 400, {"error": f"Ungueltige Anfrage: {exc}"}
    return 404, {"error": "Nicht gefunden"}


def _range(query: dict[str, str], default_days: int = 28) -> tuple[str, str]:
    end = query.get("end") or (date.today() + timedelta(days=1)).isoformat()
    start = query.get("start") or (date.fromisoformat(end) - timedelta(days=default_days)).isoformat()
    date.fromisoformat(start), date.fromisoformat(end)
    return start, end


@route("GET", "/api/meta")
def meta(conn, **_) -> Response:
    return 200, {"sports": [{"id": s, "label": sports.LABELS[s]} for s in sports.ALL],
                 "intensities": list(INTENSITIES), "gym_focus": list(GYM_FOCUS)}


@route("GET", "/api/report")
def report(conn, query, **_) -> Response:
    day = query.get("date")
    if day:
        date.fromisoformat(day)
    return 200, build_report(conn, day)


@route("GET", "/api/plans")
def plans(conn, **_) -> Response:
    return 200, [dict(r) for r in store.list_plans(conn)]


@route("POST", "/api/plans")
def create_plan(conn, body, **_) -> Response:
    plan_id = store.create_plan(conn, body or {})
    return 201, {"id": plan_id}


@route("GET", "/api/sessions")
def sessions(conn, query, **_) -> Response:
    start, end = _range(query)
    return 200, [dict(r) for r in store.list_sessions(conn, start=start, end=end)]


@route("POST", r"/api/plans/(?P<plan_id>\d+)/sessions")
def add_session(conn, body, plan_id, **_) -> Response:
    if not conn.execute("SELECT 1 FROM plan WHERE id = ?", (int(plan_id),)).fetchone():
        return 404, {"error": "Plan nicht gefunden"}
    return 201, {"id": store.add_session(conn, int(plan_id), body or {})}


@route("DELETE", r"/api/sessions/(?P<session_id>\d+)")
def delete_session(conn, session_id, **_) -> Response:
    store.delete_session(conn, int(session_id))
    return 200, {"ok": True}


@route("GET", "/api/activities")
def activities(conn, query, **_) -> Response:
    start, end = _range(query)
    utc_start, utc_end = timeutil.utc_bounds(start, end)
    rows = repo.list_activities(conn, start=utc_start, end=utc_end)
    tz = timeutil.local_tz()
    result = []
    for r in rows:
        item = {k: r[k] for k in r.keys() if k != "raw_json"}
        item["day"] = timeutil.local_date(r["start_time"], tz)
        result.append(item)
    return 200, sorted(result, key=lambda a: a["start_time"], reverse=True)


@route("GET", "/api/health")
def health(conn, query, **_) -> Response:
    start, end = _range(query, default_days=42)
    return 200, [dict(r) for r in repo.list_daily_health(conn, start=start, end=end)]
