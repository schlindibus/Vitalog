---
name: database
description: SQLite-Schema, Migrationen und Repository-Funktionen von Vitalog. Lesen, bevor Tabellen, Spalten oder Datenbankzugriffe geaendert oder hinzugefuegt werden.
---

# Datenbank

## Zweck

Eine SQLite-Datei (`VITALOG_DB`, Standard `vitalog.db`) haelt alle Daten. Das Schema wird ueber nummerierte Migrationen aufgebaut.

## Funktionsweise

- `vitalog.db.connect(path)` oeffnet die Datenbank, aktiviert Fremdschluessel, setzt `sqlite3.Row` und wendet fehlende Migrationen an.
- `schema_version` speichert die angewendeten Versionen. `migrate()` laeuft jede Migration einmal, in einer Transaktion.
- Quellen und Features schreiben ueber `vitalog/db/repository.py`, nicht mit eigenem SQL.

## Dateien

- `vitalog/db/connection.py`: `connect`, `migrate`, `current_version`
- `vitalog/db/migrations.py`: Liste `MIGRATIONS`
- `vitalog/db/repository.py`: `upsert_activity`, `upsert_daily_health`, `list_activities`, `list_daily_health`
- `vitalog/db/commands.py`: CLI `init-db`

## CLI

`python -m vitalog init-db [--db pfad]`

## Datenmodell

| Tabelle | Schluessel | Inhalt |
|---------|-----------|--------|
| `user` | `id` | Nutzer, `1` = Standardnutzer |
| `activity` | `id`, eindeutig `(user_id, source, external_id)` | Sportart, Start (UTC), Dauer s, Distanz m, Hoehenmeter, Puls, `merged_into` fuer Dubletten, `raw_json` |
| `daily_health` | `(user_id, date)` | Ruhepuls, HRV, Schlaf, Body Battery, Schritte |
| `oauth_token` | `(user_id, provider)` | Access- und Refresh-Token je Anbieter (Migration 2) |

Sportarten stehen in `vitalog/core/sports.py`.

## Regeln fuer Aenderungen

- Neue Migration **ans Ende** von `MIGRATIONS` haengen. Bestehende Eintraege nie aendern, sonst weichen vorhandene Datenbanken ab.
- Jede neue Tabelle bekommt `user_id INTEGER NOT NULL REFERENCES user(id)`. Der Test `test_every_table_has_user_id` prueft das.
- Spalten mit SI-Einheiten: Sekunden, Meter. Zeiten als UTC-ISO-Text.
- Neue Lese-/Schreibfunktionen in `repository.py`, mit Test in `tests/test_db.py`.

## Erweiterungspunkte

- Neue Tageswerte: Spalte per Migration ergaenzen und in `HEALTH_FIELDS` aufnehmen.
- Neue Aktivitaetsfelder: Migration und `ACTIVITY_FIELDS`.

## Tests

`tests/test_db.py`, Hilfsfunktion `tests/helpers.memory_db()` fuer eine In-Memory-Datenbank.
