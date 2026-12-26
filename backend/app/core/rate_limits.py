import math
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from time import monotonic

from app.providers.base import AuditError


class AuditLimits:
    """Single-event-loop development limits. Count every outbound attempt."""

    def __init__(self, clock: Callable[[], float] = monotonic):
        self.clock = clock
        self.attempts: deque[float] = deque()
        self.busy = False
        self.cooldown_until = 0.0

    @contextmanager
    def slot(self) -> Iterator[None]:
        if self.busy:
            raise AuditError(429, "audit_busy", retry_after=1)
        self.busy = True
        try:
            yield
        finally:
            self.busy = False

    def reserve(self) -> None:
        now = self.clock()
        while self.attempts and self.attempts[0] <= now - 86400:
            self.attempts.popleft()
        available = self.cooldown_until
        if len(self.attempts) >= 30:
            available = max(available, self.attempts[0] + 86400)
        if len(self.attempts) >= 10:
            available = max(available, self.attempts[-10] + 60)
        if available > now:
            raise AuditError(429, "audit_rate_limited", retry_after=math.ceil(available - now))
        self.attempts.append(now)

    def defer(self, seconds: int) -> None:
        self.cooldown_until = max(self.cooldown_until, self.clock() + seconds)
