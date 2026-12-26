from app.providers.base import AuditError
from app.schemas.audit import Finding, ReviewFinding
from app.schemas.evidence import Citation, Passage


def resolve(item: ReviewFinding, passages: dict[str, Passage]) -> Finding:
    fields = item.model_dump()
    ids = fields.pop("evidence_ids", [])
    if len(ids) != len(set(ids)) or any(key not in passages for key in ids):
        raise AuditError(502, "invalid_citation")
    citations = [Citation(**passages[key].model_dump(exclude={"content"})) for key in ids]
    return Finding(
        **fields,
        citations=citations,
        evidence_status="citation_validated" if citations else "unverified",
    )
