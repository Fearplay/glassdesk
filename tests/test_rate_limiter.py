import time
from unittest.mock import patch

from server.security.rate_limiter import RateLimiter


class TestRateLimiter:
    def test_not_blocked_initially(self):
        rl = RateLimiter()
        assert rl.is_blocked("1.2.3.4") is False

    def test_blocked_after_max_failures(self):
        rl = RateLimiter(max_attempts=3, window_seconds=60, ban_seconds=300)
        for _ in range(3):
            rl.record_failure("1.2.3.4")
        assert rl.is_blocked("1.2.3.4") is True

    def test_not_blocked_under_limit(self):
        rl = RateLimiter(max_attempts=5)
        for _ in range(4):
            rl.record_failure("1.2.3.4")
        assert rl.is_blocked("1.2.3.4") is False

    def test_different_ips_independent(self):
        rl = RateLimiter(max_attempts=2)
        rl.record_failure("1.1.1.1")
        rl.record_failure("1.1.1.1")
        assert rl.is_blocked("1.1.1.1") is True
        assert rl.is_blocked("2.2.2.2") is False

    def test_ban_expires(self):
        rl = RateLimiter(max_attempts=1, ban_seconds=1)
        rl.record_failure("1.1.1.1")
        assert rl.is_blocked("1.1.1.1") is True
        time.sleep(1.1)
        assert rl.is_blocked("1.1.1.1") is False

    def test_success_clears_attempts(self):
        rl = RateLimiter(max_attempts=3)
        rl.record_failure("1.1.1.1")
        rl.record_failure("1.1.1.1")
        rl.record_success("1.1.1.1")
        rl.record_failure("1.1.1.1")
        rl.record_failure("1.1.1.1")
        assert rl.is_blocked("1.1.1.1") is False

    def test_reset_single_ip(self):
        rl = RateLimiter(max_attempts=1)
        rl.record_failure("1.1.1.1")
        assert rl.is_blocked("1.1.1.1") is True
        rl.reset("1.1.1.1")
        assert rl.is_blocked("1.1.1.1") is False

    def test_reset_all(self):
        rl = RateLimiter(max_attempts=1)
        rl.record_failure("1.1.1.1")
        rl.record_failure("2.2.2.2")
        rl.reset()
        assert rl.is_blocked("1.1.1.1") is False
        assert rl.is_blocked("2.2.2.2") is False

    def test_record_failure_returns_ban_status(self):
        rl = RateLimiter(max_attempts=2)
        assert rl.record_failure("1.1.1.1") is False
        assert rl.record_failure("1.1.1.1") is True
