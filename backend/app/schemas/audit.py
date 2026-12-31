from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.schemas.evidence import Citation
from app.schemas.reviewer import ReviewerMetrics, Role
from app.schemas.verification import Shadow

Mode = Literal[
    "single_llm", "single_llm_rag", "multi_agent_rag", "single_llm_advanced", "multi_agent_advanced"
]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)


ShortText = Annotated[str, StringConstraints(min_length=1, max_length=100)]


class ArchitectureRequirements(StrictModel):
    application_type: ShortText | None = None
    expected_users: int | None = Field(default=None, ge=0)
    peak_requests_per_second: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    availability_percent: float | None = Field(default=None, gt=0, le=100, allow_inf_nan=False)
    monthly_budget_usd: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    technology_stack: list[ShortText] | None = Field(default=None, max_length=20)
    performance_requirements: str | None = Field(default=None, min_length=1, max_length=500)


class ArchitectureProposal(StrictModel):
    shadow_verify: bool = Field(default=False, exclude=True)

    @property
    def advanced(self) -> bool:
        return self.mode in ("single_llm_advanced", "multi_agent_advanced")

    mode: Mode = "single_llm"
    description: str = Field(min_length=1, max_length=6000)
    requirements: ArchitectureRequirements | None = None


# Keep provider-facing JSON Schema within Groq's strict subset. Enforce text
# and list bounds locally, including when a provider returns unexpected output.
class ReviewFinding(StrictModel):
    category: Literal["security", "scalability", "database", "reliability", "cost"]
    severity: Literal["critical", "high", "medium", "low"]
    title: str
    observation: str
    severity_rationale: str
    impact: str
    recommendation: str
    trade_offs: str

    @field_validator(
        "title", "observation", "severity_rationale", "impact", "recommendation", "trade_offs"
    )
    @classmethod
    def check_text(cls, value: str) -> str:
        if not value or len(value) > 800:
            raise ValueError("Expected 1 to 800 characters")
        return value


class ReviewDraft(StrictModel):
    summary: str
    findings: list[ReviewFinding]
    open_questions: list[str]

    @field_validator("summary")
    @classmethod
    def check_summary(cls, value: str) -> str:
        if not value or len(value) > 1000:
            raise ValueError("Invalid summary length")
        return value

    @field_validator("findings")
    @classmethod
    def check_findings(cls, values: list[ReviewFinding]) -> list[ReviewFinding]:
        if len(values) > 5:
            raise ValueError("Too many findings")
        return values

    @field_validator("open_questions")
    @classmethod
    def check_questions(cls, values: list[str]) -> list[str]:
        if len(values) > 5 or any(not item or len(item) > 400 for item in values):
            raise ValueError("Invalid questions")
        return values


class ReferencedFinding(ReviewFinding):
    evidence_ids: list[str]


class ReferencedDraft(ReviewDraft):
    findings: list[ReferencedFinding]


class Finding(ReviewFinding):
    reviewers: list[Role] = Field(default_factory=list)
    evidence_status: Literal["unverified", "citation_validated"] = "unverified"
    citations: list[Citation] = Field(default_factory=list, max_length=9)


class AuditRunMetrics(StrictModel):
    embedding_model: str | None = None
    retrieval_ms: int | None = None
    retrieved_count: int | None = None
    included_count: int | None = None
    provider: str
    model: str
    prompt_version: str
    latency_ms: int
    api_attempts: int
    input_tokens: int | None
    output_tokens: int | None


class AuditReport(StrictModel):
    verification: Shadow | None = None
    evidence_gap: bool = False
    mode: Mode = "single_llm"
    status: Literal["completed", "partial"] = "completed"
    reviewers: list[ReviewerMetrics] = Field(default_factory=list)
    duplicates_removed: int = 0
    possible_duplicates: list[tuple[int, int]] = Field(default_factory=list)
    summary: str
    findings: list[Finding]
    open_questions: list[str]
    metrics: AuditRunMetrics
