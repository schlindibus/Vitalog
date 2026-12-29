---
name: planning
description: Trainingsplaene und geplante Einheiten in Vitalog (JSON-Format, Validierung, Intensitaeten, Gym-Fokus, Koppel, CLI plan). Lesen, bevor Planfunktionen geaendert oder erweitert werden, z. B. Vorlagen oder automatische Plangenerierung.
---

# Trainingsplan

## Zweck

Plaene mit Zeitraum und Ziel, darin geplante Einheiten je Tag. Grundlage fuer Soll/Ist (Skill `matching`) und Analyse.

## Funktionsweise

- `planning/model.py` prueft und normalisiert Eingaben (reine Logik). Eingabe in **Minuten und Kilometern**, gespeichert in Sekunden und Metern.
- `planning/store.py` speichert Plaene und Einheiten in einer Transaktion. Ein ungueltiger Plan wird gar nicht angelegt.
- Wochen laufen von Montag bis Sonntag.

## Werte

- `sport`: `swim`, `bike`, `run_road`, `run_trail`, `brick`, `gym`, `other` (`core/sports.py`)
- `intensity`: `recovery`, `easy`, `moderate`, `threshold`, `interval`, `race`
- `focus` (fuer Gym): `mobility`, `strength`, `prevention`, `core`
- Mindestens `duration_min` oder `distance_km`.
- `brick`: Koppeleinheit, Aufteilung in `notes`. Beim Matching passen Rad- und Laufaktivitaeten dazu.

## JSON-Format

Siehe `examples/plan.json`:

```json
{
  "name": "Basis Januar", "start_date": "2026-01-05", "end_date": "2026-01-11", "goal": "...",
  "sessions": [
    {"date": "2026-01-05", "sport": "gym", "duration_min": 30, "focus": "prevention", "notes": "..."}
  ]
}
```

## Datenmodell (Migration 3)

- `plan`: `id`, `user_id`, `name`, `start_date`, `end_date`, `goal`
- `planned_session`: `id`, `user_id`, `plan_id`, `date`, `sport`, `duration_s`, `distance_m`, `intensity`, `focus`, `notes`

## CLI

```bash
python -m vitalog plan import examples/plan.json
python -m vitalog plan add 1 2026-01-12 run_road --duration-min 40 --intensity easy
python -m vitalog plan add 1 2026-01-12 gym --duration-min 30 --focus prevention
python -m vitalog plan list
python -m vitalog plan week --date 2026-01-08
python -m vitalog plan delete 7
```

## Erweiterungspunkte

- Neue Intensitaet oder neuer Gym-Fokus: Tupel in `model.py`, Test ergaenzen.
- Vorlagen oder automatische Plangenerierung: neues Modul in `planning/`, das ein Plan-dict im JSON-Format erzeugt und `store.create_plan` nutzt. So bleibt die Validierung an einer Stelle.
- Detaillierte Workouts (Intervalle, Uebungen): eigene Tabelle per Migration, mit `planned_session_id`.

## Tests

`tests/test_planning.py`
