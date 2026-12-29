# Vitalog

Zieht Gesundheitsdaten von Garmin, synchronisiert Aktivitaeten von Strava, verwaltet Trainingsplaene und wertet absolvierte Einheiten aus. Ausgelegt auf Triathlon, Laufen (Strasse und Trail) und Gym als Verletzungspraevention.

Python 3.11+ und SQLite, nur Standardbibliothek. Garmin braucht optional `garminconnect`. Ein Web-Frontend (zum Beispiel Vite) folgt spaeter ueber eine API-Schicht; `vitalog report --json` liefert schon das Datenformat.

## Installation

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e '.[garmin]'
cp .env.example .env      # Zugangsdaten, VITALOG_MAX_HR, VITALOG_TZ eintragen
vitalog init-db
```

## Nutzung

```bash
vitalog sync all                         # Garmin und Strava importieren, Dubletten zusammenfuehren
vitalog sync strava --since 2026-01-01
vitalog plan import examples/plan.json   # Plan anlegen
vitalog plan add 1 2026-01-12 gym --duration-min 30 --focus prevention
vitalog plan week
vitalog match                            # Soll/Ist der Woche
vitalog report                           # Wochenreport mit Hinweisen
vitalog report --json
```

Statt `vitalog` geht auch `python -m vitalog`.

## Weboberflaeche

```bash
vitalog serve                            # API auf http://127.0.0.1:8000
cd web && npm install && npm run dev     # Oberflaeche auf http://localhost:5173
```

Mit `npm run build` liefert `vitalog serve` die Oberflaeche selbst aus. Vite + TypeScript ohne Framework, Ansichten Woche, Plan, Aktivitaeten, Erholung.

## Aufbau

```
vitalog/
  core/         reine Logik: sports, dedup, matching, analysis, timeutil
  db/           SQLite: Verbindung, Migrationen, Repository
  sources/      Importe: strava, garmin, CLI sync
  planning/     Plaene: Validierung, Speicherung, CLI plan
  dedup.py      Zusammenfuehrung anwenden
  matching.py   Soll/Ist anwenden
  report.py     Wochenreport
  api/          HTTP-API (vitalog serve)
  cli.py        Einstieg, registriert die Befehle
web/            Vite + TypeScript Frontend
tests/          unittest, ohne echte API-Zugriffe
examples/       Beispielplan
.claude/skills/ Funktionsweise je Feature
docs/PLAN.md    Umsetzungsplan
```

## Features und Skills

| Feature | Skill |
|---------|-------|
| Konventionen fuer neue Features | `add-feature` |
| Datenbank und Migrationen | `database` |
| Strava-Import | `source-strava` |
| Garmin-Import | `source-garmin` |
| Dubletten | `dedup` |
| Trainingsplan | `planning` |
| Soll/Ist | `matching` |
| Analyse und Report | `analysis` |
| HTTP-API | `api` |
| Weboberflaeche | `frontend` |

Die Skills liegen unter `.claude/skills/<name>/SKILL.md` und beschreiben Funktionsweise, Dateien, Datenmodell und Erweiterungspunkte.

## Tests

```bash
python -m unittest discover -s tests
```

## Mitwirken

Neue Features folgen dem Skill `add-feature`. Pro Arbeitspaket ein Commit, Code, Tests und Skill im selben Commit.
