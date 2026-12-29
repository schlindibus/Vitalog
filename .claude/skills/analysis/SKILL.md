---
name: analysis
description: Auswertung und Wochenreport in Vitalog (Umfang je Sportart, Belastung mit Pulszonen, akut/chronisch, Erholung aus HRV/Ruhepuls/Schlaf, Warnsignale zur Verletzungspraevention, JSON fuer das Frontend). Lesen, bevor Kennzahlen, Schwellwerte oder Hinweise geaendert oder neue Auswertungen gebaut werden.
---

# Analyse und Report

## Zweck

Ein Wochenreport zeigt, was trainiert wurde, wie gut der Plan eingehalten wurde, wie hoch die Belastung ist und wie gut die Erholung ist. Die Hinweise zielen auf Verletzungspraevention.

## Funktionsweise

`report.build_report(conn, day)` sammelt die Daten der Woche (Montag bis Sonntag) plus 5 Wochen Historie und ruft die reine Logik in `core/analysis.py` auf. Das Ergebnis ist ein JSON-faehiges dict, das die spaetere API direkt ausliefern kann.

### Kennzahlen

- **Umfang** (`volume_by_sport`): Anzahl, Dauer, Distanz je Sportart, ohne Dubletten.
- **Belastung** (`load`): Minuten x Zonengewicht. Das Gewicht ergibt sich aus der durchschnittlichen HF in % von `VITALOG_MAX_HR`: unter 60 % = 1, 60 % = 2, 70 % = 3, 80 % = 4, ab 90 % = 5. Ohne Puls oder ohne `VITALOG_MAX_HR` gilt Gewicht 2. Das ist eine Vereinfachung des Edwards-TRIMP.
- **Akut/chronisch** (`acwr`): Summe der letzten 7 Tage geteilt durch das Wochenmittel der letzten 28 Tage.
- **Erholung** (`recovery`): 7-Tage-Mittel gegen die Basis aus den 28 Tagen davor, fuer HRV, Ruhepuls, Schlaf, Schlafscore, Body Battery. Eine Basis gibt es erst ab 14 Tagen Daten.
- **Plan**: Status je Einheit aus Skill `matching`, geplante gegen zugeordnete Dauer.

### Hinweise (`warnings`)

| Regel | Schwelle |
|-------|----------|
| Laufumfang und Gesamtumfang zur Vorwoche | mehr als 10 % (`VOLUME_JUMP`) |
| Akut/chronisch | ueber 1.5 (`ACWR_HIGH`) |
| HRV | unter 90 % der Basis (`HRV_DROP`) |
| Ruhepuls | mehr als 5 Schlaege ueber Basis |
| Schlaf | unter 6.5 h im Schnitt |
| HRV sinkt und Last steigt | beides gleichzeitig |
| Gym | keine Gym-Einheit in der Woche |

Die Schwellen sind Faustregeln, keine medizinische Bewertung.

## Dateien

- `vitalog/core/analysis.py`: reine Logik und Schwellwerte
- `vitalog/report.py`: `build_report`, `format_report`, CLI

## CLI

```bash
python -m vitalog report
python -m vitalog report --date 2026-01-08
python -m vitalog report --json
```

Konfiguration in `.env`: `VITALOG_MAX_HR`, `VITALOG_TZ`.

## Erweiterungspunkte

- Neue Kennzahl: Funktion in `core/analysis.py` (nur auf dicts), Test, dann in `build_report` aufnehmen und in `format_report` ausgeben.
- Neuer Hinweis: Regel in `warnings()` mit Konstante oben in der Datei.
- Genauere Belastung (z. B. Pulszonen-Streams, Pace, Leistung): in `load()` ersetzen. Die Schnittstelle bleibt gleich.
- Frontend: die API liefert `build_report(...)` als JSON aus.

## Tests

`tests/test_analysis.py`
