import json
import unittest
from pathlib import Path

from vitalog.planning import store
from vitalog.planning.commands import week_bounds
from vitalog.planning.model import PlanError, normalize_session

from tests.helpers import memory_db

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "plan.json"


class ModelTest(unittest.TestCase):
    def test_units_converted(self):
        s = normalize_session({"date": "2026-01-05", "sport": "swim", "duration_min": 45, "distance_km": 2.5})
        self.assertEqual((s["duration_s"], s["distance_m"]), (2700, 2500.0))

    def test_invalid_values_rejected(self):
        for raw in (
            {"date": "2026-01-05", "sport": "rowing", "duration_min": 30},
            {"date": "05.01.2026", "sport": "swim", "duration_min": 30},
            {"date": "2026-01-05", "sport": "gym", "duration_min": 30, "focus": "beine"},
            {"date": "2026-01-05", "sport": "bike"},
        ):
            with self.assertRaises(PlanError):
                normalize_session(raw)


class StoreTest(unittest.TestCase):
    def test_import_example_plan(self):
        conn = memory_db()
        plan_id = store.create_plan(conn, json.loads(EXAMPLE.read_text(encoding="utf-8")))
        self.assertEqual(len(store.list_sessions(conn, plan_id=plan_id)), 10)
        self.assertEqual(len(store.list_sessions(conn, start="2026-01-08", end="2026-01-09")), 2)

    def test_session_outside_plan_rejected(self):
        conn = memory_db()
        raw = {"name": "x", "start_date": "2026-01-05", "end_date": "2026-01-11",
               "sessions": [{"date": "2026-02-01", "sport": "swim", "duration_min": 30}]}
        with self.assertRaises(PlanError):
            store.create_plan(conn, raw)
        self.assertEqual(store.list_plans(conn), [])

    def test_week_bounds(self):
        self.assertEqual(week_bounds("2026-01-08"), ("2026-01-05", "2026-01-12"))


if __name__ == "__main__":
    unittest.main()
