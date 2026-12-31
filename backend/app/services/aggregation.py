from app.schemas.audit import Finding, ReviewFinding
from app.services.deduplication import merge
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
            merge(unique[key], item)
    return sorted(unique.values(), key=lambda f: SEVERITIES.index(f.severity)), removed
