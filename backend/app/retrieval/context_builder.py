import json

from app.prompts.rag_review import PROMPT
from app.providers.base import AuditError
from app.schemas.audit import ReferencedDraft
from app.schemas.evidence import Passage

RAG_SCHEMA = ReferencedDraft.model_json_schema()
MAX_INPUT_TOKENS = 4000
MAX_EVIDENCE_TOKENS = 900


def estimate(text: str) -> float:
    ascii_bytes = len(text.encode("ascii", errors="ignore"))
    return ascii_bytes / 2.5 + len(text.encode()) - ascii_bytes


def pack(
    user: str,
    hits: list[Passage],
    *,
    system: str = PROMPT,
    schema: dict = RAG_SCHEMA,
    budget: int = MAX_INPUT_TOKENS,
) -> tuple[str, dict[str, Passage]]:
    proposal = json.loads(user)
    prefix = estimate(system + json.dumps(schema)) + 128
    if not hits:
        message = json.dumps({"proposal": proposal, "evidence": []}, ensure_ascii=False)
        if prefix + estimate(message) > budget:
            raise AuditError(422, "evidence_budget_exceeded")
        return message, {}
    included = {}
    records = []
    for hit in hits:
        key = f"E{len(records) + 1}"
        candidate = records + [
            {"id": key, "source": hit.document_id, "heading": hit.heading, "text": hit.content}
        ]
        evidence = json.dumps(candidate, ensure_ascii=False)
        body = json.dumps({"proposal": proposal, "evidence": candidate}, ensure_ascii=False)
        if estimate(evidence) > MAX_EVIDENCE_TOKENS or prefix + estimate(body) > budget:
            continue
        included[key] = hit
        records = candidate
        message = body
        if len(records) == 3:
            break
    if not included:
        raise AuditError(422, "evidence_budget_exceeded")
    return message, included
