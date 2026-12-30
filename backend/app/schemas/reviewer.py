from typing import Literal

from pydantic import BaseModel, ConfigDict

Role = Literal["security", "scalability_database", "reliability_cost"]


class ReviewerMetrics(BaseModel):
    model_config = ConfigDict(extra="forbid")
    role: Role
    status: Literal["completed", "failed", "skipped"] = "skipped"
    error: str | None = None
    api_attempts: int = 0
    latency_ms: int = 0
    retrieval_ms: int = 0
    retrieved_count: int = 0
    included_count: int = 0
    input_tokens: int | None = 0
    output_tokens: int | None = 0
    summary: str | None = None
