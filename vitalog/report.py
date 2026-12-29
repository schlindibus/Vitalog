"""Wochenreport aus der Datenbank und CLI `vitalog report`.

`build_report` liefert ein JSON-faehiges dict, das spaeter auch die API fuers Frontend nutzt.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from typing import Any

from . import config
from .core import analysis, sports, timeutil
from .db import connect
from .db import repository as repo
from .matching import STATE_LABEL, compliance, run_matching


def _max_hr() -> float | None:
    value = config.get("VITALOG_MAX_HR")
    return float(value) if value else None


def build_report(conn: sqlite3.Connection, day: str | None = None, *, today: str | None = None,
                 user_id: int = config.DEFAULT_USER_ID) -> dict[str, Any]:
    today = today or date.today().isoformat()
    start = analysis.week_start(day or today)
    end = (date.fromisoformat(start) + timedelta(days=7)).isoformat()
    last_day = min(today, (date.fromisoformat(end) - timedelta(days=1)).isoformat())
    history_from = (date.fromisoformat(start) - timedelta(days=35)).isoformat()

    tz = timeutil.local_tz()
    utc_from, utc_to = timeutil.utc_bounds(history_from, end, tz)
    activities = [{**dict(a), "day": timeutil.local_date(a["start_time"], tz)}
                  for a in repo.list_activities(conn, user_id=user_id, start=utc_from, end=utc_to)]
    health = [dict(h) for h in repo.list_daily_health(conn, user_id=user_id, start=history_from, end=end)]

    prev_start = (date.fromisoformat(start) - timedelta(days=7)).isoformat()
    this_week = analysis.volume_by_sport(a for a in activities if start <= a["day"] < end)
    last_week = analysis.volume_by_sport(a for a in activities if prev_start <= a["day"] < start)

    max_hr = _max_hr()
    loads = analysis.daily_load(activities, max_hr)
    ratio = analysis.acwr(loads, last_day)
    prev_ratio = analysis.acwr(loads, (date.fromisoformat(last_day) - timedelta(days=7)).isoformat())
    rec = analysis.recovery(health, last_day)

    run_matching(conn, start, end, user_id=user_id)
    sessions = compliance(conn, start, end, today=today, user_id=user_id)
    planned_s = sum(s["planned"]["duration_s"] or 0 for s in sessions)
    done_s = sum(s["actual_duration_s"] or 0 for s in sessions)

    return {
        "week_start": start,
        "volume": this_week,
        "volume_last_week": last_week,
        "load": ratio,
        "recovery": rec,
        "plan": {
            "sessions": sessions,
            "planned_duration_s": planned_s,
            "matched_duration_s": done_s,
            "states": {k: sum(1 for s in sessions if s["state"] == k) for k in STATE_LABEL},
        },
        "warnings": analysis.warnings(this_week=this_week, last_week=last_week, ratio=ratio["ratio"],
                                      rec=rec, load_rising=ratio["acute"] > prev_ratio["acute"]),
    }


def _hm(seconds: float) -> str:
    minutes = int(seconds // 60)
    return f"{minutes // 60}:{minutes % 60:02d} h"


def format_report(r: dict[str, Any]) -> str:
    lines = [f"Woche ab {r['week_start']}", "", "Umfang"]
    for sport in sports.ALL:
        v = r["volume"].get(sport)
        if v:
            km = f", {v['distance_m'] / 1000:.1f} km" if v["distance_m"] else ""
            lines.append(f"  {sports.LABELS[sport]}: {v['count']}x, {_hm(v['duration_s'])}{km}")
    if not r["volume"]:
        lines.append("  keine Aktivitaeten")

    p = r["plan"]
    if p["sessions"]:
        share = f" ({round(p['matched_duration_s'] / p['planned_duration_s'] * 100)} %)" if p["planned_duration_s"] else ""
        states = ", ".join(f"{n} {STATE_LABEL[k]}" for k, n in p["states"].items() if n)
        lines += ["", f"Plan: {_hm(p['matched_duration_s'])} von {_hm(p['planned_duration_s'])}{share}; {states}"]

    load = r["load"]
    lines += ["", f"Belastung 7 Tage {load['acute']}, Wochenmittel 28 Tage {load['chronic']}, Verhaeltnis {load['ratio']}"]

    rec = r["recovery"]
    parts = []
    for field, label, fmt in (("hrv_ms", "HRV", "{:.0f} ms"), ("resting_hr", "Ruhepuls", "{:.0f}"),
                              ("sleep_s", "Schlaf", None)):
        value = rec[field]["recent"]
        if value is None:
            continue
        text = f"{value / 3600:.1f} h" if fmt is None else fmt.format(value)
        base = rec[field]["baseline"]
        if base is not None:
            text += f" (Basis {base / 3600:.1f} h)" if fmt is None else f" (Basis {fmt.format(base)})"
        parts.append(f"{label} {text}")
    if parts:
        lines += ["", "Erholung: " + ", ".join(parts)]

    if r["warnings"]:
        lines += ["", "Hinweise"] + [f"  ! {w}" for w in r["warnings"]]
    return "\n".join(lines)


def register(subparsers) -> None:
    parser = subparsers.add_parser("report", help="Wochenreport: Umfang, Plan, Belastung, Erholung")
    parser.add_argument("--db", help="Pfad zur Datenbank")
    parser.add_argument("--date", help="ein Tag der Woche (Standard: heute)")
    parser.add_argument("--json", action="store_true", help="als JSON ausgeben")
    parser.set_defaults(handler=_run)


def _run(args) -> int:
    report = build_report(connect(args.db), args.date)
    print(json.dumps(report, indent=2, ensure_ascii=False) if args.json else format_report(report))
    return 0
