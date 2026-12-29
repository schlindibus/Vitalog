"""Strava-Import ueber die offizielle API v3 (Skill source-strava)."""

from __future__ import annotations

import sqlite3
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Iterator

from .. import config
from ..core import sports
from ..db import repository as repo
from .http import HttpFunc, request_json

SOURCE = "strava"
TOKEN_URL = "https://www.strava.com/oauth/token"
API = "https://www.strava.com/api/v3"
PAGE_SIZE = 200

SPORT_MAP = {
    "Run": sports.RUN_ROAD,
    "VirtualRun": sports.RUN_ROAD,
    "TrailRun": sports.RUN_TRAIL,
    "Ride": sports.BIKE,
    "VirtualRide": sports.BIKE,
    "GravelRide": sports.BIKE,
    "MountainBikeRide": sports.BIKE,
    "EBikeRide": sports.BIKE,
    "Swim": sports.SWIM,
    "WeightTraining": sports.GYM,
    "Workout": sports.GYM,
    "Crossfit": sports.GYM,
    "Yoga": sports.GYM,
    "Pilates": sports.GYM,
}


def map_sport(strava_type: str | None) -> str:
    return SPORT_MAP.get(strava_type or "", sports.OTHER)


def normalize(item: dict[str, Any]) -> dict[str, Any]:
    """Strava-Aktivitaet -> Vitalog-Aktivitaet."""
    return {
        "external_id": str(item["id"]),
        "sport": map_sport(item.get("sport_type") or item.get("type")),
        "name": item.get("name"),
        "start_time": item["start_date"],
        "duration_s": item.get("moving_time") or item.get("elapsed_time"),
        "distance_m": item.get("distance"),
        "elevation_m": item.get("total_elevation_gain"),
        "avg_hr": item.get("average_heartrate"),
        "max_hr": item.get("max_heartrate"),
        "raw": item,
    }


def access_token(conn: sqlite3.Connection, *, http: HttpFunc = request_json,
                 user_id: int = config.DEFAULT_USER_ID, now: float | None = None) -> str:
    """Gibt einen gueltigen Access-Token zurueck und erneuert ihn bei Bedarf.

    Der erste Refresh-Token kommt aus STRAVA_REFRESH_TOKEN, danach aus der Datenbank,
    weil Strava ihn beim Erneuern austauschen kann.
    """
    now = time.time() if now is None else now
    stored = repo.get_token(conn, SOURCE, user_id=user_id)
    if stored and stored["access_token"] and (stored["expires_at"] or 0) > now + 60:
        return stored["access_token"]
    refresh = stored["refresh_token"] if stored else config.require("STRAVA_REFRESH_TOKEN")
    result = http("POST", TOKEN_URL, data={
        "client_id": config.require("STRAVA_CLIENT_ID"),
        "client_secret": config.require("STRAVA_CLIENT_SECRET"),
        "grant_type": "refresh_token",
        "refresh_token": refresh,
    })
    repo.save_token(conn, SOURCE, access_token=result["access_token"],
                    refresh_token=result.get("refresh_token", refresh),
                    expires_at=result.get("expires_at"), user_id=user_id)
    return result["access_token"]


def fetch_activities(token: str, after: int | None, *, http: HttpFunc = request_json) -> Iterator[dict]:
    page = 1
    while True:
        params = {"page": page, "per_page": PAGE_SIZE}
        if after is not None:
            params["after"] = after
        items = http("GET", f"{API}/athlete/activities", params=params,
                     headers={"Authorization": f"Bearer {token}"})
        if not items:
            return
        yield from items
        if len(items) < PAGE_SIZE:
            return
        page += 1


def _parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def sync(conn: sqlite3.Connection, *, since: str | None = None, http: HttpFunc = request_json,
         user_id: int = config.DEFAULT_USER_ID) -> int:
    """Holt Aktivitaeten ab `since` (ISO-Datum) oder ab der letzten bekannten minus 1 Tag."""
    if since:
        after_dt = _parse_iso(since if "T" in since else f"{since}T00:00:00Z")
    else:
        last = repo.latest_start(conn, SOURCE, user_id=user_id)
        after_dt = _parse_iso(last) - timedelta(days=1) if last else None
    after = int(after_dt.replace(tzinfo=after_dt.tzinfo or timezone.utc).timestamp()) if after_dt else None
    token = access_token(conn, http=http, user_id=user_id)
    activities = (normalize(item) for item in fetch_activities(token, after, http=http))
    return repo.upsert_many_activities(conn, activities, source=SOURCE, user_id=user_id)
