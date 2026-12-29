"""HTTP-Server (Standardbibliothek) und CLI `vitalog serve`.

Liefert /api/* als JSON und, falls gebaut, das Frontend aus web/dist.
"""

from __future__ import annotations

import json
import mimetypes
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from .. import config
from ..db import connect
from .routes import handle

DIST = Path(__file__).resolve().parents[2] / "web" / "dist"
MAX_BODY = 1_000_000


class Handler(BaseHTTPRequestHandler):
    db_path: str | None = None
    server_version = "vitalog"

    def _send(self, status: int, payload, content_type="application/json; charset=utf-8") -> None:
        data = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _api(self, method: str) -> None:
        url = urlsplit(self.path)
        body = None
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._send(413, {"error": "Anfrage zu gross"})
        if length:
            try:
                body = json.loads(self.rfile.read(length))
            except json.JSONDecodeError:
                return self._send(400, {"error": "Ungueltiges JSON"})
        conn = connect(self.db_path)
        try:
            status, payload = handle(conn, method, url.path, dict(parse_qsl(url.query)), body)
        finally:
            conn.close()
        self._send(status, payload)

    def _static(self) -> None:
        path = urlsplit(self.path).path.lstrip("/") or "index.html"
        file = (DIST / path).resolve()
        if not file.is_relative_to(DIST) or not file.is_file():
            file = DIST / "index.html"
        if not file.is_file():
            return self._send(404, b"Frontend nicht gebaut: cd web && npm run build", "text/plain; charset=utf-8")
        self._send(200, file.read_bytes(), mimetypes.guess_type(file.name)[0] or "application/octet-stream")

    def do_GET(self):
        self._api("GET") if self.path.startswith("/api/") else self._static()

    def do_POST(self):
        self._api("POST")

    def do_DELETE(self):
        self._api("DELETE")


def serve(host: str, port: int, db_path: str | None) -> None:
    connect(db_path).close()  # Migrationen einmal anwenden
    Handler.db_path = db_path or config.db_path()
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Vitalog laeuft auf http://{host}:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


def register(subparsers) -> None:
    parser = subparsers.add_parser("serve", help="API und Frontend starten")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--db", help="Pfad zur Datenbank")
    parser.set_defaults(handler=lambda args: serve(args.host, args.port, args.db) or 0)
