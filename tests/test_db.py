import unittest

from vitalog.db import current_version, migrate
from vitalog.db.migrations import MIGRATIONS
from vitalog.db import repository as repo

from tests.helpers import memory_db

RUN = {
    "external_id": "123", "sport": "run_road", "name": "Morgenlauf",
    "start_time": "2026-01-05T06:30:00Z", "duration_s": 3000, "distance_m": 10000.0,
}


class MigrationTest(unittest.TestCase):
    def test_migrations_applied_and_repeatable(self):
        conn = memory_db()
        self.assertEqual(current_version(conn), len(MIGRATIONS))
        self.assertEqual(migrate(conn), len(MIGRATIONS))

    def test_every_table_has_user_id(self):
        conn = memory_db()
        tables = [r[0] for r in conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name NOT IN ('user', 'schema_version')")]
        for table in tables:
            cols = [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
            self.assertIn("user_id", cols, table)


class RepositoryTest(unittest.TestCase):
    def test_upsert_activity_is_idempotent(self):
        conn = memory_db()
        first = repo.upsert_activity(conn, RUN, source="strava")
        second = repo.upsert_activity(conn, {**RUN, "name": "Neu"}, source="strava")
        self.assertEqual(first, second)
        rows = repo.list_activities(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "Neu")

    def test_daily_health_keeps_existing_values(self):
        conn = memory_db()
        repo.upsert_daily_health(conn, {"date": "2026-01-05", "resting_hr": 48, "hrv_ms": 70})
        repo.upsert_daily_health(conn, {"date": "2026-01-05", "steps": 9000})
        row = repo.list_daily_health(conn)[0]
        self.assertEqual((row["resting_hr"], row["hrv_ms"], row["steps"]), (48, 70, 9000))

    def test_list_activities_range(self):
        conn = memory_db()
        repo.upsert_activity(conn, RUN, source="strava")
        self.assertEqual(len(repo.list_activities(conn, start="2026-01-06")), 0)
        self.assertEqual(len(repo.list_activities(conn, start="2026-01-05", end="2026-01-06")), 1)


if __name__ == "__main__":
    unittest.main()
