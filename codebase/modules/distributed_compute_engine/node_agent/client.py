"""Minimal stdlib HTTP client for the coordinator API (§9).

Only urllib is used. The bearer token lives in this object and is never
included in exception messages or logs.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

from node_agent import __version__


class CoordinatorError(Exception):
    def __init__(self, message: str, status: int | None = None):
        super().__init__(message)
        self.status = status


class CoordinatorClient:
    def __init__(self, base_url: str, token: str, timeout: float = 10.0):
        self.base_url = base_url.rstrip("/")
        self._token = token
        self.timeout = timeout

    def _post(self, path: str, payload: dict) -> dict:
        data = json.dumps(payload).encode()
        request = urllib.request.Request(
            self.base_url + path,
            data=data,
            method="POST",
            headers={
                "Authorization": f"Bearer {self._token}",
                "Content-Type": "application/json",
                "User-Agent": f"pie-dce-worker/{__version__}",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                body = response.read().decode(errors="replace")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode(errors="replace")[:200]
            raise CoordinatorError(f"POST {path}: HTTP {exc.code} {detail}".strip(), status=exc.code) from None
        except urllib.error.URLError as exc:
            raise CoordinatorError(f"POST {path}: {exc.reason}") from None
        except OSError as exc:
            raise CoordinatorError(f"POST {path}: {exc}") from None
        if not body.strip():
            return {}
        try:
            parsed = json.loads(body)
        except ValueError:
            raise CoordinatorError(f"POST {path}: response is not JSON") from None
        if not isinstance(parsed, dict):
            raise CoordinatorError(f"POST {path}: response is not a JSON object")
        return parsed

    def register(self, payload: dict) -> dict:
        return self._post("/v1/nodes/register", payload)

    def heartbeat(self, payload: dict) -> dict:
        return self._post("/v1/nodes/heartbeat", payload)

    def claim(self) -> dict:
        return self._post("/v1/worker/jobs/claim", {})

    def submit_result(self, job_id: str, payload: dict) -> dict:
        quoted = urllib.parse.quote(str(job_id), safe="")
        return self._post(f"/v1/worker/jobs/{quoted}/result", payload)
