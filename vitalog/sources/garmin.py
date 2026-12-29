"""Garmin-Import ueber die inoffizielle Bibliothek garminconnect (Skill source-garmin).

Nur fuer den eigenen Account gedacht. Fuer mehrere Nutzer braucht es die offizielle Garmin-Health-API.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime, timedelta
from typing import Any, Protocol

from .. import config
from ..core import sports
from ..db import repository as repo

SOURCE = "garmin"
DEFAULT_DAYS = 30
TOKEN_DIR = "~/.vitalog/garmin"

SPORT_MAP = {
    "running": sports.RUN_ROAD,
    "street_running": sports.RUN_ROAD,
    "track_running": sports.RUN_ROAD,
    "treadmill_running": sports.RUN_ROAD,
    "virtual_run": sports.RUN_ROAD,
    "trail_running": sports.RUN_TRAIL,
    "ultra_run": sports.RUN_TRAIL,
    "cycling": sports.BIKE,
    "road_biking": sports.BIKE,
    "gravel_cycling": sports.BIKE,
    "mountain_biking": sports.BIKE,
    "indoor_cycling": sports.BIKE,
    "virtual_ride": sports.BIKE,
    "lap_swimming": sports.SWIM,
    "open_water_swimming": sports.SWIM,
    "swimming": sports.SWIM,
    "multi_sport": sports.BRICK,
    "triathlon": sports.BRICK,
    "strength_training": sports.GYM,
    "indoor_cardio": sports.GYM,
    "hiit": sports.GYM,
    "yoga": sports.GYM,
    "pilates": sports.GYM,
    "mobility": sports.GYM,
}


class GarminClient(Protocol):
    def get_stats(self, cdate: str) -> dict: ...
    def get_sleep_data(self, cdate: str) -> dict: ...
    def get_hrv_data(self, cdate: str) -> dict | None: ...
    def get_activities_by_date(self, startdate: str, enddate: str) -> list[dict]: ...


def login() -> GarminClient:
    """Meldet sich an. Tokens werden unter TOKEN_DIR zwischengespeichert, das Passwort nur beim ersten Mal gebraucht."""
    try:
        from garminconnect import Garmin
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError("Fuer Garmin: pip install 'vitalog[garmin]'") from exc
    token_dir = os.path.expanduser(config.get("GARMIN_TOKEN_DIR", TOKEN_DIR))
    try:
        client = Garmin()
        client.login(token_dir)
    except Exception:
        client = Garmin(config.require("GARMIN_EMAIL"), config.require("GARMIN_PASSWORD"))
        client.login()
        os.makedirs(token_dir, exist_ok=True)
        client.garth.dump(token_dir)
    return client


def map_sport(type_key: str | None) -> str:
    return SPORT_MAP.get(type_key or "", sports.OTHER)


def _dig(data: Any, *keys: str) -> Any:
    for key in keys:
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def normalize_day(day: str, stats: dict | None, sleep: dict | None, hrv: dict | None) -> dict[str, Any]:
    return {
        "date": day,
        "resting_hr": _dig(stats, "restingHeartRate"),
        "steps": _dig(stats, "totalSteps"),
        "body_battery_max": _dig(stats, "bodyBatteryHighestValue"),
        "body_battery_min": _dig(stats, "bodyBatteryLowestValue"),
        "sleep_s": _dig(sleep, "dailySleepDTO", "sleepTimeSeconds"),
        "sleep_score": _dig(sleep, "dailySleepDTO", "sleepScores", "overall", "value"),
        "hrv_ms": _dig(hrv, "hrvSummary", "lastNightAvg"),
    }


def normalize_activity(item: dict[str, Any]) -> dict[str, Any]:
    start = item.get("startTimeGMT", "")
    start_iso = start.replace(" ", "T") + ("Z" if start and not start.endswith("Z") else "")
    duration = item.get("movingDuration") or item.get("duration")
    return {
        "external_id": str(item["activityId"]),
        "sport": map_sport(_dig(item, "activityType", "typeKey")),
        "name": item.get("activityName"),
        "start_time": start_iso,
        "duration_s": int(duration) if duration else None,
        "distance_m": item.get("distance"),
        "elevation_m": item.get("elevationGain"),
        "avg_hr": item.get("averageHR"),
        "max_hr": item.get("maxHR"),
        "raw": item,
    }


def _days(start: date, end: date):
    current = start
    while current <= end:
        yield current
        current += timedelta(days=1)


def _start_date(conn: sqlite3.Connection, since: str | None, user_id: int, today: date) -> date:
    if since:
        return date.fromisoformat(since[:10])
    row = conn.execute("SELECT MAX(date) FROM daily_health WHERE user_id = ? AND source = ?",
                       (user_id, SOURCE)).fetchone()
    if row[0]:
        return date.fromisoformat(row[0]) - timedelta(days=2)  # letzte Tage nachladen, Werte kommen verzoegert
    return today - timedelta(days=DEFAULT_DAYS)


def sync(conn: sqlite3.Connection, *, since: str | None = None, client: GarminClient | None = None,
         user_id: int = config.DEFAULT_USER_ID, today: date | None = None) -> dict[str, int]:
    """Importiert Tagesdaten und Aktivitaeten von `since` (oder inkrementell) bis heute."""
    today = today or datetime.now().date()
    start = _start_date(conn, since, user_id, today)
    client = client or login()

    days = 0
    for day in _days(start, today):
        key = day.isoformat()
        values = normalize_day(key, client.get_stats(key), client.get_sleep_data(key), client.get_hrv_data(key))
        repo.upsert_daily_health(conn, values, source=SOURCE, user_id=user_id)
        days += 1

    items = client.get_activities_by_date(start.isoformat(), today.isoformat()) or []
    activities = repo.upsert_many_activities(conn, (normalize_activity(i) for i in items),
                                             source=SOURCE, user_id=user_id)
    return {"tage": days, "aktivitaeten": activities}
