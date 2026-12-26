import asyncio
import json

import pytest

from app.core.rate_limits import AuditLimits
from app.providers.base import AuditError, Completion, TransientError
from app.schemas.audit import ArchitectureProposal
from app.services import audit_service


def review(provider, proposal, limits):
    return asyncio.run(audit_service.run_audit(ArchitectureProposal(**proposal), provider, limits))


def test_retry_success(provider, proposal):
    provider.outcomes.insert(0, TransientError(503, "provider_unavailable"))
    limits = AuditLimits()
    result = review(provider, proposal, limits)
    assert result.metrics.api_attempts == len(limits.attempts) == 2
    assert result.metrics.model == "test-model"


def test_retry_exhaustion(provider, proposal, caplog):
    provider.outcomes = [TransientError(503, "provider_unavailable") for _ in range(2)]
    limits = AuditLimits()
    with caplog.at_level("INFO"), pytest.raises(AuditError) as failure:
        review(provider, proposal, limits)
    assert failure.value.status == 503
    assert len(provider.calls) == len(limits.attempts) == 2
    assert "provider_unavailable" in caplog.text
    assert not limits.busy


def test_overall_deadline(monkeypatch, provider, proposal):
    async def slow(*args):
        await asyncio.sleep(1)

    monkeypatch.setattr(provider, "generate", slow)
    monkeypatch.setattr(audit_service, "AUDIT_TIMEOUT", 0.01)
    limits = AuditLimits()
    with pytest.raises(AuditError) as failure:
        review(provider, proposal, limits)
    assert failure.value.status == 504
    assert not limits.busy


@pytest.mark.parametrize(
    "change",
    [
        {"severity": "catastrophic"},
        {"impact": " "},
        {"citations": ["invented"]},
        {"observation": "The design has no backups."},
    ],
)
def test_invalid_findings_rejected_without_retry(change, draft, provider, proposal):
    draft["findings"][0].update(change)
    provider.outcomes = [Completion(json.dumps(draft))]
    with pytest.raises(AuditError) as failure:
        review(provider, proposal, AuditLimits())
    assert failure.value.status == 502
    assert len(provider.calls) == 1


def test_invalid_json_is_private(provider, proposal, caplog):
    provider.outcomes = [Completion("confidential malformed content")]
    with caplog.at_level("INFO"), pytest.raises(AuditError) as failure:
        review(provider, proposal, AuditLimits())
    assert failure.value.status == 502
    assert "confidential" not in caplog.text
    assert proposal["description"] not in caplog.text


def test_findings_prioritized(draft, provider, proposal):
    finding = draft["findings"][0]
    draft["findings"].append({**finding, "severity": "critical", "title": "Critical risk"})
    provider.outcomes = [Completion(json.dumps(draft))]
    result = review(provider, proposal, AuditLimits())
    assert [item.severity for item in result.findings] == ["critical", "high"]
