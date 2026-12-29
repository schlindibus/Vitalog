"""Zeitzonen: Aktivitaeten sind in UTC gespeichert, Plaene in lokalen Kalendertagen."""

from __future__ import annotations

from datetime import date, datetime, timezone, tzinfo

from .. import config

DEFAULT_TZ = "Europe/Zurich"


def local_tz() -> tzinfo:
    try:
        from zoneinfo import ZoneInfo
        return ZoneInfo(config.get("VITALOG_TZ", DEFAULT_TZ))
    except Exception:
        return timezone.utc


def parse_utc(value: str) -> datetime:
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def local_date(value: str, tz: tzinfo | None = None) -> str:
    """UTC-ISO-Zeit -> lokales Datum (YYYY-MM-DD)."""
    return parse_utc(value).astimezone(tz or local_tz()).date().isoformat()


def utc_bounds(start: str, end: str, tz: tzinfo | None = None) -> tuple[str, str]:
    """Lokale Tage [start, end) -> UTC-ISO-Grenzen fuer Abfragen auf activity.start_time."""
    tz = tz or local_tz()

    def convert(day: str) -> str:
        local = datetime.combine(date.fromisoformat(day), datetime.min.time(), tz)
        return local.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return convert(start), convert(end)
