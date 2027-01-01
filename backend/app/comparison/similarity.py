import re
from typing import Literal

import numpy as np

from app.comparison.normalization import identifiers, normalize, representation
from app.providers.base import AuditError
from app.schemas.audit import Finding

Method = Literal["exact", "semantic", "hybrid"]


def different_subjects(a: Finding, b: Finding) -> bool:
    """Catch near-identical titles that swap a repeated component name."""

    def words(text):
        return [w.removesuffix("s") for w in re.findall(r"\w+", normalize(text))]

    old, new = words(a.title), words(b.title)
    if len(old) != len(new) or len(old) < 3:
        return False
    swaps = [(x, y) for x, y in zip(old, new, strict=True) if x != y]
    if len(swaps) != 1:
        return False
    x, y = swaps[0]

    def repeated(term, f):
        return len(term) >= 3 and term in words(f.observation) and term in words(f.recommendation)

    return repeated(x, a) and repeated(y, b)


def compatible(a: Finding, b: Finding) -> bool:
    left, right = identifiers(a), identifiers(b)
    if (left and right and left.isdisjoint(right)) or different_subjects(a, b):
        return False
    return a.category == b.category or {a.category, b.category} == {"database", "scalability"}


def vectors(items: list[Finding]) -> list:
    if not items:
        return []
    from app.retrieval.embeddings import get_encoder

    try:
        encoder = get_encoder("minilm")
        result = []
        for item in items:
            text = representation(item)
            # Average windows so lengthy findings retain their final recommendation.
            ids = encoder.tokenizer.encode(text, add_special_tokens=False).ids
            parts = (
                [text]
                if len(ids) <= 254
                else [encoder.tokenizer.decode(ids[i : i + 200]) for i in range(0, len(ids), 200)]
            )
            v = np.mean([encoder.encode(p) for p in parts], axis=0)
            norm = np.linalg.norm(v)
            if not np.isfinite(norm) or not norm:
                raise ValueError
            result.append(v / norm)
        return result
    except Exception:
        raise AuditError(503, "comparison_model_unavailable") from None


def similarities(old: list[Finding], new: list[Finding], method: Method) -> list[list[float]]:
    if method == "exact":
        return [[float(normalize(a.title) == normalize(b.title)) for b in new] for a in old]
    if not old or not new:
        return [[] for _ in old]
    encoded = vectors(old + new)

    def score(i, a, j, b):
        cosine = float(encoded[i] @ encoded[len(old) + j])
        if method == "semantic":
            return cosine
        if not compatible(a, b):
            return -1.0
        same_observation = normalize(a.observation) == normalize(b.observation)
        same_action = normalize(a.recommendation) == normalize(b.recommendation)
        return min(1.0, cosine + 0.05 * same_observation + 0.05 * same_action)

    return [[score(i, a, j, b) for j, b in enumerate(new)] for i, a in enumerate(old)]
