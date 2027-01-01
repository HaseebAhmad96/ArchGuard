from typing import Annotated

from fastapi import APIRouter, Depends, Request

from app.api.routes.audits import get_provider
from app.providers.base import LLMProvider
from app.schemas.comparison import ComparisonReport, ComparisonRequest
from app.services.comparison_service import run_comparison

router = APIRouter(tags=["Comparisons"])


@router.post(
    "/comparisons",
    responses={
        422: {"description": "Invalid snapshot or observation"},
        429: {"description": "Another review or comparison is active"},
        503: {"description": "Local MiniLM unavailable"},
    },
)
async def compare_revisions(
    pair: ComparisonRequest,
    request: Request,
    provider: Annotated[LLMProvider | None, Depends(get_provider)],
) -> ComparisonReport:
    """Compare supplied proposals and audit reports locally without storing revisions.

    Submit matching proposal and report modes per side. Findings include the original
    citation metadata as supplied. Optional verify_ambiguous sends selected excerpts to
    Groq when enabled. Advice never overrides the local classification.
    """
    return await run_comparison(pair, provider, request.app.state.audit_limits)
