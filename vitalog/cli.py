"""Kommandozeile. Jedes Feature registriert seine Befehle ueber ein Modul mit register(subparsers).

Neue Features tragen ihr Modul in COMMAND_MODULES ein (siehe Skill add-feature).
"""

from __future__ import annotations

import argparse
import importlib
import sys
from typing import Sequence

from . import __version__, config

# Modulpfade mit einer Funktion register(subparsers). Reihenfolge = Reihenfolge in der Hilfe.
COMMAND_MODULES: list[str] = [
    "vitalog.db.commands",
    "vitalog.sources.commands",
    "vitalog.dedup",
    "vitalog.planning.commands",
    "vitalog.matching",
    "vitalog.report",
    "vitalog.api.server",
]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="vitalog", description="Vitalog: Training und Gesundheit")
    parser.add_argument("--version", action="version", version=f"vitalog {__version__}")
    subparsers = parser.add_subparsers(dest="command", metavar="BEFEHL")
    for module_name in COMMAND_MODULES:
        importlib.import_module(module_name).register(subparsers)
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    config.load_env()
    parser = build_parser()
    args = parser.parse_args(argv)
    handler = getattr(args, "handler", None)
    if handler is None:
        parser.print_help()
        return 0
    return int(handler(args) or 0)


if __name__ == "__main__":
    sys.exit(main())
