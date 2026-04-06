import time
import threading
from collections import defaultdict
from dataclasses import dataclass, field


@dataclass
class _IPRecord:
    attempts: list = field(default_factory=list)
    banned_until: float = 0.0


class RateLimiter:
    def __init__(self, max_attempts: int = 5, window_seconds: int = 60,
                 ban_seconds: int = 300):
        self._max_attempts = max_attempts
        self._window = window_seconds
        self._ban_duration = ban_seconds
        self._records: dict[str, _IPRecord] = defaultdict(_IPRecord)
        self._lock = threading.Lock()

    def is_blocked(self, ip: str) -> bool:
        with self._lock:
            rec = self._records[ip]
            now = time.monotonic()
            if rec.banned_until > now:
                return True
            rec.attempts = [t for t in rec.attempts if now - t < self._window]
            return False

    def record_failure(self, ip: str) -> bool:
        """Record a failed attempt. Returns True if the IP is now banned."""
        with self._lock:
            rec = self._records[ip]
            now = time.monotonic()
            if rec.banned_until > now:
                return True
            rec.attempts = [t for t in rec.attempts if now - t < self._window]
            rec.attempts.append(now)
            if len(rec.attempts) >= self._max_attempts:
                rec.banned_until = now + self._ban_duration
                rec.attempts.clear()
                return True
            return False

    def record_success(self, ip: str) -> None:
        with self._lock:
            if ip in self._records:
                self._records[ip].attempts.clear()

    def reset(self, ip: str | None = None) -> None:
        with self._lock:
            if ip is None:
                self._records.clear()
            elif ip in self._records:
                del self._records[ip]
