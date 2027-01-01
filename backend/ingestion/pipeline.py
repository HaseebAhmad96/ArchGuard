import hashlib
import json
from time import perf_counter

from app.db.repository import connect, migrate, replace_document, store_vectors
from app.retrieval.embeddings import Encoder, tokenizer
from app.retrieval.models import MODELS, ROOT
from ingestion.chunker import chunks
from scripts.download_sources import MANIFEST


def ingest():
    tok = tokenizer("minilm")
    with connect() as db:
        migrate(db)
        for source in json.loads(MANIFEST.read_text()):
            data = (ROOT / source["id"]).read_bytes()
            if hashlib.sha256(data).hexdigest() != source["sha256"]:
                raise ValueError("Source hash mismatch")
            rows = list(chunks(data.decode("utf8"), source, tok))
            replace_document(db, source, rows)
        # Publish the entire corpus and both indexes in one transaction.
        for model, (name, revision, _) in MODELS.items():
            pending = db.execute(
                """SELECT id,content FROM archguard.chunks c
                WHERE NOT EXISTS (SELECT 1 FROM archguard.embeddings e
                WHERE e.chunk_id=c.id AND e.model=%s AND e.revision=%s)
                ORDER BY id""",
                (name, revision),
            ).fetchall()
            started = perf_counter()
            if pending:
                encoder = Encoder(model)
                store_vectors(db, model, [(cid, encoder.encode(text)) for cid, text in pending])
            print(
                model,
                len(pending),
                "new vectors",
                round(perf_counter() - started, 2),
                "seconds",
                flush=True,
            )
        print(
            db.execute("""SELECT count(*),max(token_count),
              pg_total_relation_size('archguard.embeddings') FROM archguard.chunks""").fetchone()
        )


if __name__ == "__main__":
    ingest()
