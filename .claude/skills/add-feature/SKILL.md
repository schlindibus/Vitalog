---
name: add-feature
description: Konventionen, um in Vitalog ein neues Feature hinzuzufuegen (Modul, CLI-Befehl, Schema, Tests, Skill, Commit). Verwenden, bevor ein Feature gebaut oder erweitert wird.
---

# Neues Feature in Vitalog

Gehe in dieser Reihenfolge vor. Alles gehoert in einen Commit.

## 1. Einordnen

- Import aus einem externen Dienst: `vitalog/sources/<dienst>.py`
- Datenbank: Schema-Aenderung als neue Migration (Skill `database`)
- Plaene und Einheiten: `vitalog/planning/`
- Auswertung oder reine Logik: `vitalog/core/`

Logik und I/O trennen: Analyse- und Matching-Code arbeitet auf Daten, nicht auf der Datenbank oder dem Netzwerk.

## 2. Regeln einhalten

- Neue Tabellen haben `user_id INTEGER NOT NULL`.
- Importe sind idempotent: pro Quelle eine externe ID, `INSERT ... ON CONFLICT DO UPDATE`.
- Zeiten als UTC im ISO-Format (`2026-01-31T06:30:00Z`), Distanz in Metern, Dauer in Sekunden.
- Nur Standardbibliothek, ausser es gibt einen klaren Grund (dann optionale Abhaengigkeit in `pyproject.toml`).
- Zugangsdaten nur ueber `vitalog.config` aus `.env`.

## 3. CLI-Befehl

Das Modul bekommt `register(subparsers)`. Dort wird ein Unterbefehl angelegt und `set_defaults(handler=funktion)` gesetzt. Dann den Modulpfad in `COMMAND_MODULES` in `vitalog/cli.py` eintragen.

## 4. Tests

`tests/test_<feature>.py` mit `unittest`, In-Memory-SQLite (`:memory:`) und festen Beispieldaten. Keine echten API-Zugriffe: Netzwerkaufrufe ueber eine kleine, austauschbare Funktion kapseln und im Test ersetzen.

## 5. Skill schreiben oder aktualisieren

Unter `.claude/skills/<feature>/SKILL.md` mit Frontmatter (`name`, `description`) und diesen Abschnitten: Zweck, Funktionsweise, Dateien, CLI-Befehle, Datenmodell, Erweiterungspunkte, Tests.

## 6. Pruefen und committen

```bash
python -m unittest discover -s tests
git add -A && git commit -m "feat(<bereich>): <kurze Beschreibung>"
```
