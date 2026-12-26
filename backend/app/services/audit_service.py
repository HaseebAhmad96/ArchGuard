import asyncio
import json
import logging
from time import monotonic

from pydantic import ValidationError

from app.core.rate_limits import AuditLimits
from app.prompts.architecture_review import PROMPT_VERSION, SYSTEM_PROMPT
from app.prompts.rag_review import PROMPT, VERSION
from app.providers.base import AuditError, Completion, LLMProvider, TransientError
from app.retrieval.citations import resolve
from app.retrieval.context_builder import MAX_INPUT_TOKENS, RAG_SCHEMA, estimate, pack
from app.retrieval.retriever import retrieve
from app.schemas.audit import (
    ArchitectureProposal,
    AuditReport,
    AuditRunMetrics,
    ReferencedDraft,
    ReviewDraft,
)

logger = logging.getLogger(__name__)
REVIEW_SCHEMA = ReviewDraft.model_json_schema()
AUDIT_TIMEOUT = 30
SEVERITIES = ("critical", "high", "medium", "low")


def build_input(proposal: ArchitectureProposal) -> str:
    user = proposal.model_dump_json(exclude_none=True, exclude={"mode"})
    # Conservative estimate for English prose and JSON. Include schema and
    # framing overhead. Actual token usage always comes from the provider.
    prompt = SYSTEM_PROMPT + user + json.dumps(REVIEW_SCHEMA)
    if estimate(prompt) + 128 > MAX_INPUT_TOKENS:
        raise AuditError(422, "input_budget_exceeded")
    return user


def validate_review(content: str, description: str, rag: bool = False) -> ReviewDraft:
    try:
        draft = (ReferencedDraft if rag else ReviewDraft).model_validate_json(content)
    except ValidationError:
        raise AuditError(502, "invalid_provider_response") from None
    if any(item.observation not in description for item in draft.findings):
        raise AuditError(502, "ungrounded_observation")
    return draft


async def run_audit(
    proposal: ArchitectureProposal,
    provider: LLMProvider,
    limits: AuditLimits,
    model: str = "minilm",
) -> AuditReport:
    started = monotonic()
    attempts = 0
    completion: Completion | None = None
    outcome = "cancelled"
    rag = proposal.mode == "single_llm_rag"
    system, schema = (PROMPT, RAG_SCHEMA) if rag else (SYSTEM_PROMPT, REVIEW_SCHEMA)
    passages = {}
    hits = []
    retrieval_ms = None
    try:
        user = build_input(proposal)
        with limits.slot():
            async with asyncio.timeout(AUDIT_TIMEOUT):
                if rag:
                    hits, retrieval_ms = await asyncio.to_thread(retrieve, proposal, model)
                    user, passages = pack(user, hits)
                for attempt in range(2):
                    limits.reserve()
                    attempts += 1
                    try:
                        completion = await provider.generate(system, user, schema)
                        break
                    except TransientError:
                        if attempt == 1:
                            raise
                        await asyncio.sleep(0.5)

            if completion is None:
                raise AuditError(502, "invalid_provider_response")
            draft = validate_review(completion.content, proposal.description, rag)
            findings = [resolve(item, passages) for item in draft.findings]
            outcome = "completed"
    except TimeoutError:
        outcome = "audit_timeout"
        raise AuditError(504, outcome) from None
    except AuditError as error:
        outcome = error.code
        if error.code == "provider_rate_limited" and error.retry_after:
            limits.defer(error.retry_after)
        raise
    finally:
        metrics = AuditRunMetrics(
            provider=provider.name,
            model=provider.model,
            prompt_version=VERSION if rag else PROMPT_VERSION,
            embedding_model=model if rag else None,
            retrieval_ms=retrieval_ms,
            retrieved_count=len(hits) if rag else None,
            included_count=len(passages) if rag else None,
            latency_ms=round((monotonic() - started) * 1000),
            api_attempts=attempts,
            input_tokens=completion.input_tokens if completion else None,
            output_tokens=completion.output_tokens if completion else None,
        )
        logger.info("audit outcome=%s metrics=%s", outcome, metrics.model_dump_json())

    ordered = sorted(findings, key=lambda finding: SEVERITIES.index(finding.severity))
    return AuditReport(
        mode=proposal.mode,
        summary=draft.summary,
        findings=ordered,
        open_questions=draft.open_questions,
        metrics=metrics,
    )
