import pytest

from evaluation.score_advanced import evidence_summary, load, verification_summary


def test_missing_batch_is_not_counted_as_correct():
    cases = load("verification_cases.json")
    result = verification_summary([{"error": "timeout"}] * 6, cases)
    assert result["total"] == 30
    assert result["correct"] == result["scored"] == 0


def test_reject_incomplete_batch():
    with pytest.raises(ValueError, match="Incomplete judgments"):
        verification_summary([{"error": None, "judgments": []}], [{}] * 5)


def test_citation_and_full_support_are_separate():
    rows = [
        {
            "findings": [
                {"sources": ["a", "b"], "accurate": [True, False], "fully_supported": False},
                {"sources": []},
            ]
        }
    ]
    assert evidence_summary(rows) == dict(cited=1, citations=2, accurate=1, fully_supported=0)
    rows[0]["findings"][0]["accurate"].pop()
    with pytest.raises(ValueError, match="Missing citation"):
        evidence_summary(rows)


def test_retrieval_artifacts_match_fixture_size():
    cases = load("advanced_retrieval_cases.json")
    assert len({c["query"] for c in cases}) == len(cases) >= 40
    for key in "ABCDEF":
        rows = load(f"results/hybrid_{key}.json")["rows"]
        for row, _ in zip(rows, cases, strict=True):
            assert len(set(row["ids"])) == len(row["ids"]) <= 5
            assert len(row["packed"]) <= 3 and set(row["packed"]) <= set(row["ids"])
            assert len(row["logits"]) == len(row["ids"])


def test_comparison_records_internal_failure(tmp_path, monkeypatch):
    import asyncio
    import json
    from contextlib import asynccontextmanager

    from fastapi import FastAPI

    from app.core.rate_limits import AuditLimits
    from evaluation import compare_advanced

    @asynccontextmanager
    async def lifespan(app):
        yield

    fake = FastAPI(lifespan=lifespan)
    fake.state.provider = object()
    fake.state.audit_limits = AuditLimits()

    @fake.post("/api/v1/audits")
    async def fail():
        raise ValueError("private diagnostics")

    monkeypatch.setattr(compare_advanced, "app", fake)
    monkeypatch.chdir(tmp_path)
    cache = tmp_path / ".cache"
    cache.mkdir()
    (cache / "verification.jsonl").write_text('{"error":null}\n' * 6)

    async def skip(delay):
        pass

    monkeypatch.setattr(compare_advanced.asyncio, "sleep", skip)
    asyncio.run(compare_advanced.main())
    row = json.loads((cache / "advanced.jsonl").read_text())
    assert row["http"] == 500 and row["report"] == {"detail": "internal_error"}
