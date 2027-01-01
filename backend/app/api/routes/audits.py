from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.providers.base import AuditError, LLMProvider
from app.schemas.audit import ArchitectureProposal, AuditReport
from app.services.audit_service import run_audit

router = APIRouter(tags=["Audits"])


def get_provider(request: Request) -> LLMProvider | None:
    return request.app.state.provider


@router.post(
    "/audits",
    responses={
        422: {"description": "Invalid proposal or estimated input budget exceeded"},
        429: {"description": "Audit capacity or quota exhausted. See Retry-After."},
        502: {"description": "Invalid upstream response or rejected provider request"},
        503: {"description": "Live audits disabled or provider unavailable"},
        504: {"description": "Audit timed out"},
    },
)
async def audit(
    proposal: ArchitectureProposal,
    request: Request,
    provider: Annotated[LLMProvider | None, Depends(get_provider)],
) -> AuditReport:
    """Review a non-sensitive proposal with Groq.

    Check status and reviewers for partial multi-agent coverage, even on HTTP 200.
    Advanced modes optionally accept shadow_verify for one advisory verification batch.
    Check evidence_gap and verification status before relying on citations.
    """
    if provider is None:
        raise AuditError(503, "live_audits_unavailable")
    return await run_audit(
        proposal, provider, request.app.state.audit_limits, request.app.state.embedding_model
    )
