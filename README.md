# Vitalog

Zieht Gesundheitsdaten von Garmin, synchronisiert Aktivitaeten von Strava, verwaltet Trainingsplaene und wertet absolvierte Einheiten aus. Ausgelegt auf Triathlon, Laufen (Strasse und Trail) und Gym als Verletzungspraevention.

## Stand

Python und SQLite, nur Standardbibliothek (Garmin braucht optional `garminconnect`). Ein Web-Frontend (zum Beispiel Vite) folgt spaeter ueber eine API-Schicht.

## Start

```bash
cp .env.example .env      # Werte eintragen
python -m vitalog --help
python -m unittest discover -s tests
```

## Aufbau

```
vitalog/
  core/       Datenmodell und Analyse (reine Logik)
  sources/    Importe: strava, garmin
  db/         SQLite-Schema und Migrationen
  planning/   Plaene und Einheiten
  cli.py      Befehle
tests/        unittest, ohne echte API-Zugriffe
.claude/skills/   Doku je Feature (auch fuer Mitwirkende)
```

## Mitwirken

Neue Features folgen dem Skill `add-feature` unter `.claude/skills/add-feature/SKILL.md`. Pro Arbeitspaket ein Commit, Doku im selben Commit.
