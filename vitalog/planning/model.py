"""Validierung und Normalisierung von Plaenen (reine Logik)."""

from __future__ import annotations

from datetime import date
from typing import Any

from ..core import sports

INTENSITIES = ("recovery", "easy", "moderate", "threshold", "interval", "race")
GYM_FOCUS = ("mobility", "strength", "prevention", "core")


class PlanError(ValueError):
    pass


def _date(value: Any, field: str) -> str:
    try:
        return date.fromisoformat(str(value)).isoformat()
    except ValueError as exc:
        raise PlanError(f"{field}: ungueltiges Datum {value!r} (erwartet YYYY-MM-DD)") from exc


def normalize_session(raw: dict[str, Any]) -> dict[str, Any]:
    """Eingabe in Minuten/Kilometern -> Speicherform in Sekunden/Metern."""
    sport = raw.get("sport")
    if sport not in sports.ALL:
        raise PlanError(f"sport: {sport!r} unbekannt, erlaubt: {', '.join(sports.ALL)}")
    intensity = raw.get("intensity")
    if intensity is not None and intensity not in INTENSITIES:
        raise PlanError(f"intensity: {intensity!r} unbekannt, erlaubt: {', '.join(INTENSITIES)}")
    focus = raw.get("focus")
    if sport == sports.GYM and focus is not None and focus not in GYM_FOCUS:
        raise PlanError(f"focus: {focus!r} unbekannt, erlaubt: {', '.join(GYM_FOCUS)}")
    duration_min = raw.get("duration_min")
    distance_km = raw.get("distance_km")
    if duration_min is None and distance_km is None:
        raise PlanError("duration_min oder distance_km angeben")
    return {
        "date": _date(raw.get("date"), "date"),
        "sport": sport,
        "duration_s": int(float(duration_min) * 60) if duration_min is not None else None,
        "distance_m": float(distance_km) * 1000 if distance_km is not None else None,
        "intensity": intensity,
        "focus": focus,
        "notes": raw.get("notes"),
    }


def normalize_plan(raw: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not raw.get("name"):
        raise PlanError("name fehlt")
    plan = {
        "name": raw["name"],
        "start_date": _date(raw.get("start_date"), "start_date"),
        "end_date": _date(raw.get("end_date"), "end_date"),
        "goal": raw.get("goal"),
    }
    if plan["end_date"] < plan["start_date"]:
        raise PlanError("end_date liegt vor start_date")
    sessions = [normalize_session(s) for s in raw.get("sessions", [])]
    for s in sessions:
        if not plan["start_date"] <= s["date"] <= plan["end_date"]:
            raise PlanError(f"Einheit am {s['date']} liegt ausserhalb des Plans")
    return plan, sessions
