---
name: source-garmin
description: Funktionsweise des Garmin-Imports in Vitalog (Login und Token-Cache, Tagesdaten HRV/Ruhepuls/Schlaf/Body Battery, Aktivitaeten, Sportarten-Mapping). Lesen, bevor der Garmin-Import geaendert oder um neue Gesundheitswerte erweitert wird.
---

# Garmin-Import

## Zweck

Holt Tagesgesundheitsdaten (`daily_health`) und Aktivitaeten (`activity`, `source = 'garmin'`) aus Garmin Connect.

## Einrichtung

```bash
pip install -e '.[garmin]'
```

`GARMIN_EMAIL` und `GARMIN_PASSWORD` in `.env`. Nach dem ersten Login liegen Tokens unter `~/.vitalog/garmin` (anpassbar mit `GARMIN_TOKEN_DIR`), danach wird das Passwort nicht mehr gebraucht.

**Wichtig:** `garminconnect` ist inoffiziell und kann bei Aenderungen an Garmin brechen. Nur fuer den eigenen Account verwenden. Fuer mehrere Nutzer: offizielle Garmin-Health-API (Partnerfreigabe noetig) als neue Quelle bauen.

## Funktionsweise

- `login()` versucht zuerst die gespeicherten Tokens, sonst E-Mail und Passwort.
- Pro Tag: `get_stats`, `get_sleep_data`, `get_hrv_data` -> `normalize_day()` -> `upsert_daily_health`. Fehlende Werte (`None`) ueberschreiben vorhandene nicht.
- Aktivitaeten: `get_activities_by_date` -> `normalize_activity()`. `startTimeGMT` wird zu UTC-ISO, `movingDuration` hat Vorrang vor `duration`.
- Inkrementell: ohne `--since` ab dem letzten Tag minus 2 Tage (HRV und Schlaf kommen oft verzoegert), beim ersten Mal 30 Tage.

## Feldzuordnung

| Vitalog | Garmin |
|---------|--------|
| `resting_hr` | stats.restingHeartRate |
| `steps` | stats.totalSteps |
| `body_battery_max/min` | stats.bodyBatteryHighestValue / LowestValue |
| `sleep_s` | sleep.dailySleepDTO.sleepTimeSeconds |
| `sleep_score` | sleep.dailySleepDTO.sleepScores.overall.value |
| `hrv_ms` | hrv.hrvSummary.lastNightAvg |

## Dateien

- `vitalog/sources/garmin.py`
- Registrierung in `vitalog/sources/commands.py` (`SOURCES`)

## CLI

```bash
python -m vitalog sync garmin
python -m vitalog sync garmin --since 2026-01-01
python -m vitalog sync all
```

## Erweiterungspunkte

- Neuer Tageswert: Spalte per Migration (Skill `database`), in `HEALTH_FIELDS` und `normalize_day()` aufnehmen.
- Neue Garmin-Typen: `SPORT_MAP`.
- Multisport (Triathlon) wird als `brick` gespeichert. Je nach Konto und Version kann Garmin die Teilsportarten zusaetzlich einzeln liefern. Ueberlappungen behandelt die Zusammenfuehrung (Skill `dedup`).

## Tests

`tests/test_garmin.py` mit `FakeGarmin`, ohne Netzwerk und ohne `garminconnect`.
