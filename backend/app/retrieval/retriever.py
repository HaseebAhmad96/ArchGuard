from time import perf_counter

from app.providers.base import AuditError
from app.schemas.audit import ArchitectureProposal
from app.schemas.evidence import Passage


def query_text(proposal: ArchitectureProposal) -> str:
    fields = proposal.model_dump(exclude={"mode", "description"}, exclude_none=True)
    context = " ".join(f"{key}: {value}" for key, value in fields.get("requirements", {}).items())
    return (proposal.description + " " + context).strip()


def retrieve(
    proposal: ArchitectureProposal, model: str, focus: str = "", sources: tuple[str, ...] = ()
) -> tuple[list[Passage], int]:
    started = perf_counter()
    try:
        from app.db.repository import connect, search
        from app.retrieval.embeddings import get_encoder

        encoder = get_encoder(model)
        vector = encoder.encode((focus + " " + query_text(proposal)).strip(), query=True)
        with connect() as db:
            hits = search(db, model, vector, sources)
    except ValueError as error:
        if str(error) == "embedding_input_too_long":
            raise AuditError(422, "retrieval_query_too_long") from None
        raise AuditError(503, "retrieval_unavailable") from None
    except Exception:
        # Model runtime, filesystem and database errors may contain sensitive paths or DSNs.
        raise AuditError(503, "retrieval_unavailable") from None
    if not hits:
        raise AuditError(503, "empty_index")
    return hits, round((perf_counter() - started) * 1000)
