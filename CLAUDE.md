# Vitalog

Python-Projekt (3.11+, nur Standardbibliothek, ausser optionalem `garminconnect`) mit SQLite. Garmin-Gesundheitsdaten, Strava-Aktivitaeten, Trainingsplaene, Analyse. Sportarten: Schwimmen, Rad, Lauf (Strasse/Trail), Koppel, Gym.

## Regeln

- Jede Tabelle hat `user_id` (Standard `config.DEFAULT_USER_ID`), auch im Einzelnutzerbetrieb.
- Importe sind wiederholbar ohne Dubletten (externe ID je Quelle).
- Keine Zugangsdaten im Repo, nur `.env`.
- Tests mit `unittest` und Beispieldaten, keine echten API-Zugriffe.
- Ein Arbeitspaket = ein Commit, Format `feat(bereich): kurze Beschreibung`. Die Doku (Skill) kommt im selben Commit.
- Tests ausfuehren: `python -m unittest discover -s tests`.

## Skills

Die Funktionsweise jedes Features steht unter `.claude/skills/<name>/SKILL.md`. Vor Aenderungen an einem Feature den passenden Skill lesen und danach aktualisieren. Neue Features: Skill `add-feature`.
