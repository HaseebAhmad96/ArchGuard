import math
from collections import deque
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass
from time import monotonic

from app.providers.base import AuditError


@dataclass
class TokenReservation:
    time: float
    tokens: int

    def settle(self, input_tokens: int | None, output_tokens: int | None) -> None:
        if input_tokens is not None and output_tokens is not None:
            self.tokens = input_tokens + output_tokens


class AuditLimits:
    """Single-event-loop development limits. Count every outbound attempt."""

    def __init__(self, clock: Callable[[], float] = monotonic):
        self.clock = clock
        self.daily_limit = 30
        self.attempts: deque[TokenReservation] = deque()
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

    def reserve(self, tokens: int = 0) -> TokenReservation:
        """Check and reserve synchronously, with no event-loop yield between them."""
        now = self.clock()
        while self.attempts and self.attempts[0].time <= now - 86400:
            self.attempts.popleft()
        available = self.cooldown_until
        if len(self.attempts) >= self.daily_limit:
            available = max(available, self.attempts[0].time + 86400)
        if len(self.attempts) >= 10:
            available = max(available, self.attempts[-10].time + 60)
        if not 0 <= tokens <= 8000:
            raise AuditError(422, "token_budget_exceeded")
        for seconds, capacity in ((60, 8000), (86400, 200000)):
            total = tokens
            for entry in reversed(self.attempts):
                if entry.time <= now - seconds:
                    break
                total += entry.tokens
                if total > capacity:
                    available = max(available, entry.time + seconds)
                    break
        if available > now:
            raise AuditError(429, "audit_rate_limited", retry_after=math.ceil(available - now))
        reservation = TokenReservation(now, tokens)
        self.attempts.append(reservation)
        return reservation

    def defer(self, seconds: int) -> None:
        self.cooldown_until = max(self.cooldown_until, self.clock() + seconds)
