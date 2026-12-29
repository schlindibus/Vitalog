import os
import unittest

from vitalog.db import repository as repo
from vitalog.sources import strava

from tests.helpers import memory_db

ITEMS = [
    {"id": 1, "name": "Trail", "sport_type": "TrailRun", "start_date": "2026-01-03T08:00:00Z",
     "moving_time": 4000, "elapsed_time": 4300, "distance": 12000.0, "total_elevation_gain": 600,
     "average_heartrate": 150, "max_heartrate": 175},
    {"id": 2, "name": "Kraft", "sport_type": "WeightTraining", "start_date": "2026-01-04T17:00:00Z",
     "moving_time": 2700, "distance": 0},
]


class FakeHttp:
    def __init__(self, pages):
        self.pages = list(pages)
        self.calls = []

    def __call__(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        if url == strava.TOKEN_URL:
            return {"access_token": "acc", "refresh_token": "neu", "expires_at": 10**10}
        return self.pages.pop(0) if self.pages else []


class StravaTest(unittest.TestCase):
    def setUp(self):
        os.environ.update(STRAVA_CLIENT_ID="1", STRAVA_CLIENT_SECRET="s", STRAVA_REFRESH_TOKEN="alt")

    def tearDown(self):
        for key in ("STRAVA_CLIENT_ID", "STRAVA_CLIENT_SECRET", "STRAVA_REFRESH_TOKEN"):
            os.environ.pop(key, None)

    def test_normalize_maps_sport(self):
        self.assertEqual(strava.normalize(ITEMS[0])["sport"], "run_trail")
        self.assertEqual(strava.normalize(ITEMS[1])["sport"], "gym")
        self.assertEqual(strava.map_sport("Kitesurf"), "other")

    def test_sync_is_idempotent_and_stores_rotated_token(self):
        conn = memory_db()
        self.assertEqual(strava.sync(conn, http=FakeHttp([ITEMS])), 2)
        self.assertEqual(strava.sync(conn, http=FakeHttp([ITEMS])), 2)
        self.assertEqual(len(repo.list_activities(conn)), 2)
        self.assertEqual(repo.get_token(conn, "strava")["refresh_token"], "neu")

    def test_incremental_after_uses_last_activity(self):
        conn = memory_db()
        strava.sync(conn, http=FakeHttp([ITEMS]))
        fake = FakeHttp([[]])
        strava.sync(conn, http=fake)
        params = fake.calls[-1][2]["params"]
        # letzte Aktivitaet 2026-01-04T17:00Z minus 1 Tag
        self.assertEqual(params["after"], 1767459600)

    def test_valid_token_is_reused(self):
        conn = memory_db()
        repo.save_token(conn, "strava", access_token="ok", refresh_token="r", expires_at=10**10)
        fake = FakeHttp([])
        self.assertEqual(strava.access_token(conn, http=fake), "ok")
        self.assertEqual(fake.calls, [])


if __name__ == "__main__":
    unittest.main()
