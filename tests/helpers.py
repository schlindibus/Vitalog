from vitalog.db import connect


def memory_db():
    """Frische In-Memory-Datenbank mit aktuellem Schema."""
    return connect(":memory:")
