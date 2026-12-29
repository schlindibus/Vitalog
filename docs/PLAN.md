# Vitalog: Umsetzungsplan

## Ziel

Garmin-Gesundheitsdaten ziehen, Strava-Aktivitaeten synchronisieren, Trainingsplaene erstellen und absolvierte Einheiten auswerten. Fuer Triathlon, Laufen (Strasse und Trail) und Gym als Verletzungspraevention. Zunaechst fuer einen Nutzer, spaeter fuer mehrere.

## Entscheidungen

- Python 3.11+, nur Standardbibliothek. Garmin ueber optionale Abhaengigkeit `garminconnect` (inoffizieller Zugang). Fuer mehrere Nutzer wird spaeter die offizielle Garmin-Health-API noetig (Partnerfreigabe).
- SQLite als Datenbank, `user_id` in jeder Tabelle.
- Frontend spaeter (zum Beispiel Vite) ueber eine API-Schicht (FastAPI), nicht Teil des Kerns.
- Funktionsweise jedes Features steht als Skill unter `.claude/skills/`, damit Mitwirkende im gleichen Aufbau erweitern koennen.

## Kernfunktionen

1. Garmin-Import: Schlaf, Ruhepuls, HRV, Body Battery, Schritte, Aktivitaeten
2. Strava-Sync: Aktivitaeten (Distanz, Zeit, Puls, Hoehenmeter)
3. Trainingsplan: Wochenplan mit Typ, Dauer, Intensitaet; Koppel- und Gym-Bausteine
4. Soll/Ist-Vergleich: absolvierte Einheit einer geplanten zuordnen
5. Analyse: Wochenumfang je Sportart, Gesamtbelastung, Erholungstrend, Warnsignale

Sportarten: Schwimmen, Rad, Lauf (Strasse), Lauf (Trail), Koppel, Gym.

## Arbeitspakete (je ein Commit, Doku im selben Commit)

| AP | Inhalt | Skill |
|----|--------|-------|
| 0 | Initiales Setup und Planung | add-feature |
| 1 | SQLite-Schema und Migrationen | database |
| 2 | Strava-Import (Token, Aktivitaeten, idempotent) | source-strava |
| 3 | Garmin-Import (Tagesdaten, Aktivitaeten) | source-garmin |
| 4 | Zusammenfuehrung Garmin/Strava (Dubletten) | dedup |
| 5 | Trainingsplan (Plaene, geplante Einheiten) | planning |
| 6 | Soll/Ist-Zuordnung | matching |
| 7 | Analyse und Report | analysis |

## Datenmodell (Start)

- `user`
- `activity`: Typ, Start (UTC), Dauer (s), Distanz (m), Puls, Hoehenmeter, Quelle, externe ID
- `daily_health`: Datum, HRV, Ruhepuls, Schlaf, Body Battery
- `plan`, `planned_session`
- `session_match`: verknuepft geplante und absolvierte Einheit

## Regeln

- Importe wiederholbar ohne Dubletten (externe ID je Quelle).
- Zeiten UTC/ISO, Distanz in Metern, Dauer in Sekunden.
- Keine Zugangsdaten im Repo, nur `.env`.
- Tests mit `unittest`, ohne echte API-Zugriffe.
- Commit-Format: `feat(bereich): Beschreibung`.

## Spaeter

Automatische Plangenerierung, Export des Plans auf die Garmin-Uhr, Verletzungslog, Schuhkilometer, Trail-Details, Web-Frontend, Mehrbenutzer mit offizieller Garmin-API.

## Offene Punkte

- Kommen Schwimmeinheiten von der Garmin-Uhr?
