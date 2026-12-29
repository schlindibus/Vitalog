import unittest

from vitalog.core.dedup import find_merges
from vitalog.db import repository as repo
from vitalog.dedup import run_dedup

from tests.helpers import memory_db


def act(id, source, sport, start, duration=3600):
    return {"id": id, "source": source, "sport": sport, "start_time": start, "duration_s": duration}


class FindMergesTest(unittest.TestCase):
    def test_same_session_from_two_sources_keeps_garmin(self):
        merges = find_merges([
            act(1, "strava", "run_road", "2026-01-05T06:30:40Z", 3550),
            act(2, "garmin", "run_trail", "2026-01-05T06:30:00Z", 3600),
        ])
        self.assertEqual(merges, [(1, 2)])

    def test_different_sessions_stay(self):
        merges = find_merges([
            act(1, "strava", "run_road", "2026-01-05T06:30:00Z"),
            act(2, "garmin", "bike", "2026-01-05T06:31:00Z"),
            act(3, "garmin", "run_road", "2026-01-05T18:00:00Z"),
        ])
        self.assertEqual(merges, [])

    def test_same_source_never_merged(self):
        self.assertEqual(find_merges([
            act(1, "garmin", "gym", "2026-01-05T06:30:00Z"),
            act(2, "garmin", "gym", "2026-01-05T06:31:00Z"),
        ]), [])

    def test_brick_container_merged_into_first_part(self):
        merges = find_merges([
            act(10, "garmin", "brick", "2026-01-10T08:00:00Z", 7200),
            act(11, "garmin", "bike", "2026-01-10T08:00:05Z", 5400),
            act(12, "garmin", "run_road", "2026-01-10T09:31:00Z", 1700),
        ])
        self.assertEqual(merges, [(10, 11)])


class RunDedupTest(unittest.TestCase):
    def test_merge_fills_name_and_hides_duplicate(self):
        conn = memory_db()
        repo.upsert_activity(conn, {"external_id": "g1", "sport": "run_road",
                                    "start_time": "2026-01-05T06:30:00Z", "duration_s": 3600}, source="garmin")
        repo.upsert_activity(conn, {"external_id": "s1", "sport": "run_road", "name": "Intervalle",
                                    "start_time": "2026-01-05T06:30:20Z", "duration_s": 3590}, source="strava")
        self.assertEqual(run_dedup(conn), 1)
        rows = repo.list_activities(conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual((rows[0]["source"], rows[0]["name"]), ("garmin", "Intervalle"))
        self.assertEqual(run_dedup(conn), 0)


if __name__ == "__main__":
    unittest.main()
