"""Counts failed logins per username, to slow down password guessing."""

import math
import time
from collections import deque
from threading import Lock


class LoginRateLimiter:
    """After max_failures wrong passwords for one username within window_seconds,
    further attempts for that username are refused until the oldest failure
    leaves the window (a sliding window).

    Kept in memory: it resets when the API restarts and is not shared between
    several API processes. Fine for this single-process app; a multi-server
    deployment would keep the counts in Redis instead.
    """

    def __init__(self, max_failures: int, window_seconds: int) -> None:
        self.max_failures = max_failures
        self.window_seconds = window_seconds
        self._failures: dict[str, deque[float]] = {}
        self._lock = Lock()  # requests run in parallel threads

    def _recent(self, key: str, now: float) -> deque[float]:
        failures = self._failures.get(key, deque())
        while failures and failures[0] <= now - self.window_seconds:
            failures.popleft()
        if failures:
            self._failures[key] = failures
        else:
            self._failures.pop(key, None)  # keep memory small
        return failures

    def retry_after(self, key: str) -> int:
        """Seconds until the next attempt is allowed; 0 if allowed now."""
        now = time.monotonic()
        with self._lock:
            failures = self._recent(key, now)
            if len(failures) < self.max_failures:
                return 0
            return max(1, math.ceil(failures[0] + self.window_seconds - now))

    def record_failure(self, key: str) -> None:
        now = time.monotonic()
        with self._lock:
            failures = self._recent(key, now)
            failures.append(now)
            self._failures[key] = failures

    def reset(self, key: str | None = None) -> None:
        """Forget one username's failures (after a good login), or everyone's."""
        with self._lock:
            if key is None:
                self._failures.clear()
            else:
                self._failures.pop(key, None)
