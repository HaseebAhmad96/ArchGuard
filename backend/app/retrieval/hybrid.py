from typing import Literal

import psycopg

from app.db.repository import revision, search
from app.providers.base import AuditError
from app.retrieval.bm25 import index
from app.retrieval.embeddings import get_encoder
from app.retrieval.fusion import fuse
from app.retrieval.reranker import rerank
from app.schemas.evidence import Passage


def rank(
    db: psycopg.Connection,
    query: str,
    model: str,
    sources: tuple[str, ...] = (),
    *,
    method: Literal["hybrid", "keyword", "dense"] = "hybrid",
    rescore: bool = False,
) -> list[tuple[float | None, Passage]]:
    hits: list[Passage] = []
    if method != "keyword":
        vector = get_encoder(model).encode(query, query=True)
        hits = search(db, model, vector, sources, limit=10)
        if not hits:
            raise AuditError(503, "empty_index")
    if method != "dense":
        lexical = index(revision(db)).search(query, sources)
        hits = lexical if method == "keyword" else fuse(hits, lexical)
    if rescore:
        return rerank(query, hits)
    return [(None, hit) for hit in hits]
