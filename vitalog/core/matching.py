"""Soll/Ist: geplante Einheiten mit absolvierten Aktivitaeten verknuepfen (reine Logik, Skill matching)."""

from __future__ import annotations

from collections import defaultdict
from typing import Any, Mapping, Sequence

from . import sports

DONE_RATIO = 0.8          # ab 80 % des geplanten Umfangs gilt eine Einheit als erledigt
MIN_SCORE = 0.2

Row = Mapping[str, Any]


def _ratio(planned: Row, actual_duration: float | None, actual_distance: float | None) -> float | None:
    """Ist/Soll ueber Dauer, sonst Distanz. None, wenn nichts vergleichbar ist."""
    if planned.get("duration_s") and actual_duration:
        return actual_duration / planned["duration_s"]
    if planned.get("distance_m") and actual_distance:
        return actual_distance / planned["distance_m"]
    return None


def score(planned: Row, activity: Row) -> float:
    """0 = passt nicht, 1 = perfekt. Sportart muss kompatibel sein."""
    if not sports.is_compatible(planned["sport"], activity["sport"]):
        return 0.0
    ratio = _ratio(planned, activity.get("duration_s"), activity.get("distance_m"))
    if ratio is None:
        return 0.5
    exact = 1.0 if planned["sport"] == activity["sport"] else 0.9
    return max(0.0, exact - min(abs(1 - ratio), 1.0) * 0.8)


def match_day(planned: Sequence[Row], activities: Sequence[Row]) -> list[tuple[int, int, float]]:
    """Ordnet Aktivitaeten eines Tages zu. Rueckgabe: (planned_id, activity_id, score).

    Erst greedy fuer normale Einheiten (beste Paare zuerst), danach nimmt eine Koppeleinheit
    alle uebrigen Rad- und Laufaktivitaeten des Tages.
    """
    pairs = []
    for p in planned:
        if p["sport"] == sports.BRICK:
            continue
        for a in activities:
            s = score(p, a)
            if s >= MIN_SCORE:
                pairs.append((s, p["id"], a["id"]))
    pairs.sort(reverse=True)

    used_planned: set[int] = set()
    used_activities: set[int] = set()
    result = []
    for s, pid, aid in pairs:
        if pid in used_planned or aid in used_activities:
            continue
        used_planned.add(pid)
        used_activities.add(aid)
        result.append((pid, aid, round(s, 3)))

    for p in planned:
        if p["sport"] != sports.BRICK:
            continue
        for a in activities:
            if a["id"] not in used_activities and sports.is_compatible(sports.BRICK, a["sport"]):
                used_activities.add(a["id"])
                result.append((p["id"], a["id"], 1.0))
    return result


def match(planned: Sequence[Row], activities: Sequence[Row], *, day_of=lambda a: a["date"]) -> list[tuple[int, int, float]]:
    """Gruppiert nach Tag und ruft match_day. `day_of` liefert den lokalen Tag einer Aktivitaet."""
    planned_by_day: dict[str, list[Row]] = defaultdict(list)
    activities_by_day: dict[str, list[Row]] = defaultdict(list)
    for p in planned:
        planned_by_day[p["date"]].append(p)
    for a in activities:
        activities_by_day[day_of(a)].append(a)
    result = []
    for day, items in planned_by_day.items():
        result += match_day(items, activities_by_day.get(day, []))
    return result


def status(planned: Row, matched: Sequence[Row], today: str) -> dict[str, Any]:
    """Status einer geplanten Einheit: done, partial, missed oder open."""
    duration = sum(a.get("duration_s") or 0 for a in matched) or None
    distance = sum(a.get("distance_m") or 0 for a in matched) or None
    ratio = _ratio(planned, duration, distance) if matched else None
    if matched:
        state = "done" if ratio is None or ratio >= DONE_RATIO else "partial"
    else:
        state = "open" if planned["date"] >= today else "missed"
    return {"state": state, "ratio": round(ratio, 2) if ratio is not None else None,
            "actual_duration_s": duration, "actual_distance_m": distance}
