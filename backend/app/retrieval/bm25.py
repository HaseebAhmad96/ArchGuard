import math
import re
from collections import Counter, defaultdict
from functools import lru_cache

from app.schemas.evidence import Passage


def terms(text: str) -> list[str]:
    return re.findall(r"\w+", text.casefold())


class BM25:
    def __init__(self, passages: list[Passage]):
        self.postings = defaultdict(list)
        self.size = len(passages)
        total = 0
        for passage in passages:
            words = terms(passage.heading + " " + passage.content)
            total += len(words)
            for word, count in Counter(words).items():
                self.postings[word].append((passage, count, len(words)))
        self.average = total / max(1, self.size) or 1

    def search(self, query: str, sources: tuple[str, ...] = (), limit: int = 10) -> list[Passage]:
        scores = Counter()
        hits = {}
        for word in dict.fromkeys(terms(query)):
            matches = self.postings.get(word, ())
            idf = math.log1p((self.size - len(matches) + 0.5) / (len(matches) + 0.5))
            for passage, count, length in matches:
                if sources and passage.document_id.partition("-")[0] not in sources:
                    continue
                hits[passage.chunk_id] = passage
                scores[passage.chunk_id] += (
                    idf * count * 2.2 / (count + 1.2 * (0.25 + 0.75 * length / self.average))
                )
        return [hits[key] for key in sorted(scores, key=lambda k: (-scores[k], k))[:limit]]


@lru_cache(maxsize=1)
def index(revision: str) -> BM25:
    """The revision is the cache key. Ingestion runs offline between audits."""
    from app.db.repository import corpus

    return BM25(corpus())
