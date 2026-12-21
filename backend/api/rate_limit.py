"""Rate limiting for the Claude-backed endpoints (Troubleshoot, Escalate, Translate).

Lore-IT has no login by design, so every call to these endpoints spends Anthropic
API credit. Two limits cap that spend:

- per client IP: RATE_LIMIT_PER_IP requests per hour, shared across the three
  endpoints, so one visitor can't drain the budget;
- global: RATE_LIMIT_GLOBAL_PER_DAY requests per day across everyone, a hard
  ceiling that also holds if someone rotates IPs or spoofs headers.

Counters are kept in memory. That fits the single Railway instance this runs on;
they reset on each deploy, which only ever loosens the limit for a moment.
/api/scenarios and /health make no Claude calls and are not limited.
"""

import math
import threading
import time
from collections.abc import Callable

from fastapi import HTTPException, Request

from config import settings

HOUR = 3600
DAY = 86400


class FixedWindowLimiter:
    """Allows `limit` hits per key in each window of `window_seconds`."""

    def __init__(self, limit: int, window_seconds: int, clock: Callable[[], float] = time.monotonic):
        self.limit = limit
        self.window_seconds = window_seconds
        self._clock = clock
        self._windows: dict[str, tuple[float, int]] = {}  # key -> (window start, count)
        self._lock = threading.Lock()  # sync routes run in a thread pool

    def hit(self, key: str) -> float | None:
        """Record a hit. Returns None if allowed, or seconds until the window resets."""
        now = self._clock()
        with self._lock:
            start, count = self._windows.get(key, (now, 0))
            if now - start >= self.window_seconds:
                start, count = now, 0
            if count >= self.limit:
                return start + self.window_seconds - now
            self._windows[key] = (start, count + 1)
            if len(self._windows) > 10_000:
                self._drop_expired(now)
            return None

    def _drop_expired(self, now: float) -> None:
        expired = [k for k, (start, _) in self._windows.items() if now - start >= self.window_seconds]
        for k in expired:
            del self._windows[k]

    def reset(self) -> None:
        with self._lock:
            self._windows.clear()


def client_ip(request: Request) -> str:
    """The caller's IP. Railway's proxy appends the real client address as the last
    X-Forwarded-For entry; anything before it can be set by the client, so it's ignored."""
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "unknown"


class RateLimit:
    """FastAPI dependency enforcing the per-IP and global limits."""

    def __init__(self, per_ip_per_hour: int, global_per_day: int, clock: Callable[[], float] = time.monotonic):
        self.per_ip = FixedWindowLimiter(per_ip_per_hour, HOUR, clock)
        self.global_daily = FixedWindowLimiter(global_per_day, DAY, clock)

    def __call__(self, request: Request) -> None:
        retry_after = self.per_ip.hit(client_ip(request))
        if retry_after is not None:
            raise HTTPException(
                status_code=429,
                detail="Too many requests from your network. Please try again later.",
                headers={"Retry-After": str(math.ceil(retry_after))},
            )
        retry_after = self.global_daily.hit("all")
        if retry_after is not None:
            raise HTTPException(
                status_code=429,
                detail="Lore-IT has reached its daily limit. Please try again tomorrow.",
                headers={"Retry-After": str(math.ceil(retry_after))},
            )

    def reset(self) -> None:
        self.per_ip.reset()
        self.global_daily.reset()


# Shared by Troubleshoot, Escalate and Translate.
claude_rate_limit = RateLimit(settings.rate_limit_per_ip, settings.rate_limit_global_per_day)
