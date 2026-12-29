"""Dubletten zwischen Quellen erkennen (reine Logik, Skill dedup).

Garmin und Strava liefern oft dieselbe Einheit. Eine Dublette wird nicht geloescht,
sondern bekommt `merged_into` = ID der Hauptaktivitaet.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Mapping, Sequence

from . import sports

SOURCE_PRIORITY = ("garmin", "strava")   # vorne = Hauptquelle
MAX_START_DIFF_S = 300
MAX_DURATION_DIFF = 0.15                  # relativ
MIN_DURATION_TOLERANCE_S = 180

Activity = Mapping[str, Any]


def _ts(value: str) -> float:
    return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def _priority(source: str) -> int:
    return SOURCE_PRIORITY.index(source) if source in SOURCE_PRIORITY else len(SOURCE_PRIORITY)


def _sports_match(a: str, b: str) -> bool:
    return a == b or sports.OTHER in (a, b) or (a in sports.RUN and b in sports.RUN)


def _durations_match(a: Activity, b: Activity) -> bool:
    da, db = a.get("duration_s"), b.get("duration_s")
    if not da or not db:
        return True
    tolerance = max(MIN_DURATION_TOLERANCE_S, MAX_DURATION_DIFF * max(da, db))
    return abs(da - db) <= tolerance


def is_duplicate(a: Activity, b: Activity) -> bool:
    if a["source"] == b["source"]:
        return False
    if abs(_ts(a["start_time"]) - _ts(b["start_time"])) > MAX_START_DIFF_S:
        return False
    return _sports_match(a["sport"], b["sport"]) and _durations_match(a, b)


def _contains(brick: Activity, part: Activity) -> bool:
    if not brick.get("duration_s"):
        return False
    start = _ts(brick["start_time"])
    return start <= _ts(part["start_time"]) < start + brick["duration_s"]


def find_merges(activities: Sequence[Activity]) -> list[tuple[int, int]]:
    """Gibt Paare (dublette_id, haupt_id) zurueck. Erwartet nur noch nicht zusammengefuehrte Aktivitaeten.

    1. Gleiche Einheit aus zwei Quellen: die Quelle mit hoeherer Prioritaet bleibt.
    2. Koppel-/Multisport-Container, deren Teilsportarten einzeln vorliegen: der Container
       wird in die erste Teilaktivitaet gefuehrt, damit Umfang je Sportart nicht doppelt zaehlt.
    """
    items = sorted(activities, key=lambda a: _ts(a["start_time"]))
    merged: dict[int, int] = {}

    for i, a in enumerate(items):
        if a["id"] in merged:
            continue
        for b in items[i + 1:]:
            if _ts(b["start_time"]) - _ts(a["start_time"]) > MAX_START_DIFF_S:
                break
            if b["id"] in merged or not is_duplicate(a, b):
                continue
            keep, drop = sorted((a, b), key=lambda x: _priority(x["source"]))
            merged[drop["id"]] = keep["id"]
            if drop is a:
                break

    for brick in items:
        if brick["sport"] != sports.BRICK or brick["id"] in merged:
            continue
        parts = [p for p in items if p is not brick and p["id"] not in merged
                 and p["sport"] != sports.BRICK and _contains(brick, p)]
        if parts:
            merged[brick["id"]] = parts[0]["id"]

    return sorted(merged.items())
