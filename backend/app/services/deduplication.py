"""Require agreement on component, action and severity before comparing paraphrases."""

from app.schemas.audit import Finding


def merge(target: Finding, other: Finding) -> None:
    target.reviewers = list(dict.fromkeys(target.reviewers + other.reviewers))
    target.citations = list({c.chunk_id: c for c in target.citations + other.citations}.values())
    if target.citations:
        target.evidence_status = "citation_validated"


def deduplicate(
    items: list[Finding], model: str, candidates: list[tuple[int, int]] | None = None
) -> list[Finding]:
    from app.retrieval.embeddings import get_encoder

    kept = []
    vectors = {}

    def similarity(a, b):
        for title in (a, b):
            if title not in vectors:
                vectors[title] = get_encoder(model).encode(title)
        return sum(x * y for x, y in zip(vectors[a], vectors[b], strict=True))

    for item in items:
        for target in kept:
            if (
                item.severity == target.severity
                and item.category == target.category
                and item.observation == target.observation
                and item.recommendation == target.recommendation
                and item.impact == target.impact
                and item.trade_offs == target.trade_offs
                and item.severity_rationale == target.severity_rationale
            ):
                try:
                    if similarity(item.title, target.title) >= 0.9:
                        merge(target, item)
                        break
                except (ValueError, RuntimeError, OSError):
                    continue
        else:
            kept.append(item)
    if candidates is not None:
        # Index the final report. Keep all wording and provenance for human review.
        for j, right in enumerate(kept):
            for i, left in enumerate(kept[:j]):
                if left.observation != right.observation or left.severity != right.severity:
                    continue
                try:
                    if (
                        similarity(left.title, right.title) >= 0.90
                        and similarity(left.recommendation, right.recommendation) >= 0.65
                    ):
                        candidates.append((i, j))
                except (ValueError, RuntimeError, OSError):
                    continue
    return kept
