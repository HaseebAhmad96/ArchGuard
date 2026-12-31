import asyncio
import json
import math
from time import monotonic

from app.agents.definitions import Reviewer
from app.core.token_budget import INPUT_CAP, INPUT_TARGET, OUTPUT_CAP
from app.providers.base import AuditError, TransientError
from app.retrieval.citations import resolve
from app.retrieval.context_builder import RAG_SCHEMA, estimate, pack
from app.retrieval.retriever import retrieve
from app.schemas.evidence import Passage
from app.schemas.reviewer import ReviewerMetrics
from app.services.validation import validate_review
from app.workflows.state import ReviewResult, Run


def prepare(run: Run, role: Reviewer, hits: list[Passage]) -> tuple[str, dict[str, Passage], int]:
    user = run.proposal.model_dump_json(exclude_none=True, exclude={"mode"})
    for budget in (INPUT_TARGET, INPUT_CAP):
        try:
            message, passages = pack(
                user, hits, system=role.prompt, schema=RAG_SCHEMA, budget=budget
            )
            tokens = math.ceil(estimate(role.prompt + message + json.dumps(RAG_SCHEMA))) + 128
            return message, passages, tokens
        except AuditError as error:
            if error.code != "evidence_budget_exceeded":
                raise
    raise AuditError(422, "evidence_budget_exceeded")


async def review(run: Run, role: Reviewer) -> ReviewResult:
    started = monotonic()
    if run.proposal.advanced:
        from dataclasses import replace

        role = replace(role, strict=True)
    stats = ReviewerMetrics(role=role.role)
    result = ReviewResult(stats)
    try:
        async with asyncio.timeout_at(run.deadline):
            if run.budget.stopped:
                raise run.budget.stopped
            # Serialize CPU work to avoid two concurrent cold model loads.
            async with run.retrieval_lock:
                hits, stats.retrieval_ms = await asyncio.to_thread(
                    retrieve, run.proposal, run.model, role.focus, role.sources
                )
            stats.retrieved_count = len(hits)
            message, passages, tokens = prepare(run, role, hits)
            stats.included_count = len(passages)
            for attempt in range(2):
                if asyncio.get_running_loop().time() >= run.deadline:
                    raise TimeoutError
                try:
                    async with run.slots:
                        reservation = run.budget.reserve(tokens, retry=bool(attempt))
                        stats.api_attempts += 1
                        stats.input_tokens = stats.output_tokens = None
                        completion = await run.provider.generate(
                            role.prompt, message, RAG_SCHEMA, max_tokens=OUTPUT_CAP
                        )
                    break
                except TransientError:
                    if attempt or run.budget.retried:
                        raise
                    # Give every role its first opportunity before spending spare capacity.
                    run.finish_initial(role.role)
                    await asyncio.sleep(0.5)
                    await run.initial_done.wait()
            reservation.settle(completion.input_tokens, completion.output_tokens)
            if stats.api_attempts == 1:
                stats.input_tokens = completion.input_tokens
                stats.output_tokens = completion.output_tokens
            draft = validate_review(completion.content, run.proposal.description, True)
            if (
                len(draft.findings) > 2
                or len(draft.open_questions) > 2
                or any(item.category not in role.categories for item in draft.findings)
            ):
                raise AuditError(502, "invalid_reviewer_scope")
            findings = [resolve(item, passages) for item in draft.findings]
            for finding in findings:
                finding.reviewers = [role.role]
            result.findings = findings
            run.evidence.update({p.chunk_id: p.content for p in passages.values()})
            result.questions = draft.open_questions
            stats.status = "completed"
            stats.summary = draft.summary
    except TimeoutError:
        stats.error = "workflow_timeout"
        result.http_status = 504
    except AuditError as error:
        stats.error = error.code
        result.http_status = error.status
        result.retry_after = error.retry_after
        if error.code in ("provider_rate_limited", "provider_access_denied"):
            run.budget.stop(error)
    finally:
        run.finish_initial(role.role)
        stats.latency_ms = round((monotonic() - started) * 1000)
    if stats.error and stats.api_attempts:
        stats.status = "failed"
    return result
