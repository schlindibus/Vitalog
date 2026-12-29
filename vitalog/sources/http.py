"""Kleiner JSON-HTTP-Client (urllib). In Tests durch eine Fake-Funktion ersetzbar."""

from __future__ import annotations

import json
import urllib.parse
import urllib.request
from typing import Any, Callable

HttpFunc = Callable[..., Any]


def request_json(method: str, url: str, *, params: dict | None = None,
                 data: dict | None = None, headers: dict | None = None, timeout: int = 30) -> Any:
    if params:
        url = f"{url}?{urllib.parse.urlencode(params)}"
    body = urllib.parse.urlencode(data).encode() if data else None
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))
