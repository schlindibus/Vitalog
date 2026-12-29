import json
import threading
import unittest
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path
import tempfile

from vitalog.api.routes import handle
from vitalog.api.server import Handler
from vitalog.db import connect
from vitalog.db import repository as repo

from tests.helpers import memory_db

EXAMPLE = json.loads((Path(__file__).resolve().parent.parent / "examples" / "plan.json").read_text(encoding="utf-8"))


class RoutesTest(unittest.TestCase):
    def setUp(self):
        self.conn = memory_db()

    def test_meta(self):
        status, data = handle(self.conn, "GET", "/api/meta", {})
        self.assertEqual(status, 200)
        self.assertIn("gym", [s["id"] for s in data["sports"]])

    def test_plan_lifecycle(self):
        status, data = handle(self.conn, "POST", "/api/plans", {}, EXAMPLE)
        self.assertEqual(status, 201)
        plan_id = data["id"]
        status, data = handle(self.conn, "POST", f"/api/plans/{plan_id}/sessions", {},
                              {"date": "2026-01-09", "sport": "gym", "duration_min": 20, "focus": "core"})
        self.assertEqual(status, 201)
        _, sessions = handle(self.conn, "GET", "/api/sessions", {"start": "2026-01-05", "end": "2026-01-12"})
        self.assertEqual(len(sessions), 11)
        handle(self.conn, "DELETE", f"/api/sessions/{data['id']}", {})
        _, sessions = handle(self.conn, "GET", "/api/sessions", {"start": "2026-01-05", "end": "2026-01-12"})
        self.assertEqual(len(sessions), 10)

    def test_errors(self):
        self.assertEqual(handle(self.conn, "GET", "/api/nope", {})[0], 404)
        self.assertEqual(handle(self.conn, "POST", "/api/plans", {}, {"name": "x"})[0], 400)
        self.assertEqual(handle(self.conn, "GET", "/api/report", {"date": "gestern"})[0], 400)
        self.assertEqual(handle(self.conn, "POST", "/api/plans/99/sessions", {}, {})[0], 404)

    def test_activities_without_raw(self):
        repo.upsert_activity(self.conn, {"external_id": "1", "sport": "swim", "start_time": "2026-01-05T06:00:00Z",
                                         "duration_s": 1800, "raw": {"x": 1}}, source="garmin")
        _, data = handle(self.conn, "GET", "/api/activities", {"start": "2026-01-01", "end": "2026-01-10"})
        self.assertEqual(data[0]["day"], "2026-01-05")
        self.assertNotIn("raw_json", data[0])

    def test_report(self):
        status, data = handle(self.conn, "GET", "/api/report", {"date": "2026-01-08"})
        self.assertEqual((status, data["week_start"]), (200, "2026-01-05"))


class ServerTest(unittest.TestCase):
    def test_http_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = str(Path(tmp) / "t.db")
            connect(db).close()
            Handler.db_path = db
            server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                base = f"http://127.0.0.1:{server.server_port}"
                req = urllib.request.Request(f"{base}/api/plans", data=json.dumps(EXAMPLE).encode(),
                                             method="POST", headers={"Content-Type": "application/json"})
                with urllib.request.urlopen(req) as resp:
                    self.assertEqual(resp.status, 201)
                with urllib.request.urlopen(f"{base}/api/plans") as resp:
                    self.assertEqual(json.loads(resp.read())[0]["name"], "Basis Januar")
            finally:
                server.shutdown()
                server.server_close()


if __name__ == "__main__":
    unittest.main()
