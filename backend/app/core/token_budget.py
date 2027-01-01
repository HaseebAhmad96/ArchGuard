from dataclasses import dataclass

from app.core.rate_limits import AuditLimits, TokenReservation
from app.providers.base import AuditError

OUTPUT_CAP = 1000
INPUT_TARGET = 1200
INPUT_CAP = 1600


@dataclass
class WorkflowBudget:
    limits: AuditLimits
    attempts: int = 0
    retried: bool = False
    stopped: AuditError | None = None

    def reserve(self, estimate: int, *, retry: bool = False) -> TokenReservation:
        if self.stopped:
            raise self.stopped
        if self.attempts >= 4 or (retry and self.retried):
            raise AuditError(503, "retry_budget_exhausted")
        if estimate > INPUT_CAP:
            raise AuditError(422, "review_input_too_long")
        reservation = self.limits.reserve(estimate + OUTPUT_CAP)
        self.attempts += 1
        self.retried |= retry
        return reservation

    def stop(self, error: AuditError) -> None:
        self.stopped = error
        if error.status == 429:
            self.limits.defer(error.retry_after or 60)
