---
name: source-strava
description: Funktionsweise des Strava-Imports in Vitalog (OAuth-Token, Paging, Sportarten-Mapping, inkrementeller Sync). Lesen, bevor der Strava-Import geaendert oder eine neue Quelle nach gleichem Muster gebaut wird.
---

# Strava-Import

## Zweck

Holt Aktivitaeten ueber die offizielle Strava-API v3 und speichert sie als `activity` mit `source = 'strava'`.

## Einrichtung

1. Unter https://www.strava.com/settings/api eine App anlegen.
2. Einmalig einen Refresh-Token mit Scope `activity:read_all` holen (OAuth-Flow im Browser).
3. `STRAVA_CLIENT_ID`, `STRAVA_CLIENT_SECRET`, `STRAVA_REFRESH_TOKEN` in `.env` eintragen.

## Funktionsweise

- `access_token()` nimmt einen gueltigen Token aus `oauth_token` oder erneuert ihn ueber `/oauth/token`. Strava kann den Refresh-Token dabei austauschen, darum wird der neue in der Datenbank gespeichert. `STRAVA_REFRESH_TOKEN` wird nur beim allerersten Mal genutzt.
- `fetch_activities()` liest `/athlete/activities` seitenweise (200 je Seite).
- `normalize()` bildet Strava-Felder auf Vitalog ab: `moving_time` als Dauer, `sport_type` ueber `SPORT_MAP`.
- `sync()` ist inkrementell: ohne `--since` ab der letzten Strava-Aktivitaet minus 1 Tag. Upsert ueber `(user_id, source, external_id)`, also ohne Dubletten.

## Dateien

- `vitalog/sources/strava.py`
- `vitalog/sources/http.py`: `request_json`, im Test austauschbar
- `vitalog/sources/commands.py`: CLI `sync`, Register `SOURCES`

## CLI

```bash
python -m vitalog sync strava              # inkrementell
python -m vitalog sync strava --since 2026-01-01
```

## Erweiterungspunkte

- Weitere Strava-Typen: Eintrag in `SPORT_MAP` (Ziele in `vitalog/core/sports.py`).
- Neue Quelle nach gleichem Muster: Modul in `vitalog/sources/` mit `sync(conn, since=None, http=...)`, in `SOURCES` eintragen, Skill `source-<name>` schreiben.
- Rate-Limit: Strava erlaubt 100 Anfragen je 15 Minuten. Fuer grosse Erstimporte `--since` verwenden.

## Tests

`tests/test_strava.py` mit `FakeHttp`, ohne Netzwerk.
