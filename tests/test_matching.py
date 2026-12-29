import json
import unittest
from pathlib import Path

from vitalog.core import matching as core
from vitalog.core.timeutil import local_date, utc_bounds
from vitalog.db import repository as repo
from vitalog.matching import compliance, link, run_matching
from vitalog.planning import store

from tests.helpers import memory_db

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "plan.json"


def add(conn, ext, sport, start, duration, distance=None):
    return repo.upsert_activity(conn, {"external_id": ext, "sport": sport, "start_time": start,
                                       "duration_s": duration, "distance_m": distance}, source="garmin")


class CoreTest(unittest.TestCase):
    def test_best_pair_wins(self):
        planned = [{"id": 1, "sport": "run_road", "duration_s": 3000},
                   {"id": 2, "sport": "gym", "duration_s": 1800}]
        acts = [{"id": 10, "sport": "gym", "duration_s": 1700},
                {"id": 11, "sport": "run_trail", "duration_s": 3100}]
        self.assertEqual(sorted((p, a) for p, a, _ in core.match_day(planned, acts)), [(1, 11), (2, 10)])

    def test_brick_takes_bike_and_run(self):
        planned = [{"id": 1, "sport": "brick", "duration_s": 7200}]
        acts = [{"id": 10, "sport": "bike", "duration_s": 5400}, {"id": 11, "sport": "run_road", "duration_s": 1800},
                {"id": 12, "sport": "swim", "duration_s": 1800}]
        self.assertEqual([a for _, a, _ in core.match_day(planned, acts)], [10, 11])

    def test_status(self):
        p = {"date": "2026-01-06", "duration_s": 3000}
        self.assertEqual(core.status(p, [{"duration_s": 2000}], "2026-01-10")["state"], "partial")
        self.assertEqual(core.status(p, [], "2026-01-10")["state"], "missed")
        self.assertEqual(core.status(p, [], "2026-01-06")["state"], "open")

    def test_local_date_and_bounds(self):
        self.assertEqual(local_date("2026-01-05T23:30:00Z"), "2026-01-06")  # Zuerich = UTC+1
        self.assertEqual(utc_bounds("2026-01-05", "2026-01-12"), ("2026-01-04T23:00:00Z", "2026-01-11T23:00:00Z"))


class DbTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()
        store.create_plan(self.conn, json.loads(EXAMPLE.read_text(encoding="utf-8")))
        self.run_id = add(self.conn, "r1", "run_road", "2026-01-06T06:00:00Z", 2950)
        self.bike_id = add(self.conn, "b1", "bike", "2026-01-10T08:00:00Z", 5400)
        self.brick_run = add(self.conn, "r2", "run_road", "2026-01-10T09:35:00Z", 1800)

    def test_week_compliance(self):
        run_matching(self.conn, "2026-01-05", "2026-01-12")
        items = compliance(self.conn, "2026-01-05", "2026-01-12", today="2026-01-12")
        by_id = {i["planned"]["id"]: i for i in items}
        self.assertEqual(by_id[3]["state"], "done")
        self.assertEqual([a["id"] for a in by_id[8]["activities"]], [self.bike_id, self.brick_run])
        self.assertEqual(by_id[1]["state"], "missed")

    def test_rerun_is_stable_and_manual_kept(self):
        run_matching(self.conn, "2026-01-05", "2026-01-12")
        link(self.conn, 9, self.run_id)   # Lauf bewusst dem Trail-Lauf zuordnen
        run_matching(self.conn, "2026-01-05", "2026-01-12")
        items = {i["planned"]["id"]: i for i in compliance(self.conn, "2026-01-05", "2026-01-12", today="2026-01-12")}
        self.assertEqual([a["id"] for a in items[9]["activities"]], [self.run_id])
        self.assertEqual(items[3]["activities"], [])


if __name__ == "__main__":
    unittest.main()
