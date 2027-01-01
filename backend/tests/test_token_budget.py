import asyncio

import pytest

from app.core.rate_limits import AuditLimits
from app.core.token_budget import WorkflowBudget
from app.providers.base import AuditError


def test_competing_reservations_and_release():
    limits = AuditLimits()
    budget = WorkflowBudget(limits)
    limits.reserve(4000)

    async def attempt():
        await asyncio.sleep(0)
        return budget.reserve(1200)

    async def run():
        return await asyncio.gather(attempt(), attempt(), return_exceptions=True)

    first, second = asyncio.run(run())
    assert first.tokens == 2200
    assert isinstance(second, AuditError) and second.status == 429
    assert budget.attempts == 1
    first.settle(500, 100)
    assert budget.reserve(1200).tokens == 2200
    assert budget.attempts == 2


def test_minute_and_daily_token_limits():
    now = 0
    limits = AuditLimits(lambda: now)
    for _ in range(25):
        limits.reserve(8000)
        with pytest.raises(AuditError) as failure:
            limits.reserve(1)
        assert failure.value.retry_after == (60 if now < 24 * 60 else 86400 - now)
        now += 60
    with pytest.raises(AuditError) as failure:
        limits.reserve(1)
    assert failure.value.retry_after == 86400 - now
    now = 86400
    limits.reserve(1)


def test_single_retry_allowance():
    budget = WorkflowBudget(AuditLimits())
    budget.reserve(1000, retry=True)
    with pytest.raises(AuditError, match="retry_budget_exhausted"):
        budget.reserve(1000, retry=True)
    assert budget.attempts == 1
