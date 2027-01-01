"""Comparison contracts for untrusted, client-supplied audit snapshots."""

from typing import Literal

from pydantic import Field, field_validator, model_validator

from app.schemas.audit import ArchitectureProposal, AuditReport, Finding, StrictModel

Status = Literal["resolved", "unresolved", "changed", "new", "needs_review"]
STATUSES = ("resolved", "unresolved", "changed", "new", "needs_review")


class SubmittedReport(AuditReport):
    findings: list[Finding] = Field(max_length=6)
    summary: str = Field(min_length=1, max_length=1000)
    open_questions: list[str] = Field(max_length=6)
    possible_duplicates: list[tuple[int, int]] = Field(default_factory=list, max_length=15)

    @field_validator("possible_duplicates", mode="before")
    @classmethod
    def json_pairs(cls, value):
        # JSON arrays from an exported report arrive as lists in FastAPI strict mode.
        return (
            [tuple(p) if isinstance(p, list) else p for p in value]
            if isinstance(value, list)
            else value
        )


class Snapshot(StrictModel):
    proposal: ArchitectureProposal
    report: SubmittedReport

    @model_validator(mode="after")
    def check(self):
        r = self.report
        if self.proposal.mode != r.mode:
            raise ValueError("Proposal and report modes must match")
        if len(r.reviewers) > 3 or len({s.role for s in r.reviewers}) != len(r.reviewers):
            raise ValueError("Invalid reviewer list")
        if any(not 0 <= a < b < len(r.findings) for a, b in r.possible_duplicates):
            raise ValueError("Invalid duplicate reference")
        if len(r.model_dump_json().encode()) > 128000:
            raise ValueError("Report too large")
        for f in r.findings:
            if f.observation not in self.proposal.description:
                raise ValueError("Observation absent from proposal")
            if bool(f.citations) != (f.evidence_status == "citation_validated"):
                raise ValueError("Inconsistent citation metadata")
            if len(f.reviewers) > 3 or len(set(f.reviewers)) != len(f.reviewers):
                raise ValueError("Invalid attribution")
            if any(not c.url.startswith("https://") for c in f.citations):
                raise ValueError("Expected HTTPS citation")
        return self


class ComparisonRequest(StrictModel):
    previous: Snapshot
    current: Snapshot
    verify_ambiguous: bool = False


class Reference(StrictModel):
    id: str
    index: int
    finding: Finding


class Advice(StrictModel):
    change_index: int
    verdict: Literal["possible_fix", "still_present", "unclear"]
    excerpt: str


class AdviceBatch(StrictModel):
    judgments: list[Advice]


class Change(StrictModel):
    previous: Reference | None
    current: Reference | None
    status: Status
    reason: str
    previous_excerpt: str | None
    current_excerpt: str | None
    severity_change: Literal["increased", "decreased", "unchanged"] | None = None
    advice: Advice | None = None


class ComparisonMetrics(StrictModel):
    comparison_latency_ms: int = 0
    api_attempts: int = 0
    input_tokens: int | None = 0
    output_tokens: int | None = 0
    verification: Literal[
        "off", "not_applicable", "unavailable", "completed", "failed", "over_budget"
    ] = "off"


class ComparisonReport(StrictModel):
    summary: dict[str, int]
    changes: list[Change]
    requirement_changes: dict[str, dict]
    warnings: list[str]
    metrics: ComparisonMetrics
