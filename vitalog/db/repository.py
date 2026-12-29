"""Schreib- und Lesefunktionen. Importe nutzen nur diese Funktionen, kein SQL in den Quellen."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Iterable

from .. import config

ACTIVITY_FIELDS = (
    "sport", "name", "start_time", "duration_s", "distance_m",
    "elevation_m", "avg_hr", "max_hr",
)
HEALTH_FIELDS = (
    "resting_hr", "hrv_ms", "sleep_s", "sleep_score",
    "body_battery_max", "body_battery_min", "steps",
)


def upsert_activity(conn: sqlite3.Connection, activity: dict[str, Any], *, source: str,
                    user_id: int = config.DEFAULT_USER_ID) -> int:
    """Fuegt eine Aktivitaet ein oder aktualisiert sie (Schluessel: user_id, source, external_id)."""
    values = {field: activity.get(field) for field in ACTIVITY_FIELDS}
    raw = activity.get("raw")
    params = {
        **values,
        "user_id": user_id,
        "source": source,
        "external_id": str(activity["external_id"]),
        "raw_json": json.dumps(raw) if raw is not None else None,
    }
    updates = ", ".join(f"{f} = excluded.{f}" for f in (*ACTIVITY_FIELDS, "raw_json"))
    with conn:
        conn.execute(
            f"""
            INSERT INTO activity (user_id, source, external_id, {', '.join(ACTIVITY_FIELDS)}, raw_json)
            VALUES (:user_id, :source, :external_id, {', '.join(':' + f for f in ACTIVITY_FIELDS)}, :raw_json)
            ON CONFLICT (user_id, source, external_id) DO UPDATE SET {updates},
                updated_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
            """,
            params,
        )
    row = conn.execute(
        "SELECT id FROM activity WHERE user_id = ? AND source = ? AND external_id = ?",
        (user_id, source, params["external_id"]),
    ).fetchone()
    return row["id"]


def upsert_daily_health(conn: sqlite3.Connection, day: dict[str, Any], *, source: str = "garmin",
                        user_id: int = config.DEFAULT_USER_ID) -> None:
    """Speichert die Tageswerte eines Datums. Fehlende Werte (None) ueberschreiben vorhandene nicht."""
    params = {f: day.get(f) for f in HEALTH_FIELDS}
    params.update(user_id=user_id, date=day["date"], source=source)
    updates = ", ".join(f"{f} = COALESCE(excluded.{f}, daily_health.{f})" for f in HEALTH_FIELDS)
    with conn:
        conn.execute(
            f"""
            INSERT INTO daily_health (user_id, date, source, {', '.join(HEALTH_FIELDS)})
            VALUES (:user_id, :date, :source, {', '.join(':' + f for f in HEALTH_FIELDS)})
            ON CONFLICT (user_id, date) DO UPDATE SET {updates}
            """,
            params,
        )


def list_activities(conn: sqlite3.Connection, *, user_id: int = config.DEFAULT_USER_ID,
                    start: str | None = None, end: str | None = None,
                    include_merged: bool = False) -> list[sqlite3.Row]:
    """Aktivitaeten im Zeitraum [start, end) (ISO-Datum oder -Zeit), standardmaessig ohne Dubletten."""
    sql = "SELECT * FROM activity WHERE user_id = ?"
    args: list[Any] = [user_id]
    if not include_merged:
        sql += " AND merged_into IS NULL"
    if start:
        sql += " AND start_time >= ?"
        args.append(start)
    if end:
        sql += " AND start_time < ?"
        args.append(end)
    return conn.execute(sql + " ORDER BY start_time", args).fetchall()


def list_daily_health(conn: sqlite3.Connection, *, user_id: int = config.DEFAULT_USER_ID,
                      start: str | None = None, end: str | None = None) -> list[sqlite3.Row]:
    sql = "SELECT * FROM daily_health WHERE user_id = ?"
    args: list[Any] = [user_id]
    if start:
        sql += " AND date >= ?"
        args.append(start)
    if end:
        sql += " AND date < ?"
        args.append(end)
    return conn.execute(sql + " ORDER BY date", args).fetchall()


def get_token(conn: sqlite3.Connection, provider: str, *,
              user_id: int = config.DEFAULT_USER_ID) -> sqlite3.Row | None:
    return conn.execute(
        "SELECT * FROM oauth_token WHERE user_id = ? AND provider = ?", (user_id, provider)
    ).fetchone()


def save_token(conn: sqlite3.Connection, provider: str, *, access_token: str | None,
               refresh_token: str, expires_at: int | None,
               user_id: int = config.DEFAULT_USER_ID) -> None:
    with conn:
        conn.execute(
            """
            INSERT INTO oauth_token (user_id, provider, access_token, refresh_token, expires_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT (user_id, provider) DO UPDATE SET access_token = excluded.access_token,
                refresh_token = excluded.refresh_token, expires_at = excluded.expires_at
            """,
            (user_id, provider, access_token, refresh_token, expires_at),
        )


def latest_start(conn: sqlite3.Connection, source: str, *,
                 user_id: int = config.DEFAULT_USER_ID) -> str | None:
    row = conn.execute(
        "SELECT MAX(start_time) FROM activity WHERE user_id = ? AND source = ?", (user_id, source)
    ).fetchone()
    return row[0]


def merge_activity(conn: sqlite3.Connection, duplicate_id: int, primary_id: int) -> None:
    """Markiert eine Dublette und uebernimmt fehlende Felder (z. B. Name) in die Hauptaktivitaet."""
    dup = conn.execute("SELECT * FROM activity WHERE id = ?", (duplicate_id,)).fetchone()
    fills = ", ".join(f"{f} = COALESCE({f}, :{f})" for f in ACTIVITY_FIELDS if f != "sport")
    with conn:
        conn.execute(f"UPDATE activity SET {fills} WHERE id = :id",
                     {**{f: dup[f] for f in ACTIVITY_FIELDS}, "id": primary_id})
        conn.execute("UPDATE activity SET merged_into = ? WHERE id = ?", (primary_id, duplicate_id))


def upsert_many_activities(conn: sqlite3.Connection, activities: Iterable[dict[str, Any]], *,
                           source: str, user_id: int = config.DEFAULT_USER_ID) -> int:
    count = 0
    for activity in activities:
        upsert_activity(conn, activity, source=source, user_id=user_id)
        count += 1
    return count
