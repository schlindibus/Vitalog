import unittest
from datetime import date

from vitalog.db import repository as repo
from vitalog.sources import garmin

from tests.helpers import memory_db


class FakeGarmin:
    def __init__(self):
        self.stat_days = []

    def get_stats(self, cdate):
        self.stat_days.append(cdate)
        return {"restingHeartRate": 47, "totalSteps": 11000,
                "bodyBatteryHighestValue": 90, "bodyBatteryLowestValue": 20}

    def get_sleep_data(self, cdate):
        return {"dailySleepDTO": {"sleepTimeSeconds": 27000, "sleepScores": {"overall": {"value": 82}}}}

    def get_hrv_data(self, cdate):
        return {"hrvSummary": {"lastNightAvg": 68}}

    def get_activities_by_date(self, startdate, enddate):
        return [{"activityId": 99, "activityName": "Schwimmen", "activityType": {"typeKey": "lap_swimming"},
                 "startTimeGMT": "2026-01-04 06:00:00", "duration": 2700.4, "distance": 2500.0,
                 "averageHR": 130, "maxHR": 160}]


class GarminTest(unittest.TestCase):
    def test_sync_imports_days_and_activities(self):
        conn = memory_db()
        result = garmin.sync(conn, since="2026-01-03", client=FakeGarmin(), today=date(2026, 1, 5))
        self.assertEqual(result, {"tage": 3, "aktivitaeten": 1})
        day = repo.list_daily_health(conn)[0]
        self.assertEqual((day["hrv_ms"], day["sleep_score"], day["resting_hr"]), (68, 82, 47))
        act = repo.list_activities(conn)[0]
        self.assertEqual((act["sport"], act["start_time"], act["duration_s"]),
                         ("swim", "2026-01-04T06:00:00Z", 2700))

    def test_incremental_reloads_last_two_days(self):
        conn = memory_db()
        garmin.sync(conn, since="2026-01-01", client=FakeGarmin(), today=date(2026, 1, 5))
        fake = FakeGarmin()
        garmin.sync(conn, client=fake, today=date(2026, 1, 6))
        self.assertEqual(fake.stat_days, ["2026-01-03", "2026-01-04", "2026-01-05", "2026-01-06"])

    def test_missing_values_are_none(self):
        values = garmin.normalize_day("2026-01-01", {}, None, None)
        self.assertIsNone(values["hrv_ms"])
        self.assertEqual(garmin.map_sport("trail_running"), "run_trail")


if __name__ == "__main__":
    unittest.main()
