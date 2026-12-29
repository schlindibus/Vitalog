"""Auswertung (reine Logik, Skill analysis): Umfang, Belastung, Erholung, Warnsignale.

Alle Funktionen arbeiten auf Listen von dicts. Aktivitaeten brauchen ein Feld `day`
(lokales Datum), Gesundheitswerte das Feld `date`.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from statistics import mean
from typing import Any, Iterable, Mapping, Sequence

from . import sports

# Herzfrequenz-Zonen in % der maximalen HF -> Gewicht (vereinfachter Edwards-TRIMP)
HR_ZONES = ((0.9, 5), (0.8, 4), (0.7, 3), (0.6, 2), (0.0, 1))
DEFAULT_WEIGHT = 2                 # ohne Pulsdaten: moderat
VOLUME_JUMP = 0.10                 # Faustregel: hoechstens ca. 10 % mehr Umfang pro Woche
ACWR_HIGH = 1.5                    # akute zu chronischer Belastung
ACWR_LOW = 0.8
HRV_DROP = 0.90                    # 7-Tage-Mittel unter 90 % der Basis
RHR_RISE_BPM = 5
SLEEP_LOW_S = 6.5 * 3600
MIN_BASELINE_DAYS = 14

Row = Mapping[str, Any]


def _d(value: str) -> date:
    return date.fromisoformat(value)


def week_start(day: str) -> str:
    d = _d(day)
    return (d - timedelta(days=d.weekday())).isoformat()


def load(activity: Row, max_hr: float | None) -> float:
    """Belastungspunkte = Minuten x Zonengewicht aus durchschnittlicher HF."""
    minutes = (activity.get("duration_s") or 0) / 60
    avg = activity.get("avg_hr")
    weight = DEFAULT_WEIGHT
    if avg and max_hr:
        share = avg / max_hr
        weight = next(w for threshold, w in HR_ZONES if share >= threshold)
    return round(minutes * weight, 1)


def volume_by_sport(activities: Iterable[Row]) -> dict[str, dict[str, float]]:
    totals: dict[str, dict[str, float]] = defaultdict(lambda: {"count": 0, "duration_s": 0, "distance_m": 0.0})
    for a in activities:
        t = totals[a["sport"]]
        t["count"] += 1
        t["duration_s"] += a.get("duration_s") or 0
        t["distance_m"] += a.get("distance_m") or 0
    return dict(totals)


def daily_load(activities: Iterable[Row], max_hr: float | None) -> dict[str, float]:
    result: dict[str, float] = defaultdict(float)
    for a in activities:
        result[a["day"]] += load(a, max_hr)
    return dict(result)


def acwr(loads: Mapping[str, float], end_day: str) -> dict[str, float | None]:
    """Akute (7 Tage) zu chronischer (28 Tage, als Wochenmittel) Belastung bis einschliesslich end_day."""
    end = _d(end_day)

    def total(days: int) -> float:
        return sum(loads.get((end - timedelta(days=i)).isoformat(), 0.0) for i in range(days))

    acute = total(7)
    chronic = total(28) / 4
    return {"acute": round(acute, 1), "chronic": round(chronic, 1),
            "ratio": round(acute / chronic, 2) if chronic else None}


def recovery(health: Sequence[Row], end_day: str) -> dict[str, Any]:
    """7-Tage-Mittel gegen 28-Tage-Basis (die 28 Tage vor der aktuellen Woche) fuer HRV, Ruhepuls, Schlaf."""
    end = _d(end_day)
    recent_from = (end - timedelta(days=6)).isoformat()
    base_from = (end - timedelta(days=34)).isoformat()

    def values(field: str, start: str, stop: str) -> list[float]:
        return [h[field] for h in health if h.get(field) is not None and start <= h["date"] < stop]

    result: dict[str, Any] = {}
    stop = (end + timedelta(days=1)).isoformat()
    for field in ("hrv_ms", "resting_hr", "sleep_s", "sleep_score", "body_battery_max"):
        recent = values(field, recent_from, stop)
        base = values(field, base_from, recent_from)
        result[field] = {
            "recent": round(mean(recent), 1) if recent else None,
            "baseline": round(mean(base), 1) if len(base) >= MIN_BASELINE_DAYS else None,
        }
    return result


def warnings(*, this_week: Mapping[str, Mapping[str, float]], last_week: Mapping[str, Mapping[str, float]],
             ratio: float | None, rec: Mapping[str, Any], load_rising: bool) -> list[str]:
    """Hinweise zur Verletzungspraevention. Bewusst einfache, nachvollziehbare Regeln."""
    out: list[str] = []

    def jump(label: str, now: float, before: float) -> None:
        if before > 0 and now > before * (1 + VOLUME_JUMP):
            out.append(f"{label}: Umfang +{round((now / before - 1) * 100)} % zur Vorwoche (Faustregel: max. ca. 10 %)")

    run_now = sum(this_week.get(s, {}).get("duration_s", 0) for s in sports.RUN)
    run_before = sum(last_week.get(s, {}).get("duration_s", 0) for s in sports.RUN)
    jump("Laufen", run_now, run_before)
    jump("Gesamt", sum(v["duration_s"] for v in this_week.values()),
         sum(v["duration_s"] for v in last_week.values()))

    if ratio is not None and ratio > ACWR_HIGH:
        out.append(f"Belastungsverhaeltnis {ratio} ueber {ACWR_HIGH}: Last steigt schneller als die Gewoehnung")

    hrv, rhr, sleep = rec.get("hrv_ms", {}), rec.get("resting_hr", {}), rec.get("sleep_s", {})
    hrv_low = bool(hrv.get("recent") and hrv.get("baseline") and hrv["recent"] < hrv["baseline"] * HRV_DROP)
    if hrv_low:
        out.append(f"HRV {hrv['recent']} ms unter Basis {hrv['baseline']} ms")
    if rhr.get("recent") and rhr.get("baseline") and rhr["recent"] > rhr["baseline"] + RHR_RISE_BPM:
        out.append(f"Ruhepuls {rhr['recent']} ueber Basis {rhr['baseline']}")
    if sleep.get("recent") and sleep["recent"] < SLEEP_LOW_S:
        out.append(f"Schlaf im Schnitt {sleep['recent'] / 3600:.1f} h")
    if hrv_low and load_rising:
        out.append("HRV sinkt bei steigender Last: Erholung einplanen")

    if not this_week.get(sports.GYM, {}).get("count"):
        out.append("Keine Gym-Einheit diese Woche (Praevention)")
    return out
