import asyncio
import json
from copy import deepcopy

import httpx
import pytest

from app.agents import reviewer
from app.api.routes.audits import get_provider
from app.core.rate_limits import AuditLimits
from app.main import app
from app.providers.base import AuditError, Completion, TransientError
from app.schemas.audit import ArchitectureProposal
from app.schemas.evidence import Passage
from app.services.audit_service import run_audit
from app.workflows import audit_graph


@pytest.fixture(autouse=True)
def local_index(monkeypatch):
    def retrieve(proposal, model, focus, sources):
        return [
            Passage(
                chunk_id=focus,
                document_id=sources[0],
                title="Manual",
                heading=focus,
                url="https://example.org",
                license="test",
                version="1",
                sha256="0" * 64,
                content="Advice",
            )
        ], 4

    monkeypatch.setattr(reviewer, "retrieve", retrieve)


class Stub:
    name = model = "offline"

    def __init__(self):
        self.calls = []
        self.active = self.peak = 0
        self.behavior = {}
        self.pair = asyncio.Event()
        self.rate_limit_first = False

    async def generate(self, system, user, schema, *, max_tokens):
        role = system.split()[2]
        assert max_tokens == 1000
        assert "evidence_ids" in str(schema)
        self.calls.append((role, json.loads(user)))
        self.active += 1
        self.peak = max(self.peak, self.active)
        try:
            # Synchronize the first pair without assuming a particular node order.
            first = len(self.calls) == 1
            if first:
                await asyncio.wait_for(self.pair.wait(), 2)
                if self.rate_limit_first:
                    raise AuditError(429, "provider_rate_limited", retry_after=21)
            else:
                self.pair.set()
                if self.rate_limit_first:
                    await asyncio.wait_for(self.first_finished.wait(), 2)
            action = self.behavior.get(role, [])
            value = (
                action.pop(0)
                if action
                else dict(summary="No concrete risk", findings=[], open_questions=["Traffic?"])
            )
            if isinstance(value, Exception):
                raise value
            if value == "slow":
                await asyncio.sleep(2)
            return Completion(json.dumps(value), 200, 50)
        finally:
            self.active -= 1
            if self.rate_limit_first and first:
                self.first_finished.set()


@pytest.fixture
def graph(proposal):
    fake = Stub()
    limits = AuditLimits()
    body = ArchitectureProposal(**proposal, mode="multi_agent_rag")

    def run():
        return asyncio.run(run_audit(body, fake, limits))

    return fake, limits, run


def test_advanced_graph_shadow(graph, proposal, draft):
    provider, limits, _ = graph
    draft["findings"][0].update(category="database", evidence_ids=["E1"])
    provider.behavior = {"scalability_database": [draft], "reliability_cost": [draft]}
    generate = provider.generate

    async def dispatch(system, user, schema, *, max_tokens):
        if "judgments" not in str(schema):
            return await generate(system, user, schema, max_tokens=max_tokens)
        entries = json.loads(user)
        assert len(entries) == 1 and entries[0]["passages"] == ["Advice", "Advice"]
        judgment = dict(index=0, grounded=True, support="unsupported", consistent=True)
        return Completion(json.dumps({"judgments": [judgment]}), 100, 50)

    provider.generate = dispatch
    body = ArchitectureProposal(**proposal, mode="multi_agent_advanced", shadow_verify=True)
    report = asyncio.run(run_audit(body, provider, limits))
    assert report.metrics.api_attempts == len(limits.attempts) == 4
    assert report.metrics.input_tokens == 700
    assert report.verification.judgments[0].support == "unsupported"
    assert len(report.findings) == 1 and len(report.findings[0].reviewers) == 2


def test_http_graph(monkeypatch, graph, proposal):
    provider, limits, _ = graph
    monkeypatch.setitem(app.dependency_overrides, get_provider, lambda: provider)
    original = app.state.audit_limits
    app.state.audit_limits = limits

    async def request():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post("/api/v1/audits", json={**proposal, "mode": "multi_agent_rag"})

    try:
        response = asyncio.run(request())
    finally:
        app.state.audit_limits = original
    assert response.status_code == 200
    report = response.json()
    assert report["status"] == "completed" and len(report["reviewers"]) == 3
    assert provider.peak == 2
    assert report["metrics"]["api_attempts"] == len(limits.attempts) == 3
    assert report["metrics"]["input_tokens"] == 600
    assert report["open_questions"] == ["Traffic?"]
    assert len({body["evidence"][0]["heading"] for _, body in provider.calls}) == 3
    assert all(body["proposal"] == proposal for _, body in provider.calls)


@pytest.mark.parametrize(
    "change,expected", [({}, 1), ({"impact": "Different consequence"}, 2), ({"severity": "low"}, 2)]
)
def test_conservative_merge(graph, draft, change, expected):
    fake, _, run = graph
    draft["findings"][0].update(category="database", evidence_ids=["E1"])
    second = deepcopy(draft)
    second["findings"][0].update(change)
    fake.behavior = {"scalability_database": [draft], "reliability_cost": [second]}
    report = run()
    assert len(report.findings) == expected
    assert report.duplicates_removed == 2 - expected
    if expected == 1:
        assert report.findings[0].reviewers == ["scalability_database", "reliability_cost"]
        assert len(report.findings[0].citations) == 2
    assert report.findings[0].severity == "high"


@pytest.mark.parametrize("failure", ["bad", AuditError(504, "audit_timeout")])
def test_partial(graph, failure):
    fake, limits, run = graph
    fake.behavior["security"] = [failure]
    report = run()
    assert report.status == "partial" and report.reviewers[0].status == "failed"
    assert report.reviewers[1].status == report.reviewers[2].status == "completed"
    assert not limits.busy


def test_citation_rejected_per_reviewer(graph, draft):
    fake, _, run = graph
    draft["findings"][0]["evidence_ids"] = ["E8"]
    fake.behavior["reliability_cost"] = [draft]
    result = run()
    assert result.reviewers[-1].error == "invalid_citation"
    assert not result.findings


def test_only_one_shared_retry(graph):
    fake, limits, run = graph
    fake.behavior = {
        key: [TransientError(503, "provider_unavailable")]
        for key in ["security", "scalability_database"]
    }
    result = run()
    assert result.status == "partial"
    assert result.metrics.api_attempts == len(limits.attempts) == 4
    assert sum(s.status == "completed" for s in result.reviewers) == 2
    assert result.metrics.input_tokens is None


def test_retry_recovers_full_report(graph):
    fake, limits, run = graph
    fake.behavior["security"] = [TransientError(503, "provider_unavailable")]
    result = run()
    assert result.status == "completed"
    assert result.metrics.api_attempts == len(limits.attempts) == 4
    assert result.reviewers[0].api_attempts == 2


def test_first_attempts_have_priority_over_retries(graph):
    fake, limits, run = graph
    limits.daily_limit = 3
    # Two simultaneous failures leave room for only one more outbound call.
    fake.behavior = {
        role: [TransientError(503, "provider_unavailable")]
        for role in ("reliability_cost", "scalability_database")
    }
    report = run()
    assert report.status == "partial"
    assert len({role for role, _ in fake.calls}) == 3
    assert report.reviewers[0].status == "completed"
    assert report.metrics.api_attempts == 3


def test_daily_limit_skips_queued_review(graph):
    fake, limits, run = graph
    limits.daily_limit = 2
    result = run()
    assert result.status == "partial"
    assert len(fake.calls) == 2
    assert [s.error for s in result.reviewers if s.status == "skipped"] == ["audit_rate_limited"]


def test_out_of_scope_report_rejected(graph, draft):
    fake, _, run = graph
    draft["findings"][0]["evidence_ids"] = []
    fake.behavior["security"] = [draft]
    result = run()
    assert result.reviewers[0].error == "invalid_reviewer_scope"
    assert not result.findings


def test_deadline_also_bounds_stalled_graph(graph, monkeypatch):
    fake, limits, run = graph

    async def stalled(*args, **kwargs):
        await asyncio.sleep(2)

    monkeypatch.setattr(audit_graph.GRAPH, "ainvoke", stalled)
    monkeypatch.setattr(audit_graph, "DEADLINE", 0.05)
    with pytest.raises(AuditError) as failure:
        run()
    assert failure.value.status == 504 and not limits.busy


def test_shared_deadline(graph, monkeypatch):
    fake, limits, run = graph
    monkeypatch.setattr(audit_graph, "DEADLINE", 0.3)
    fake.behavior["security"] = ["slow"]
    result = run()
    assert result.status == "partial" and result.reviewers[0].error == "workflow_timeout"
    assert fake.active == 0 and not limits.busy


def test_provider_cooldown(graph):
    fake, limits, run = graph
    fake.rate_limit_first = True
    fake.first_finished = asyncio.Event()
    result = run()
    assert result.status == "partial" and len(fake.calls) == 2
    assert sum(r.status == "skipped" for r in result.reviewers) == 1
    with pytest.raises(AuditError) as failure:
        limits.reserve()
    assert failure.value.retry_after > 0


def test_total_failure(graph, monkeypatch):
    fake, limits, run = graph

    def unavailable(*args):
        raise AuditError(503, "retrieval_unavailable")

    monkeypatch.setattr(reviewer, "retrieve", unavailable)
    with pytest.raises(AuditError, match="retrieval_unavailable"):
        run()
    assert not fake.calls and not limits.busy
