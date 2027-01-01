import asyncio
import json
from itertools import permutations

import httpx
import pytest

from app.comparison import similarity
from app.comparison.classification import quantities
from app.comparison.matching import ambiguous, assign
from app.comparison.normalization import normalize
from app.core.rate_limits import AuditLimits
from app.main import app
from app.providers.base import AuditError, Completion
from app.services import comparison_service as service
from evaluation.evaluate_revisions import DATA, events, request, score


def pair(key):
    return request(next(c for c in DATA["cases"] if c["id"] == key))


def post(body):
    async def send():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url="http://test"
        ) as client:
            return await client.post("/api/v1/comparisons", json=body)

    return asyncio.run(send())


def test_openapi_and_default_offline():
    assert "/api/v1/comparisons" in app.openapi()["paths"]
    response = post(pair("password").model_dump(mode="json"))
    assert response.status_code == 200
    report = response.json()
    assert report["metrics"]["api_attempts"] == 0
    assert report["summary"]["resolved"] == 1
    assert report["changes"][0]["current_excerpt"] == "Passwords are hashed with Argon2id."


@pytest.mark.parametrize(
    "key",
    [
        "password",
        "backups",
        "index",
        "tls",
        "lost-backups",
        "lost-index",
        "lost-cookie",
        "lost-orders",
        "partial",
        "silent",
        "negated",
        "omission",
        "conditional",
        "healthy",
    ],
)
def test_unpaired(key):
    expected = next(c["expected"] for c in DATA["cases"] if c["id"] == key)
    assert events(service.compare(pair(key))) == expected


@pytest.mark.parametrize(
    "description",
    [
        "Database backups are not enabled.",
        "Database backups are enabled. Database backups are disabled.",
        "If funding arrives, database backups are enabled.",
        "Database backups are enabled for development only.",
    ],
)
def test_no_unjustified_resolution(description):
    p = pair("backups")
    p.current.proposal.description = description
    assert events(service.compare(p)) == ["0:-:needs_review"]


def test_different_configuration():
    p = pair("backups")
    p.current.report.metrics.model = "other"
    r = service.compare(p)
    assert r.changes[0].status == "needs_review"
    assert "Different" in r.warnings[0]


@pytest.mark.parametrize(
    "problem", ["mode", "excerpt", "too_many", "bad_url", "reference", "evidence"]
)
def test_reject_invalid(problem):
    body = pair("password").model_dump(mode="json")
    r = body["previous"]["report"]
    f = r["findings"][0]
    if problem == "mode":
        r["mode"] = "multi_agent_rag"
    if problem == "excerpt":
        f["observation"] = "private invented content"
    if problem == "too_many":
        r["findings"] *= 7
    if problem == "reference":
        r["possible_duplicates"] = [[0, 7]]
    if problem in {"evidence", "bad_url"}:
        f["evidence_status"] = "citation_validated"
    if problem == "bad_url":
        f["citations"] = [
            dict(
                chunk_id="a",
                document_id="b",
                title="t",
                heading="h",
                url="javascript:alert(1)",
                license="a",
                version="1",
                sha256="x",
            )
        ]
    response = post(body)
    assert response.status_code == 422 and "private invented content" not in response.text


def test_preserve_provenance_and_duplicate_indexes(monkeypatch):
    p = pair("duplicates").model_dump(mode="json")
    old = p["previous"]["report"]
    old["possible_duplicates"] = [[0, 1]]
    f = old["findings"][0]
    f.update(
        evidence_status="citation_validated",
        reviewers=["security"],
        citations=[
            dict(
                chunk_id="a",
                document_id="b",
                title="t",
                heading="h",
                url="https://example.org",
                license="a",
                version="1",
                sha256="x",
            )
        ],
    )
    monkeypatch.setattr(service, "similarities", lambda *_: [[1], [1]])
    first = post(p).json()
    assert first["changes"][0]["previous"]["finding"] == f
    assert first["summary"]["needs_review"] == 3
    assert post(p).json()["changes"] == first["changes"]


def test_assignment_beats_greedy():
    scores = [[0.9, 0.8], [0.88, 0.3]]
    assert assign(scores, 0.6) == {0: 1, 1: 0}
    assert assign([[0.2]], 0.6) == {}
    assert ambiguous([[0.8, 0.81]], 0.6) == ({0}, {0, 1})
    assert ambiguous([[0.7], [0.7]], 0.6) == ({0, 1}, {0})
    for order in permutations(range(3)):
        matrix = [[float(order[i] == j) for j in range(3)] for i in range(3)]
        assert assign(matrix, 0.6) == dict(enumerate(order))


def test_identifiers_and_normalization():
    p = pair("different-key")
    assert not similarity.compatible(p.previous.report.findings[0], p.current.report.findings[0])
    assert normalize("  IS  not   32  ") == "is not 32"
    assert quantities("One server and 1 hour") == quantities("1 VM and 60 minutes")


def test_semantic_and_severity(monkeypatch):
    import numpy as np

    monkeypatch.setattr(similarity, "vectors", lambda fs: np.array([[1.0, 0.0]] * len(fs)))
    assert events(service.compare(pair("rephrased"))) == ["0:0:unresolved"]
    assert events(service.compare(pair("different-key"))) == [
        "0:-:needs_review",
        "-:0:needs_review",
    ]
    assert events(service.compare(pair("duplicates"))) == [
        "0:-:needs_review",
        "1:-:needs_review",
        "-:0:needs_review",
    ]
    assert events(service.compare(pair("severity"))) == ["0:0:needs_review"]
    r = service.compare(pair("budget"))
    assert r.changes[0].severity_change == "decreased" and r.changes[0].status == "changed"
    assert r.requirement_changes["monthly_budget_usd"] == dict(previous=5, current=60)
    assert service.compare(pair("stricter")).changes[0].severity_change == "increased"
    assert events(service.compare(pair("mitigation"))) == ["0:0:changed"]


def test_missing_weights(monkeypatch):
    from app.retrieval import embeddings

    def fail(*args):
        raise FileNotFoundError("private path")

    monkeypatch.setattr(embeddings, "get_encoder", fail)
    response = post(pair("same").model_dump(mode="json"))
    assert response.status_code == 503 and "private path" not in response.text


def advisory(provider, limits=None):
    p = pair("negated")
    p.verify_ambiguous = True
    return asyncio.run(service.run_comparison(p, provider, limits or AuditLimits()))


def test_advice(provider):
    evidence = pair("negated").current.proposal.description
    item = dict(change_index=0, verdict="still_present", excerpt=evidence)
    provider.outcomes = [Completion(json.dumps({"judgments": [item]}), 100, 20)]
    r = advisory(provider)
    assert r.changes[0].advice.excerpt == evidence
    assert r.changes[0].status == "needs_review"
    assert (r.metrics.api_attempts, r.metrics.input_tokens, r.metrics.output_tokens) == (1, 100, 20)
    assert "metrics" not in provider.calls[0][1]


@pytest.mark.parametrize(
    "reply",
    [
        Completion("invalid"),
        Completion('{"judgments":[]}'),
        Completion(
            '{"judgments":[{"change_index":0,"verdict":"possible_fix","excerpt":"made up"}]}'
        ),
        AuditError(429, "provider_rate_limited", retry_after=60),
        TimeoutError(),
    ],
)
def test_advice_failure_keeps_local_result(provider, reply):
    provider.outcomes = [reply]
    result = advisory(provider)
    assert events(result) == ["0:-:needs_review"]
    assert result.metrics.verification == "failed" and len(provider.calls) == 1
    assert result.changes[0].advice is None


def test_live_off_and_quota(provider):
    assert advisory(None).metrics.verification == "unavailable"
    limits = AuditLimits()
    limits.reserve(7999)
    assert advisory(provider, limits).metrics.api_attempts == 0
    assert not provider.calls


def test_benchmark_labels():
    for case in DATA["cases"]:
        p = request(case)
        for i, side in enumerate((p.previous, p.current)):
            indices = [e.split(":")[i] for e in case["expected"]]
            assert sorted(int(k) for k in indices if k != "-") == list(
                range(len(side.report.findings))
            )
    result = score([dict(id="silent", events=["0:-:resolved"], ms=1)])
    assert result["false_rates"] == dict(resolved=1, new=None)
    assert result["matching_f1"] is None


def test_subject_swap():
    p = pair("entities")
    assert not similarity.compatible(p.previous.report.findings[0], p.current.report.findings[0])


def test_verifier_batch_and_no_labels(provider, monkeypatch):
    monkeypatch.setattr(service, "similarities", lambda *_: [[1.0], [1.0]])
    p = pair("duplicates")
    p.verify_ambiguous = True
    items = [dict(change_index=i, verdict="unclear", excerpt="") for i in range(2)]
    provider.outcomes = [Completion(json.dumps({"judgments": items}), 100, 60)]
    r = asyncio.run(service.run_comparison(p, provider, AuditLimits()))
    assert r.metrics.verification == "completed" and r.metrics.api_attempts == 1
    assert r.summary["needs_review"] == 3
    assert all(
        set(j) == {"change_index", "previous", "concern", "current"}
        for j in json.loads(provider.calls[0][1])
    )


def test_model_long_text(monkeypatch):
    from app.retrieval import embeddings

    class Encoder:
        tokenizer = None

        def __init__(self):
            self.tokenizer = self

        def encode(self, text, add_special_tokens=True):
            if not add_special_tokens:
                from types import SimpleNamespace

                return SimpleNamespace(ids=list(text))
            assert len(text) <= 200
            return [1, 0]

        def decode(self, tokens):
            return "".join(tokens)

    monkeypatch.setattr(embeddings, "get_encoder", lambda _: Encoder())
    p = pair("same")
    p.previous.report.findings[0].impact = "x" * 800
    assert events(service.compare(p)) == ["0:0:unresolved"]


def test_example_offline_http(monkeypatch):
    from pathlib import Path

    path = Path(__file__).resolve().parents[1] / "examples" / "comparison.json"
    monkeypatch.setattr(service, "similarities", lambda *_: [[0, 0], [1, 0]])
    response = post(json.loads(path.read_text(encoding="utf8")))
    assert response.status_code == 200
    assert response.json()["summary"] == dict(
        resolved=1, new=1, unresolved=1, changed=0, needs_review=0
    )
