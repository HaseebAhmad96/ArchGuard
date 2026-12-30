from app.schemas.audit import Finding, ReviewFinding
from app.services.validation import SEVERITIES
from app.workflows.state import ReviewResult


def aggregate(results: list[ReviewResult]) -> tuple[list[Finding], int]:
    """Merge equivalent text only. Keep conflicting severity or recommendations separate."""
    unique = {}
    removed = 0
    for result in results:
        for item in result.findings:
            key = tuple(" ".join(getattr(item, f).split()) for f in ReviewFinding.model_fields)
            if key not in unique:
                unique[key] = item.model_copy(deep=True)
                continue
            removed += 1
            target = unique[key]
            target.reviewers = list(dict.fromkeys(target.reviewers + item.reviewers))
            target.citations = list(
                {c.chunk_id: c for c in target.citations + item.citations}.values()
            )
            if target.citations:
                target.evidence_status = "citation_validated"
    return sorted(unique.values(), key=lambda f: SEVERITIES.index(f.severity)), removed
