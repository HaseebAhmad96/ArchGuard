import asyncio
import json
from types import SimpleNamespace

import pytest

from app.core.rate_limits import AuditLimits
from app.providers.base import AuditError, Completion
from app.retrieval import embeddings, reranker
from app.retrieval.bm25 import BM25
from app.retrieval.fusion import fuse
from app.retrieval.relevance import select
from app.schemas.audit import ArchitectureProposal, Finding
from app.schemas.evidence import Passage
from app.services import audit_service
from app.services.deduplication import deduplicate
from app.verification.verifier import verify


def hit(key, source="pg", text="SQL backup"):
    return Passage(
        chunk_id=key,
        document_id=source + "-doc",
        content=text,
        title="Title",
        heading="Intro",
        url="https://example.org",
        version="1",
        license="test",
        sha256="0" * 64,
    )


def test_exact_terms_sources_and_empty():
    a, b = hit("a", text="set archive_mode"), hit("b", "k8s", "archive_mode archive_mode")
    index = BM25([a, b])
    assert index.search("ARCHIVE_MODE") == [b, a]
    assert index.search("archive_mode", ("pg",)) == [a]
    assert not index.search("archive") and not BM25([]).search("query")


def test_filter_applies_to_both_rankings(monkeypatch):
    from app.retrieval import hybrid

    def dense(db, model, vector, sources, *, limit):
        assert sources == ("pg",) and limit == 10
        return [hit("dense")]

    monkeypatch.setattr(hybrid, "get_encoder", lambda _: SimpleNamespace(encode=lambda *a, **k: []))
    monkeypatch.setattr(hybrid, "search", dense)
    monkeypatch.setattr(hybrid, "revision", lambda _: "1")
    monkeypatch.setattr(hybrid, "index", lambda _: BM25([hit("lexical"), hit("other", "owasp")]))
    ranked = hybrid.rank(None, "backup", "minilm", ("pg",))
    assert [p.chunk_id for _, p in ranked] == ["dense", "lexical"]
    monkeypatch.setattr(hybrid, "search", lambda *a, **k: [])
    with pytest.raises(AuditError, match="empty_index"):
        hybrid.rank(None, "backup", "minilm")


def test_rrf_stable_unique_and_limited():
    a, b, c = hit("a"), hit("b"), hit("c")
    assert fuse([a, b], [b, c]) == [b, a, c]
    assert fuse([b, a], [a, b], limit=1) == [a]
    assert fuse([a, b, b]) == [a, b]


def test_flag_ambiguous_duplicates(draft, monkeypatch):
    encoder = SimpleNamespace(encode=lambda text: [1, 0])
    monkeypatch.setattr(embeddings, "get_encoder", lambda _: encoder)
    a = Finding(**draft["findings"][0])
    b = a.model_copy(update=dict(impact="Different wording", category="database"))
    c = b.model_copy(update=dict(severity="low"))
    flags = []
    assert deduplicate([a, b, c], "minilm", flags) == [a, b, c]
    assert flags == [(0, 1)]


def test_gate():
    assert select([(-6, hit("a")), (-6.01, hit("b"))]) == [hit("a")]
    assert select([(-8, hit("a"))]) == []


def test_reranking(monkeypatch):
    import numpy as np

    scores = iter([1, 2, float("nan")])
    tok = SimpleNamespace(
        encode=lambda *args: SimpleNamespace(ids=[1], type_ids=[0], attention_mask=[1])
    )
    session = SimpleNamespace(get_inputs=lambda: [], run=lambda *_: [np.array([next(scores)])])
    monkeypatch.setattr(reranker, "load", lambda: (tok, session))
    a, b = hit("a"), hit("b")
    assert reranker.rerank("query", [a, b]) == [(2, b), (1, a)]
    with pytest.raises(ValueError):
        reranker.rerank("query", [a])


def test_dedup_preserves_conflicts_and_attribution(draft, monkeypatch):
    encoder = SimpleNamespace(encode=lambda text: [1, 0])
    monkeypatch.setattr(embeddings, "get_encoder", lambda _: encoder)
    a = Finding(**draft["findings"][0], reviewers=["security"], citations=[hit("a")])
    b = a.model_copy(
        update=dict(
            title="A single failure point", reviewers=["reliability_cost"], citations=[hit("b")]
        )
    )
    c = b.model_copy(update=dict(recommendation="Keep it as is"))
    assert deduplicate([a, b, c], "minilm") == [a, c]
    assert a.reviewers == ["security", "reliability_cost"]
    assert [ref.chunk_id for ref in a.citations] == ["a", "b"]


@pytest.mark.parametrize(
    "support", ["supported", "partially_supported", "unsupported", "contradicted"]
)
def test_shadow_support_keeps_findings(support, proposal, provider, draft, monkeypatch):
    monkeypatch.setattr(audit_service, "retrieve", lambda *_: ([hit("a")], 3))
    draft["findings"][0]["evidence_ids"] = ["E1"]
    judgment = dict(index=0, grounded=False, support=support, consistent=True)
    provider.outcomes = [
        Completion(json.dumps(draft), 10, 11),
        Completion(json.dumps({"judgments": [judgment]}), 12, 13),
    ]
    request = ArchitectureProposal(**proposal, mode="single_llm_advanced", shadow_verify=True)
    report = asyncio.run(audit_service.run_audit(request, provider, AuditLimits()))
    assert report.findings[0].evidence_status == "citation_validated"
    assert report.verification.judgments[0].model_dump() == judgment
    assert report.metrics.input_tokens == 22 and report.metrics.output_tokens == 24
    assert report.metrics.api_attempts == 2
    assert "shadow_verify" not in provider.calls[0][1]
    assert json.loads(provider.calls[1][1])[0]["passages"] == ["SQL backup"]


@pytest.mark.parametrize(
    "failure", [Completion('{"judgments":[]}'), AuditError(503, "offline"), TimeoutError()]
)
def test_abstention_and_shadow_failure(proposal, provider, draft, monkeypatch, failure):
    monkeypatch.setattr(audit_service, "retrieve", lambda *_: ([], 3))
    draft["findings"][0]["evidence_ids"] = []
    provider.outcomes = [Completion(json.dumps(draft)), failure]
    request = ArchitectureProposal(**proposal, mode="single_llm_advanced", shadow_verify=True)
    report = asyncio.run(audit_service.run_audit(request, provider, AuditLimits()))
    assert report.evidence_gap and len(report.findings) == 1
    assert report.verification.status == "unverified" and report.verification.error
    assert report.metrics.api_attempts == 2


def test_verify_bounds_and_no_citation(provider):
    limits = AuditLimits()
    assert asyncio.run(verify([{"passages": ["x" * 12000]}], provider, limits)).error
    assert not provider.calls
    judgment = dict(index=0, grounded=True, support="supported", consistent=True)
    provider.outcomes = [Completion(json.dumps({"judgments": [judgment]}))]
    result = asyncio.run(verify([{"passages": []}], provider, limits))
    assert result.judgments[0].support == "unverified"
    limits.daily_limit = 1
    assert asyncio.run(verify([{"passages": []}], provider, limits)).attempts == 0
