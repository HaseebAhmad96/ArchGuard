import asyncio
import operator
from dataclasses import dataclass, field
from typing import Annotated, TypedDict

from app.agents.definitions import REVIEWERS
from app.core.token_budget import WorkflowBudget
from app.providers.base import LLMProvider
from app.schemas.audit import ArchitectureProposal, Finding
from app.schemas.reviewer import ReviewerMetrics


@dataclass
class ReviewResult:
    metrics: ReviewerMetrics
    findings: list[Finding] = field(default_factory=list)
    questions: list[str] = field(default_factory=list)
    http_status: int = 200
    retry_after: int | None = None


@dataclass
class Run:
    proposal: ArchitectureProposal
    provider: LLMProvider
    model: str
    budget: WorkflowBudget
    deadline: float
    evidence: dict[str, str] = field(default_factory=dict)
    slots: asyncio.Semaphore = field(default_factory=lambda: asyncio.Semaphore(2))
    retrieval_lock: asyncio.Lock = field(default_factory=asyncio.Lock)
    pending: set[str] = field(default_factory=lambda: {role.role for role in REVIEWERS})
    initial_done: asyncio.Event = field(default_factory=asyncio.Event)

    def finish_initial(self, role: str) -> None:
        self.pending.discard(role)
        if not self.pending:
            self.initial_done.set()


class State(TypedDict):
    results: Annotated[list[ReviewResult], operator.add]
