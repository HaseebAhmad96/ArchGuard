from pydantic import ValidationError

from app.providers.base import AuditError
from app.schemas.audit import ReferencedDraft, ReviewDraft

SEVERITIES = ("critical", "high", "medium", "low")


def validate_review(content: str, description: str, rag: bool = False) -> ReviewDraft:
    try:
        draft = (ReferencedDraft if rag else ReviewDraft).model_validate_json(content)
    except ValidationError:
        raise AuditError(502, "invalid_provider_response") from None
    if any(item.observation not in description for item in draft.findings):
        raise AuditError(502, "ungrounded_observation")
    return draft
