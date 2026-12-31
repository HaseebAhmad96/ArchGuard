from typing import Literal

from pydantic import BaseModel, ConfigDict

Support = Literal["supported", "partially_supported", "unsupported", "contradicted", "unverified"]


class Judgment(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    index: int
    grounded: bool
    support: Support
    consistent: bool


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    judgments: list[Judgment]


class Shadow(BaseModel):
    status: Literal["completed", "unverified"] = "unverified"
    judgments: list[Judgment]
    error: str | None = None
    attempts: int = 0
    latency_ms: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
