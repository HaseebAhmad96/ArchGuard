"""Conservative English evidence rules. Unknown remediation stays open for review."""

import re

from app.comparison.normalization import normalize
from app.schemas.audit import Finding
from app.schemas.comparison import Change, ComparisonRequest, Reference, Snapshot
from app.services.validation import SEVERITIES

# Require whole affirmative clauses for both states. Empty or negated statements fail closed.
RULES = (
    (
        "security",
        r"\b(?:passwords?|hash(?:es|ing)?|plaintext)\b",
        r"passwords? (?:are )?(?:stored|saved) in plain ?text",
        r"passwords? (?:are |are now )?hashed (?:with|using) (?:argon2id|bcrypt|scrypt)",
    ),
    (
        "security",
        r"\b(?:logs?|logging)\b",
        r"(?:the )?api logs raw passwords",
        r"(?:the )?api (?:never logs|does not log) (?:raw )?passwords",
    ),
    (
        "security",
        r"\b(?:cookies?|secure)\b",
        r"(?:all )?session cookies (?:lack the secure flag|omit secure|are sent without secure)",
        r"(?:all )?session cookies (?:now )?"
        r"(?:require secure|have the secure flag|use the secure flag)",
    ),
    (
        "reliability",
        r"\b(?:backups?|snapshots?)\b",
        r"(?:database backups are disabled|the database has no backups)",
        r"database backups are (?:now )?enabled",
    ),
    (
        "reliability",
        r"\b(?:orders?)\b",
        r"orders (?:exist only|are stored only) in ram",
        r"orders are (?:now )?(?:persisted|saved) to disk",
    ),
    (
        "reliability",
        r"\b(?:api|instances?)\b",
        r"the api runs on one vm",
        r"the api runs on (?:two|three|[2-9]) independent vms",
    ),
)


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def clause(text: str) -> str:
    return normalize(text).rstrip(".")


def proof(f: Finding, source: Snapshot, other: Snapshot) -> str | None:
    """Look for the explicit opposite of a grounded risk in the other revision."""
    observation = clause(f.observation)
    if observation not in {clause(s) for s in sentences(source.proposal.description)}:
        return None
    rules = list(RULES)
    # A broad observation may support several different claims. Require the topic
    # in the claim itself before treating a safeguard as a remedy.
    subject = normalize(f.title + " " + f.recommendation)
    index = re.fullmatch(r"(?:the )?(\w+) column (?:has no index|is unindexed)", observation)
    if index and f.category in {"database", "scalability"}:
        key = re.escape(index[1])
        rules.append(
            (
                f.category,
                rf"\b{key}\b",
                re.escape(observation),
                rf"(?:(?:the )?{key} column is (?:now )?indexed|we created an index on {key})",
            )
        )
    for category, topic, bad, good in rules:
        if not re.search(topic, subject):
            continue
        if category != f.category or not re.fullmatch(bad, observation):
            continue
        # Reject explicit conflicts or plans rather than counting keyword overlaps.
        other_sentences = sentences(other.proposal.description)
        if any(re.fullmatch(bad, clause(s)) for s in other_sentences):
            return None
        if any(re.fullmatch(good, clause(s)) for s in sentences(source.proposal.description)):
            return None
        for s in other_sentences:
            if re.fullmatch(good, clause(s)):
                return s
    return None


def requirements(pair: ComparisonRequest) -> dict:
    def values(s):
        return (
            s.proposal.requirements.model_dump(exclude_none=True) if s.proposal.requirements else {}
        )

    a, b = values(pair.previous), values(pair.current)
    return {
        k: {"previous": a.get(k), "current": b.get(k)}
        for k in sorted(a.keys() | b.keys())
        if a.get(k) != b.get(k)
    }


def warnings(pair: ComparisonRequest) -> list[str]:
    a, b = pair.previous.report, pair.current.report
    notes = []
    if any(
        r.status == "partial"
        or any(s.status != "completed" for s in r.reviewers)
        or (r.mode.startswith("multi_agent") and len(r.reviewers) != 3)
        for r in (a, b)
    ):
        notes.append("Incomplete reviewer coverage. Confirm unmatched findings manually.")
    if a.mode != b.mode or any(
        getattr(a.metrics, k) != getattr(b.metrics, k)
        for k in ("provider", "model", "embedding_model", "prompt_version")
    ):
        notes.append("Different review configurations. Confirm unmatched findings manually.")
    if (
        pair.previous.proposal.requirements
        and pair.current.proposal.requirements
        and pair.previous.proposal.requirements.application_type
        != pair.current.proposal.requirements.application_type
    ):
        notes.append("Application type differs. Confirm these are revisions of the same system.")
    return notes


RELATED = {
    "security": {"expected_users"},
    "cost": {"monthly_budget_usd", "expected_users"},
    "scalability": {"expected_users", "peak_requests_per_second", "performance_requirements"},
    "database": {"peak_requests_per_second", "performance_requirements"},
    "reliability": {"availability_percent", "performance_requirements"},
}


def quantities(text: str) -> list[tuple[str, float]]:
    numbers = "zero one two three four five six seven eight nine ten".split()
    scales = {"second": 1, "minute": 60, "hour": 3600, "day": 86400}
    values = []
    for number, unit in re.findall(
        r"\b(\d+(?:\.\d+)?|one|two|three|four|five|six|seven|eight|nine|ten)"
        r"\s+(hour|minute|second|day|vm|server)s?\b",
        normalize(text),
    ):
        value = numbers.index(number) if number in numbers else float(number)
        if unit in scales:
            values.append(("duration", value * scales[unit]))
        else:
            values.append(("machines", value))
    return sorted(values)


def classify(
    pair: ComparisonRequest,
    old: Reference | None,
    new: Reference | None,
    blocked: bool,
    delta: dict,
) -> Change:
    a = old.finding if old else None
    b = new.finding if new else None
    change = Change(
        previous=old,
        current=new,
        status="needs_review",
        previous_excerpt=a.observation if a else None,
        current_excerpt=b.observation if b else None,
        reason="No explicit evidence of a state change. A missing finding is inconclusive.",
    )
    if a and b:
        difference = SEVERITIES.index(b.severity) - SEVERITIES.index(a.severity)
        change.severity_change = (
            "increased" if difference < 0 else "decreased" if difference > 0 else "unchanged"
        )
        if proof(a, pair.previous, pair.current) or proof(b, pair.current, pair.previous):
            change.reason = "The proposal and a matched finding disagree about remediation."
            return change
        relevant = sorted(
            k for k in RELATED[a.category].intersection(delta) if None not in delta[k].values()
        )

        before, after = quantities(a.observation), quantities(b.observation)
        comparable = before and [k for k, _ in before] == [k for k, _ in after]
        if relevant or (comparable and before != after):
            change.status = "changed"
            change.reason = (
                "Matched concern with a changed constraint: " + ", ".join(relevant)
                if relevant
                else "Matched concern with a different stated duration or capacity."
            )
        elif difference:
            change.reason = (
                "Severity differs without a confirmed material change. Compare both rationales."
            )
        else:
            change.status = "unresolved"
            change.reason = "Both reviews report the same concern. Check the paired observations."
        return change
    if blocked:
        change.reason = (
            "Ambiguous identity or incompatible coverage prevents a definitive classification."
        )
        return change
    if a:
        evidence = proof(a, pair.previous, pair.current)
        if evidence:
            change.status = "resolved"
            change.current_excerpt = evidence
            change.reason = "The revision explicitly addresses the earlier observation."
    elif b:
        evidence = proof(b, pair.current, pair.previous)
        if evidence:
            change.status = "new"
            change.previous_excerpt = evidence
            change.reason = "The previous design explicitly had the safeguard now missing."
    return change
