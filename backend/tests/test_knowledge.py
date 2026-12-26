import hashlib
import json
import os

import pytest
from tokenizers import Tokenizer, models, pre_tokenizers

from app.db.repository import connect, migrate, replace_document, search, store_vectors
from app.retrieval.embeddings import Encoder
from evaluation.evaluate_retrieval import score
from ingestion.chunker import chunks
from scripts.download_sources import MANIFEST


def test_metrics_use_distinct_documents_at_chunk_ranks():
    scores = score(["a", "b"], ["c", "b", "b", "a"])
    assert scores == dict(recall_1=0, recall_3=0.5, recall_5=1, rr=0.5)
    assert score([], ["x"]) is None


def test_long_query_is_rejected_before_inference():
    encoder = Encoder.__new__(Encoder)
    encoder.model = "minilm"
    encoder.limit = 256
    encoder.tokenizer = Tokenizer(models.WordLevel({"?": 0}, unk_token="?"))
    encoder.tokenizer.pre_tokenizer = pre_tokenizers.Whitespace()
    with pytest.raises(ValueError, match="embedding_input_too_long"):
        encoder.encode("word " * 257, query=True)


def test_manifest():
    sources = json.loads(MANIFEST.read_text())
    assert len({s["id"] for s in sources}) == len(sources) >= 15
    for s in sources:
        assert s["version"] and len(bytes.fromhex(s["sha256"])) == 32
        assert s["license"] in {"CC BY-SA 4.0", "CC BY 4.0", "PostgreSQL"}


@pytest.mark.parametrize(
    "raw", ["# Title\n\nHello\n\n## Chapter\n\n", "<h2>Title</h2><p>Hello</p><h3>Chapter</h3><p>"]
)
def test_stable_chunks_and_overlap(raw):
    tok = Tokenizer(models.WordLevel({"?": 0}, unk_token="?"))
    tok.pre_tokenizer = pre_tokenizers.Whitespace()
    source = {"title": "Test", "id": "pg-test" if raw.startswith("<") else "test"}
    text = raw + " ".join("token" + str(i) for i in range(600))
    result = list(chunks(text, source, tok))
    assert result == list(chunks(text, source, tok))
    assert result[0][2] == "Title"
    assert len(result) == 4
    assert result[1][3].split()[-40:] == result[2][3].split()[:40]
    assert result[-1][3].endswith("token599")
    assert all(r[4] <= 256 for r in result)


@pytest.mark.skipif(os.getenv("TEST_POSTGRES") != "1", reason="Requires local pgvector")
def test_pgvector_idempotent_and_changed_document():
    source = dict(
        id="integration-test",
        version="1",
        title="Fixture",
        license="test",
        url="https://example.org",
        sha256=hashlib.sha256(b"test").hexdigest(),
    )
    with connect() as db:
        migrate(db)
        row = ("fixture-a", source["id"], "heading", "text", 1)
        vector = [1.0] + [0.0] * 383
        for _ in range(2):
            replace_document(db, source, [row])
            store_vectors(db, "bge", [(row[0], vector)])
        assert search(db, "bge", vector)[0].chunk_id == row[0]
        assert not any(p.chunk_id == row[0] for p in search(db, "minilm", vector))
        replace_document(db, source, [("fixture-b", source["id"], "heading", "updated", 1)])
        assert db.execute(
            "SELECT count(*) FROM archguard.embeddings WHERE chunk_id=%s", (row[0],)
        ).fetchone() == (0,)
        db.rollback()
