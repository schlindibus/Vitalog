---
name: matching
description: Soll/Ist-Zuordnung in Vitalog, also wie absolvierte Aktivitaeten geplanten Einheiten zugeordnet werden (Score, Koppel, manuelle Zuordnung, Status erledigt/teilweise/verpasst/offen, Zeitzonen). Lesen, bevor Matching-Regeln oder Status geaendert werden.
---

# Soll/Ist-Zuordnung

## Zweck

Jede geplante Einheit bekommt die passenden absolvierten Aktivitaeten, daraus folgt ein Status. Grundlage fuer den Report (Skill `analysis`).

## Funktionsweise

1. **Tage:** Aktivitaeten liegen in UTC, Plaene in lokalen Tagen. `core/timeutil.py` rechnet mit `VITALOG_TZ` (Standard `Europe/Zurich`) um. Ein Lauf um 00:30 Uhr Ortszeit zaehlt also zum richtigen Tag.
2. **Score** (`core/matching.score`): 0, wenn die Sportart nicht passt (`sports.is_compatible`). Sonst 1 minus die Abweichung von Ist zu Soll (Dauer, sonst Distanz). Gleiche Sportart gibt etwas mehr als verwandte (Strasse und Trail).
3. **Zuordnung pro Tag** (`match_day`): Greedy, beste Paare zuerst, jede Aktivitaet hoechstens einmal. Danach nimmt eine Koppeleinheit (`brick`) alle uebrigen Rad- und Laufaktivitaeten des Tages.
4. **Status** (`status`): `done` ab 80 % des Umfangs, `partial` darunter, `missed` ohne Zuordnung in der Vergangenheit, `open` heute und spaeter.
5. **Neuberechnung** (`run_matching`): Loescht automatische Zuordnungen im Zeitraum und berechnet sie neu. Manuelle Zuordnungen (`manual = 1`) bleiben und sind fuer die Automatik gesperrt.

## Datenmodell (Migration 4)

`session_match`: `user_id`, `planned_session_id`, `activity_id` (eindeutig), `score`, `manual`.

## Dateien

- `vitalog/core/matching.py`: reine Logik
- `vitalog/core/timeutil.py`: Zeitzonen
- `vitalog/matching.py`: `run_matching`, `link`, `unlink`, `compliance`, CLI

## CLI

```bash
python -m vitalog match                    # aktuelle Woche zuordnen und anzeigen
python -m vitalog match --date 2026-01-08
python -m vitalog match link 9 42          # Aktivitaet 42 fest der Einheit 9 zuordnen
python -m vitalog match unlink 42
```

## Erweiterungspunkte

- Schwelle fuer erledigt: `DONE_RATIO`. Mindestscore: `MIN_SCORE`.
- Intensitaet mitbewerten (z. B. Pulszone): in `score()` ergaenzen, Test dazu.
- Verschobene Einheiten (+-1 Tag): in `match()` ungenutzte Aktivitaeten mit Nachbartagen abgleichen.

## Tests

`tests/test_matching.py`
