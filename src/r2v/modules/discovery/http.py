"""One HTTP boundary, injectable.

Tests must not hit the network: every source takes a ``fetch`` callable, and the
default one lives here. That also keeps the retry and rate-limit policy in a
single place instead of in each source.
"""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Callable

# Identify the tool, not a person: OpenAlex and Crossref only need to know what is calling.
USER_AGENT = "research-to-video-studio/0.1"

Fetcher = Callable[[str], bytes]


class HttpError(RuntimeError):
    def __init__(self, url: str, status: int, detail: str = ""):
        self.url, self.status = url, status
        super().__init__(f"HTTP {status} for {url}{(': ' + detail) if detail else ''}")


def fetch_bytes(url: str, timeout: float = 25.0, headers: dict | None = None) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, **(headers or {})})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read()
    except urllib.error.HTTPError as exc:
        retry_after = exc.headers.get("Retry-After") if exc.headers else None
        detail = f"retry after {retry_after}s" if retry_after else ""
        raise HttpError(url, exc.code, detail) from exc
    except urllib.error.URLError as exc:
        raise HttpError(url, 0, str(exc.reason)) from exc


def fetch_json(url: str, timeout: float = 25.0, headers: dict | None = None):
    return json.loads(fetch_bytes(url, timeout=timeout, headers=headers))


class RateLimiter:
    """Minimum seconds between requests to one host.

    The policy is deliberately conservative and there is no bypass: if a source
    throttles, discovery records the failure and moves on. Getting more capacity
    than a source offers is not a problem this framework solves by trying harder.
    """

    def __init__(self, intervals: dict[str, float], sleep: Callable[[float], None] = time.sleep):
        self.intervals = intervals
        self.sleep = sleep
        self._last: dict[str, float] = {}
        self._clock = time.monotonic

    def wait(self, source: str) -> float:
        interval = self.intervals.get(source, 1.0)
        last = self._last.get(source)
        now = self._clock()
        delay = 0.0 if last is None else max(0.0, interval - (now - last))
        if delay > 0:
            self.sleep(delay)
        self._last[source] = self._clock()
        return delay


def quote(value: str) -> str:
    return urllib.parse.quote(value)
