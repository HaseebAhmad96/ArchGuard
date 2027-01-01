from collections import Counter

from app.schemas.evidence import Passage


def fuse(*lists: list[Passage], limit: int = 10) -> list[Passage]:
    hits = {}
    scores = Counter()
    for ranking in lists:
        seen = set()
        for rank, hit in enumerate(ranking, 1):
            if hit.chunk_id not in seen:
                hits[hit.chunk_id] = hit
                scores[hit.chunk_id] += 1 / (60 + rank)
                seen.add(hit.chunk_id)
    return [hits[key] for key in sorted(hits, key=lambda k: (-scores[k], k))[:limit]]
