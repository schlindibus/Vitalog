---
name: api
description: HTTP-API von Vitalog fuer das Frontend (Routen, JSON-Format, Fehler, vitalog serve, Auslieferung von web/dist). Lesen, bevor Endpunkte hinzugefuegt oder geaendert werden.
---

# API

## Zweck

Stellt die Funktionen von Vitalog als JSON ueber HTTP bereit, fuer das Vite-Frontend unter `web/`. Nur Standardbibliothek (`http.server`).

## Funktionsweise

- `vitalog/api/routes.py`: Routen mit `@route(METHOD, regex)`. `handle(conn, method, path, query, body)` gibt `(status, json)` zurueck und ist ohne Netzwerk testbar.
- `vitalog/api/server.py`: `ThreadingHTTPServer`. Pro Anfrage eine eigene SQLite-Verbindung. Pfade unter `/api/` gehen an `handle`, alles andere liefert das gebaute Frontend aus `web/dist` (Fallback `index.html`).
- Fehler: `PlanError`, `ValueError`, `KeyError` werden zu `400 {"error": "..."}`, unbekannte Pfade zu `404`.
- Standardmaessig nur auf `127.0.0.1`. Es gibt noch keine Anmeldung. Nicht ins Internet stellen, bevor es Authentifizierung gibt.

## Endpunkte

| Methode | Pfad | Inhalt |
|---------|------|--------|
| GET | `/api/meta` | Sportarten, Intensitaeten, Gym-Fokus |
| GET | `/api/report?date=YYYY-MM-DD` | Wochenreport (`build_report`, Skill `analysis`) |
| GET | `/api/plans` | Plaene |
| POST | `/api/plans` | Plan anlegen (JSON-Format wie `examples/plan.json`) |
| GET | `/api/sessions?start&end` | geplante Einheiten, lokale Tage `[start, end)` |
| POST | `/api/plans/{id}/sessions` | Einheit anlegen (`date`, `sport`, `duration_min`, `distance_km`, `intensity`, `focus`, `notes`) |
| DELETE | `/api/sessions/{id}` | Einheit loeschen |
| GET | `/api/activities?start&end` | Aktivitaeten ohne `raw_json`, mit lokalem `day`, neueste zuerst |
| GET | `/api/health?start&end` | Tagesgesundheit (Standard: 42 Tage) |

Ohne `start`/`end` gelten die letzten 28 Tage bis heute.

## CLI

```bash
python -m vitalog serve                 # http://127.0.0.1:8000
python -m vitalog serve --port 8080
```

Im Frontend-Entwicklungsmodus leitet Vite `/api` an Port 8000 weiter (Skill `frontend`).

## Erweiterungspunkte

- Neuer Endpunkt: Funktion mit `@route` in `routes.py`, Logik in bestehenden Modulen, Test in `tests/test_api.py`, Tabelle hier und Typ in `web/src/api.ts` ergaenzen.
- Neue Methode (z. B. PUT): `do_PUT` in `server.py` ergaenzen.
- Mehrere Nutzer: Nutzer aus einer Sitzung bestimmen und `user_id` an die Repository-Funktionen geben.

## Tests

`tests/test_api.py` (Routen direkt und ein echter HTTP-Roundtrip auf einem freien Port).
