"""Konfiguration aus Umgebungsvariablen und optionaler .env-Datei (nur Standardbibliothek)."""

from __future__ import annotations

import os
from pathlib import Path

DEFAULT_USER_ID = 1


def load_env(path: str | Path = ".env") -> None:
    """Liest KEY=VALUE-Zeilen aus einer .env-Datei. Bereits gesetzte Variablen bleiben unveraendert."""
    env_file = Path(path)
    if not env_file.is_file():
        return
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def get(name: str, default: str | None = None) -> str | None:
    value = os.environ.get(name)
    return value if value not in (None, "") else default


def require(name: str) -> str:
    value = get(name)
    if value is None:
        raise RuntimeError(f"Umgebungsvariable {name} fehlt (siehe .env.example)")
    return value


def db_path() -> str:
    return get("VITALOG_DB", "vitalog.db")
