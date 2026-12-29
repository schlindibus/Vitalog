import json
import unittest
from datetime import date, timedelta
from pathlib import Path

from vitalog.core import analysis
from vitalog.db import repository as repo
from vitalog.planning import store
from vitalog.report import build_report, format_report

from tests.helpers import memory_db

EXAMPLE = Path(__file__).resolve().parent.parent / "examples" / "plan.json"


class CoreTest(unittest.TestCase):
    def test_load_uses_hr_zones(self):
        a = {"duration_s": 3600, "avg_hr": 150}
        self.assertEqual(analysis.load(a, 190), 180.0)   # 79 % -> Zone 3
        self.assertEqual(analysis.load(a, None), 120.0)  # ohne max HF: Gewicht 2

    def test_acwr(self):
        loads = {(date(2026, 1, 31) - timedelta(days=i)).isoformat(): 100.0 for i in range(28)}
        self.assertEqual(analysis.acwr(loads, "2026-01-31"), {"acute": 700.0, "chronic": 700.0, "ratio": 1.0})

    def test_recovery_needs_baseline(self):
        health = [{"date": "2026-01-30", "hrv_ms": 60}]
        rec = analysis.recovery(health, "2026-01-31")
        self.assertEqual(rec["hrv_ms"], {"recent": 60, "baseline": None})

    def test_warnings(self):
        this = {"run_road": {"count": 3, "duration_s": 12000, "distance_m": 0}}
        last = {"run_road": {"count": 3, "duration_s": 9000, "distance_m": 0}}
        rec = {"hrv_ms": {"recent": 50, "baseline": 65}, "resting_hr": {}, "sleep_s": {"recent": 20000}}
        w = analysis.warnings(this_week=this, last_week=last, ratio=1.7, rec=rec, load_rising=True)
        text = " ".join(w)
        for expected in ("Laufen: Umfang +33 %", "Belastungsverhaeltnis 1.7", "HRV 50",
                         "Schlaf", "HRV sinkt bei steigender Last", "Keine Gym-Einheit"):
            self.assertIn(expected, text)


class ReportTest(unittest.TestCase):
    def test_report_for_example_week(self):
        conn = memory_db()
        store.create_plan(conn, json.loads(EXAMPLE.read_text(encoding="utf-8")))
        repo.upsert_activity(conn, {"external_id": "1", "sport": "run_road", "start_time": "2026-01-06T06:00:00Z",
                                    "duration_s": 3000, "distance_m": 10000}, source="garmin")
        repo.upsert_activity(conn, {"external_id": "2", "sport": "gym", "start_time": "2026-01-05T17:00:00Z",
                                    "duration_s": 1800}, source="garmin")
        for i in range(35):
            day = (date(2026, 1, 11) - timedelta(days=i)).isoformat()
            repo.upsert_daily_health(conn, {"date": day, "hrv_ms": 70 if i > 6 else 55, "resting_hr": 48})

        r = build_report(conn, "2026-01-08", today="2026-01-12")
        self.assertEqual(r["volume"]["run_road"]["count"], 1)
        self.assertEqual(r["plan"]["states"]["done"], 2)
        self.assertEqual(r["recovery"]["hrv_ms"], {"recent": 55, "baseline": 70})
        self.assertTrue(any("HRV" in w for w in r["warnings"]))
        text = format_report(r)
        self.assertIn("Lauf (Strasse): 1x, 0:50 h, 10.0 km", text)
        json.dumps(r)  # muss JSON-faehig sein


if __name__ == "__main__":
    unittest.main()
