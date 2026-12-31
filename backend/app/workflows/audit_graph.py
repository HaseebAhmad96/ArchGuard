import asyncio
import logging
from time import monotonic

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from langsmith import tracing_context

from app.agents.definitions import REVIEWERS, VERSION, Reviewer
from app.agents.reviewer import review
from app.core.rate_limits import AuditLimits
from app.core.token_budget import WorkflowBudget
from app.providers.base import AuditError, LLMProvider
from app.schemas.audit import ArchitectureProposal, AuditReport, AuditRunMetrics
from app.services.aggregation import aggregate
from app.workflows.state import Run, State

logger = logging.getLogger(__name__)
DEADLINE = 60


def reviewer_node(role: Reviewer):
    async def node(state: State, runtime: Runtime[Run]) -> State:
        return {"results": [await review(runtime.context, role)]}

    return node


def build_graph():
    builder = StateGraph(State, context_schema=Run)
    for role in REVIEWERS:
        builder.add_node(role.role, reviewer_node(role))
        builder.add_edge(START, role.role)
        builder.add_edge(role.role, END)
    return builder.compile()


GRAPH = build_graph()


async def run_graph(
    proposal: ArchitectureProposal,
    provider: LLMProvider,
    limits: AuditLimits,
    model: str,
    evidence: dict[str, str] | None = None,
) -> AuditReport:
    started = monotonic()
    deadline = asyncio.get_running_loop().time() + DEADLINE
    # Give cancelled branches a short interval to publish their partial results.
    run = Run(proposal, provider, model, WorkflowBudget(limits), deadline - min(0.5, DEADLINE / 5))
    with limits.slot(), tracing_context(enabled=False):
        try:
            async with asyncio.timeout_at(deadline):
                state = await GRAPH.ainvoke({"results": []}, context=run)
        except TimeoutError:
            raise AuditError(504, "workflow_timeout") from None
    by_role = {r.metrics.role: r for r in state["results"]}
    results = [by_role[r.role] for r in REVIEWERS]
    reviewers = [r.metrics for r in results]
    for stats in reviewers:
        logger.info(
            "reviewer=%s status=%s attempts=%d error=%s",
            stats.role,
            stats.status,
            stats.api_attempts,
            stats.error,
        )
    complete = [r for r in results if r.metrics.status == "completed"]
    if not complete:
        failure = next((r for r in results if r.http_status == 429), results[0])
        raise AuditError(
            failure.http_status,
            failure.metrics.error or "audit_failed",
            retry_after=failure.retry_after,
        )
    findings, removed = aggregate(complete)
    if evidence is not None:
        evidence.update(run.evidence)
    candidates = []
    if proposal.advanced:
        from app.services.deduplication import deduplicate

        count = len(findings)
        with limits.slot():
            findings = await asyncio.to_thread(deduplicate, findings, model, candidates)
        removed += count - len(findings)
    questions = list(dict.fromkeys(q for result in complete for q in result.questions))
    missing = [s.role for s in reviewers if s.status != "completed"]
    summary = f"{len(complete)} of {len(results)} reviews completed. {len(findings)} findings."
    if missing:
        summary += " Missing reviews: " + ", ".join(missing) + "."

    def total(field):
        counts = [getattr(s, field) for s in reviewers]
        return None if None in counts else sum(counts)

    metrics = AuditRunMetrics(
        provider=provider.name,
        model=provider.model,
        prompt_version="specialists-v2" if proposal.advanced else VERSION,
        embedding_model=model,
        retrieval_ms=total("retrieval_ms"),
        retrieved_count=total("retrieved_count"),
        included_count=total("included_count"),
        latency_ms=round((monotonic() - started) * 1000),
        api_attempts=run.budget.attempts,
        input_tokens=total("input_tokens"),
        output_tokens=total("output_tokens"),
    )
    logger.info("multi_agent metrics=%s", metrics.model_dump_json())
    return AuditReport(
        mode=proposal.mode,
        evidence_gap=any(not r.metrics.included_count for r in complete),
        status="partial" if missing else "completed",
        reviewers=reviewers,
        summary=summary,
        findings=findings,
        duplicates_removed=removed,
        possible_duplicates=candidates,
        open_questions=questions,
        metrics=metrics,
    )
