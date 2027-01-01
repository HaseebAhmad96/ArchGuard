import asyncio
from time import monotonic

from app.comparison.classification import classify, requirements, warnings
from app.comparison.matching import ambiguous, assign
from app.comparison.normalization import reference
from app.comparison.similarity import Method, similarities
from app.comparison.verification import verify
from app.core.rate_limits import AuditLimits
from app.providers.base import LLMProvider
from app.schemas.comparison import STATUSES, ComparisonMetrics, ComparisonReport, ComparisonRequest

THRESHOLD = 0.60


def compare(
    pair: ComparisonRequest, method: Method = "hybrid", threshold: float = THRESHOLD
) -> ComparisonReport:
    old, new = pair.previous.report, pair.current.report
    matrix = similarities(old.findings, new.findings, method)
    notes = warnings(pair)
    delta = requirements(pair)
    blocked_old, blocked_new = set(), set()
    if method == "hybrid":
        blocked_old, blocked_new = ambiguous(matrix, threshold)
        for report, indices in ((old, blocked_old), (new, blocked_new)):
            for x, y in report.possible_duplicates:
                indices.update((x, y))
        for i, row in enumerate(matrix):
            for j in range(len(row)):
                if i in blocked_old or j in blocked_new:
                    row[j] = -1.0
    links = assign(matrix, threshold)
    left = [reference(i, f) for i, f in enumerate(old.findings)]
    right = [reference(i, f) for i, f in enumerate(new.findings)]
    changes = []
    for i, item in enumerate(left):
        match = right[links[i]] if i in links else None
        changes.append(classify(pair, item, match, bool(notes or i in blocked_old), delta))
    for j, item in enumerate(right):
        if j not in links.values():
            changes.append(classify(pair, None, item, bool(notes or j in blocked_new), delta))
    if blocked_old or blocked_new:
        notes.append("Possible duplicate, split or merge. Related findings remain separate.")
    notes.append("Submitted reports and citation provenance are not authenticated.")
    return ComparisonReport(
        changes=changes,
        warnings=notes,
        requirement_changes=delta,
        summary={k: sum(c.status == k for c in changes) for k in STATUSES},
        metrics=ComparisonMetrics(),
    )


async def run_comparison(
    pair: ComparisonRequest, provider: LLMProvider | None, limits: AuditLimits
) -> ComparisonReport:
    started = monotonic()
    with limits.slot():
        report = await asyncio.to_thread(compare, pair)
        if pair.verify_ambiguous:
            await verify(pair, report, provider, limits)
    report.metrics.comparison_latency_ms = round((monotonic() - started) * 1000)
    return report
