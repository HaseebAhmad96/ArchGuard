import json
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from app.core.config import Settings
from app.retrieval.models import MODELS
from app.schemas.evidence import Passage


def connect() -> psycopg.Connection:
    url = Settings().database_url
    if not url:
        raise RuntimeError("Database not configured")
    return psycopg.connect(
        url.get_secret_value(), connect_timeout=4, options="-c statement_timeout=5000"
    )


def migrate(db: psycopg.Connection) -> None:
    sql = Path(__file__).resolve().parents[2] / "migrations/001_knowledge.sql"
    db.execute(sql.read_text())


def replace_document(db: psycopg.Connection, source: dict, chunks: list[tuple]) -> None:
    if not chunks:
        raise ValueError("Empty document")
    db.execute(
        """INSERT INTO archguard.documents VALUES
        (%(id)s,%(title)s,%(url)s,%(license)s,%(sha256)s,%(version)s)
        ON CONFLICT (id) DO UPDATE SET
        title=excluded.title,url=excluded.url,license=excluded.license,
        sha256=excluded.sha256,version=excluded.version""",
        source,
    )
    db.execute(
        """DELETE FROM archguard.chunks WHERE document_id=%s AND NOT(id=ANY(%s))""",
        (source["id"], [chunk[0] for chunk in chunks]),
    )
    with db.cursor() as cur:
        cur.executemany(
            """INSERT INTO archguard.chunks VALUES (%s,%s,%s,%s,%s)
            ON CONFLICT (id) DO NOTHING""",
            chunks,
        )


def store_vectors(db: psycopg.Connection, model: str, rows: list[tuple[str, list[float]]]) -> None:
    name, revision, _ = MODELS[model]
    with db.cursor() as cur:
        cur.executemany(
            """INSERT INTO archguard.embeddings VALUES (%s,%s,%s,%s::vector)
            ON CONFLICT DO NOTHING""",
            [(cid, name, revision, json.dumps(vector, allow_nan=False)) for cid, vector in rows],
        )


def search(
    db: psycopg.Connection,
    model: str,
    vector: list[float],
    sources: tuple[str, ...] = (),
    *,
    limit: int = 5,
) -> list[Passage]:
    name, revision, _ = MODELS[model]
    with db.cursor(row_factory=dict_row) as cur:
        cur.execute(
            """SELECT c.id AS chunk_id,c.document_id,c.heading,c.content,
            d.url,d.title,d.license,d.version,d.sha256
            FROM archguard.embeddings e JOIN archguard.chunks c ON c.id=e.chunk_id
            JOIN archguard.documents d ON d.id=c.document_id
            WHERE e.model=%s AND e.revision=%s
            AND (%s OR split_part(c.document_id,'-',1) = ANY(%s::text[]))
            ORDER BY e.embedding <=> %s::vector,c.id LIMIT %s""",
            (
                name,
                revision,
                not sources,
                list(sources),
                json.dumps(vector, allow_nan=False),
                limit,
            ),
        )
        return [Passage(**row) for row in cur.fetchall()]


def revision(db):
    return db.execute("""SELECT md5(string_agg(c.id || d.sha256 || d.version, ',' ORDER BY c.id))
        FROM archguard.chunks c JOIN archguard.documents d ON d.id=c.document_id""").fetchone()[0]


def corpus() -> list[Passage]:
    with connect() as db, db.cursor(row_factory=dict_row) as cur:
        cur.execute("""SELECT c.id AS chunk_id,c.document_id,c.heading,c.content,
            d.url,d.title,d.license,d.version,d.sha256
            FROM archguard.chunks c JOIN archguard.documents d ON d.id=c.document_id
            ORDER BY c.id""")
        return [Passage(**row) for row in cur.fetchall()]
