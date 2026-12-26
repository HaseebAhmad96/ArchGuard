import pytest

from app.core.rate_limits import AuditLimits
from app.providers.base import AuditError


def test_concurrent_audit_rejected():
    limits = AuditLimits()
    with limits.slot():
        with pytest.raises(AuditError) as failure, limits.slot():
            pytest.fail("Second audit admitted")
        assert failure.value.status == 429
        assert limits.busy
    assert not limits.busy


def test_rolling_windows():
    now = 0
    limits = AuditLimits(lambda: now)
    for _ in range(3):
        for _ in range(10):
            limits.reserve()
        with pytest.raises(AuditError) as failure:
            limits.reserve()
        assert failure.value.status == 429
        now += 60
    with pytest.raises(AuditError) as failure:
        limits.reserve()
    assert failure.value.retry_after == 86400 - now
    now = 86400
    limits.reserve()
    assert len(limits.attempts) == 21
