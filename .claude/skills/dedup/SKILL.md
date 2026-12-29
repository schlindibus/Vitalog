---
name: dedup
description: Zusammenfuehrung doppelter Aktivitaeten aus Garmin und Strava sowie von Multisport-Containern in Vitalog. Lesen, bevor Regeln fuer Dubletten, Quellenprioritaet oder neue Quellen angepasst werden.
---

# Zusammenfuehrung (Dubletten)

## Zweck

Dieselbe Einheit kommt oft von Garmin und Strava. Ohne Zusammenfuehrung zaehlt der Umfang doppelt und das Soll/Ist-Matching wird falsch.

## Funktionsweise

- Dubletten werden **nicht geloescht**. Sie bekommen `merged_into` = ID der Hauptaktivitaet. `list_activities()` blendet sie standardmaessig aus.
- Fehlende Felder der Hauptaktivitaet (z. B. der Strava-Name) werden aus der Dublette uebernommen.
- Laeuft automatisch nach jedem `vitalog sync` und manuell mit `vitalog dedup`. Wiederholbar.

### Regeln (`vitalog/core/dedup.py`)

Zwei Aktivitaeten sind dieselbe Einheit, wenn
1. die Quellen verschieden sind,
2. der Start hoechstens `MAX_START_DIFF_S` (300 s) auseinander liegt,
3. die Sportart passt (gleich, Lauf Strasse/Trail, oder eine Seite `other`),
4. die Dauer hoechstens 15 % (mindestens 180 s Toleranz) abweicht.

Es bleibt die Quelle, die in `SOURCE_PRIORITY` weiter vorne steht (`garmin` vor `strava`).

**Multisport:** Liegt eine `brick`-Aktivitaet vor und starten Teilaktivitaeten innerhalb ihrer Dauer, wird der Container in die erste Teilaktivitaet gefuehrt. So zaehlen Rad und Lauf je Sportart, nicht doppelt.

## Dateien

- `vitalog/core/dedup.py`: reine Logik `find_merges(activities) -> [(dublette, haupt)]`
- `vitalog/dedup.py`: `run_dedup(conn)` und CLI
- `vitalog/db/repository.py`: `merge_activity`

## CLI

`python -m vitalog dedup`

## Erweiterungspunkte

- Neue Quelle: Namen in `SOURCE_PRIORITY` an passender Stelle eintragen.
- Schwellwerte: Konstanten oben in `core/dedup.py`, Tests anpassen.
- Rueckgaengig machen: `UPDATE activity SET merged_into = NULL` und neu laufen lassen.

## Tests

`tests/test_dedup.py`
