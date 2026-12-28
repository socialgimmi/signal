"""GET con attese crescenti. Rispetta i limiti delle fonti: nessun proxy, nessun travestimento da browser."""
import json
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from typing import Any

from .base import SourceError

USER_AGENT = "signal-engine/0.1 (personal, non-commercial)"
WAITS = (5, 15, 45)


class Client:
    def __init__(self, min_interval: float, headers: dict[str, str] | None = None,
                 sleep: Callable[[float], None] = time.sleep) -> None:
        self.min_interval, self.sleep = min_interval, sleep
        self.headers = {"User-Agent": USER_AGENT, **(headers or {})}
        self._last = 0.0

    def get_json(self, url: str) -> Any:
        error = ""
        for wait in (*WAITS, None):
            self.sleep(max(0.0, self._last + self.min_interval - time.monotonic()))
            self._last = time.monotonic()
            retry_after = 0.0
            try:
                with urllib.request.urlopen(urllib.request.Request(url, headers=self.headers), timeout=30) as r:
                    return json.loads(r.read())
            except urllib.error.HTTPError as e:
                error = f"HTTP {e.code}"
                if e.code != 429 and e.code < 500:
                    break
                value = e.headers.get("Retry-After", "")
                retry_after = float(value) if value.isdigit() else 0.0
            except (OSError, ValueError) as e:
                error = type(e).__name__
            if wait is None or retry_after > 120:
                break
            self.sleep(max(wait, retry_after))
        raise SourceError(error)
