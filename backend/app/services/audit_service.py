import asyncio
import json
import logging
from time import monotonic

from pydantic import ValidationError

from app.core.rate_limits import AuditLimits
from app.prompts.architecture_review import PROMPT_VERSION, SYSTEM_PROMPT
from app.providers.base import AuditError, Completion, LLMProvider, TransientError
from app.schemas.audit import (
    ArchitectureProposal,
    AuditReport,
    AuditRunMetrics,
    Finding,
    ReviewDraft,
)

logger = logging.getLogger(__name__)
REVIEW_SCHEMA = ReviewDraft.model_json_schema()
AUDIT_TIMEOUT = 30
MAX_INPUT_TOKENS = 4000
SEVERITIES = ("critical", "high", "medium", "low")


def build_input(proposal: ArchitectureProposal) -> str:
    user = proposal.model_dump_json(exclude_none=True)
    # Conservative estimate for English prose and JSON. Include schema and
    # framing overhead. Actual token usage always comes from the provider.
    prompt = SYSTEM_PROMPT + user + json.dumps(REVIEW_SCHEMA)
    ascii_bytes = len(prompt.encode("ascii", errors="ignore"))
    other_bytes = len(prompt.encode()) - ascii_bytes
    if ascii_bytes / 2.5 + other_bytes + 128 > MAX_INPUT_TOKENS:
        raise AuditError(422, "input_budget_exceeded")
    return user


def validate_review(content: str, description: str) -> ReviewDraft:
    try:
        draft = ReviewDraft.model_validate_json(content)
    except ValidationError:
        raise AuditError(502, "invalid_provider_response") from None
    if any(item.observation not in description for item in draft.findings):
        raise AuditError(502, "ungrounded_observation")
    return draft


async def run_audit(
    proposal: ArchitectureProposal, provider: LLMProvider, limits: AuditLimits
) -> AuditReport:
    started = monotonic()
    attempts = 0
    completion: Completion | None = None
    outcome = "cancelled"
    try:
        user = build_input(proposal)
        with limits.slot():
            async with asyncio.timeout(AUDIT_TIMEOUT):
                for attempt in range(2):
                    limits.reserve()
                    attempts += 1
                    try:
                        completion = await provider.generate(SYSTEM_PROMPT, user, REVIEW_SCHEMA)
                        break
                    except TransientError:
                        if attempt == 1:
                            raise
                        await asyncio.sleep(0.5)

            if completion is None:
                raise AuditError(502, "invalid_provider_response")
            draft = validate_review(completion.content, proposal.description)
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
            prompt_version=PROMPT_VERSION,
            latency_ms=round((monotonic() - started) * 1000),
            api_attempts=attempts,
            input_tokens=completion.input_tokens if completion else None,
            output_tokens=completion.output_tokens if completion else None,
        )
        logger.info("audit outcome=%s metrics=%s", outcome, metrics.model_dump_json())

    ordered = sorted(draft.findings, key=lambda finding: SEVERITIES.index(finding.severity))
    return AuditReport(
        summary=draft.summary,
        findings=[Finding(**item.model_dump()) for item in ordered],
        open_questions=draft.open_questions,
        metrics=metrics,
    )
