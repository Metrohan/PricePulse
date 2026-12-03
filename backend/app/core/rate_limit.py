import threading
import time
from collections import defaultdict


class SlidingWindowRateLimiter:
    """In-process sliding window rate limiter. Thread-safe; not distributed."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self._max = max_requests
        self._window = window_seconds
        self._store: dict[str, list[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._store.clear()

    def is_allowed(self, key: str) -> bool:
        """Return True if the request is within limits, False if rate-limited."""
        now = time.monotonic()
        cutoff = now - self._window
        with self._lock:
            timestamps = self._store[key]
            # Evict expired timestamps
            del timestamps[:self._bisect_left(timestamps, cutoff)]
            if len(timestamps) >= self._max:
                return False
            timestamps.append(now)
            return True

    @staticmethod
    def _bisect_left(lst: list[float], value: float) -> int:
        lo, hi = 0, len(lst)
        while lo < hi:
            mid = (lo + hi) // 2
            if lst[mid] < value:
                lo = mid + 1
            else:
                hi = mid
        return lo


# Singleton for login endpoint — 10 attempts / 60 s / IP
login_limiter = SlidingWindowRateLimiter(max_requests=10, window_seconds=60)
