"""Small typed boundary for the two SMS operations used by the service."""

import json
import os
import time
import urllib.error
import urllib.request
from typing import Any


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.detail = detail
        self.status = status


class InfraiClient:
    def __init__(self, api_key: str | None = None, base_url: str = "https://api.infrai.cc"):
        self.api_key = api_key or os.environ["INFRAI_API_KEY"]
        self.base_url = base_url.rstrip("/")

    def _request(self, method: str, path: str, headers: dict[str, str] | None = None) -> Any:
        request_headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
        request_headers.update(headers or {})
        request = urllib.request.Request(self.base_url + path, data=b"{}", headers=request_headers, method=method)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    status = response.status
                    payload = json.loads(response.read().decode("utf-8"))
                    return self._decode(payload, status)
            except urllib.error.HTTPError as error:
                payload = json.loads(error.read().decode("utf-8"))
                if error.code == 429 and attempt < 2:
                    delay = float(error.headers.get("Retry-After", 2 ** attempt))
                    time.sleep(delay)
                    continue
                return self._decode(payload, error.code)
            except urllib.error.URLError:
                if attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        raise RuntimeError("request attempts exhausted")

    @staticmethod
    def _decode(envelope: Any, status: int) -> Any:
        if not isinstance(envelope, dict) or not envelope.get("ok"):
            error = envelope.get("error", {}) if isinstance(envelope, dict) else {}
            raise InfraiError(str(error.get("code", "request rejected")), error, status)
        return envelope.get("data")

    def resend_sms(self, message_id: str) -> Any:
        return self._request("POST", f"/v1/sms/resend/{message_id}", {"Idempotency-Key": f"resend-{message_id}"})

    def sms_events(self, message_id: str) -> Any:
        return self._request("GET", f"/v1/sms/events/{message_id}")
