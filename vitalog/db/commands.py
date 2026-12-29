"""CLI: vitalog init-db"""

from __future__ import annotations

from .connection import connect, current_version


def register(subparsers) -> None:
    parser = subparsers.add_parser("init-db", help="Datenbank anlegen oder Schema aktualisieren")
    parser.add_argument("--db", help="Pfad zur Datenbank (Standard: VITALOG_DB)")
    parser.set_defaults(handler=run)


def run(args) -> int:
    conn = connect(args.db)
    print(f"Datenbank bereit, Schema-Version {current_version(conn)}")
    return 0
