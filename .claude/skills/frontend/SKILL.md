---
name: frontend
description: Web-Oberflaeche von Vitalog (Vite + TypeScript ohne Framework, Ansichten Woche/Plan/Aktivitaeten/Erholung, Router, API-Typen, DOM-Helfer, Styles, Hell/Dunkel). Lesen, bevor Ansichten geaendert oder neue hinzugefuegt werden.
---

# Frontend

## Zweck

Mobile-first Weboberflaeche fuer Vitalog unter `web/`. Vite mit TypeScript, **ohne Framework**. Spricht nur mit der API (Skill `api`).

## Start

```bash
python -m vitalog serve          # API auf Port 8000
cd web && npm install && npm run dev   # http://localhost:5173, /api wird an 8000 weitergeleitet
```

Produktiv: `npm run build` erzeugt `web/dist`, das `vitalog serve` direkt ausliefert (dann nur Port 8000 noetig).

## Aufbau

```
web/
  index.html          laedt src/style.css und src/main.ts
  vite.config.ts      Proxy /api -> 127.0.0.1:8000
  src/main.ts         Hash-Router (#/woche, #/plan, #/aktivitaeten, #/erholung) und Navigation unten
  src/api.ts          Typen der API-Antworten und Aufrufe (api.report, api.addSession, ...)
  src/dom.ts          h(tag, attrs, ...children) und svg(): baut DOM, Text immer als Text (kein innerHTML)
  src/format.ts       Labels, Icons, Datum, Dauer, Distanz
  src/style.css       Variablen fuer Hell/Dunkel (prefers-color-scheme), Komponenten-Klassen
  src/views/*.ts      je Ansicht eine Funktion view(root): Promise<void>
```

## Ansichten

- **Woche** (`views/week.ts`): Wochenstreifen mit Status je Tag (Tag antippen filtert die Liste), Kennzahlen (Plan erfuellt, Belastung, HRV, Schlaf), Hinweise, Einheiten mit Soll/Ist, Umfang je Sportart. Daten: `/api/report`.
- **Plan** (`views/plan.ts`): Einheiten der Woche mit Loeschen, Formular fuer neue Einheit (Gym-Fokus nur bei Gym), neuen Plan anlegen. Ohne Plan erscheint zuerst das Plan-Formular.
- **Aktivitaeten** (`views/activities.ts`): letzte 28 Tage nach Tag gruppiert.
- **Erholung** (`views/recovery.ts`): Verlauf ueber 6 Wochen als SVG-Linie fuer HRV, Ruhepuls, Schlaf, Body Battery, 7-Tage-Mittel gegen Basis (gruen = besser, rot = schlechter).

## Regeln

- Inhalte nur ueber `h()`/`textContent` einfuegen, nie `innerHTML` (Namen aus Strava sind fremde Daten).
- Farben nur ueber CSS-Variablen in `style.css`, damit der Dunkelmodus stimmt. Status-Farben: `--done`, `--partial`, `--missed`, `--open` (+ `-bg`).
- Tippflaechen mindestens 44 px. Formulare zeigen Fehler in `.form-error` mit `aria-live`.
- Fehler der API (`ApiError`) zeigen die Meldung des Servers; ist die API nicht erreichbar, zeigt `main.ts` einen Hinweis.

## Neue Ansicht

1. `src/views/<name>.ts` mit `export async function <name>View(root: HTMLElement)`.
2. In `VIEWS` in `src/main.ts` eintragen (Pfad, Label, Icon). Mehr als 5 Eintraege passen nicht in die untere Leiste.
3. Neue Endpunkte: zuerst in der API (Skill `api`), dann Typ und Aufruf in `src/api.ts`.
4. `npm run typecheck`, dann im Browser hell und dunkel pruefen.

## Tests

`npm run typecheck`. Die API ist in `tests/test_api.py` getestet. Fuer Sichtpruefungen eignet sich Playwright gegen `vitalog serve` mit einer Testdatenbank.
