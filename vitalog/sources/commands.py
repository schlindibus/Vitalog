"""CLI: vitalog sync <quelle>. Neue Quellen tragen sich in SOURCES ein."""

from __future__ import annotations

import importlib

from ..db import connect

# Name -> Modul mit sync(conn, since=...) -> Anzahl
SOURCES = {
    "garmin": "vitalog.sources.garmin",
    "strava": "vitalog.sources.strava",
}


def register(subparsers) -> None:
    parser = subparsers.add_parser("sync", help="Daten aus einer Quelle importieren")
    parser.add_argument("source", choices=[*SOURCES, "all"], help="Quelle")
    parser.add_argument("--since", help="ab Datum (YYYY-MM-DD), sonst inkrementell")
    parser.add_argument("--db", help="Pfad zur Datenbank")
    parser.set_defaults(handler=run)


def run(args) -> int:
    conn = connect(args.db)
    names = list(SOURCES) if args.source == "all" else [args.source]
    for name in names:
        module = importlib.import_module(SOURCES[name])
        result = module.sync(conn, since=args.since)
        print(f"{name}: {result}")
    from ..dedup import run_dedup
    print(f"Dubletten zusammengefuehrt: {run_dedup(conn)}")
    return 0
