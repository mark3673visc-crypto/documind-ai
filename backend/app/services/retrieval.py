"""Document-scoped vector retrieval (pgvector cosine distance, Python fallback on SQLite)."""

import math
import uuid
from dataclasses import dataclass

from pgvector.sqlalchemy import Vector
from sqlalchemy import Float, bindparam, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.models import DocumentChunk


@dataclass(frozen=True)
class RetrievedChunk:
    chunk_id: uuid.UUID
    document_id: uuid.UUID
    page_number: int
    chunk_index: int
    content: str
    score: float  # cosine similarity in [-1, 1]


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b, strict=True))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


def retrieve(
    db: Session, document_ids: list[uuid.UUID], query_vector: list[float], top_k: int | None = None
) -> list[RetrievedChunk]:
    """Return the top-k chunks most similar to the query, restricted to `document_ids`.

    Callers must pass only document IDs the requester is authorized to read.
    """
    if not document_ids:
        return []
    k = top_k or get_settings().rag_top_k
    scope = DocumentChunk.document_id.in_(document_ids)

    if db.get_bind().dialect.name == "postgresql":
        dims = get_settings().embedding_dimensions
        distance = DocumentChunk.embedding.op("<=>", return_type=Float)(
            bindparam("query_vector", value=query_vector, type_=Vector(dims))
        )
        rows = db.execute(
            select(DocumentChunk, distance.label("distance"))
            .where(scope, DocumentChunk.embedding.is_not(None))
            .order_by(distance)
            .limit(k)
        ).all()
        return [_to_result(chunk, 1.0 - float(dist)) for chunk, dist in rows]

    chunks = db.scalars(select(DocumentChunk).where(scope, DocumentChunk.embedding.is_not(None)))
    scored = [(cosine_similarity(query_vector, c.embedding or []), c) for c in chunks]
    scored.sort(key=lambda item: item[0], reverse=True)
    return [_to_result(chunk, score) for score, chunk in scored[:k]]


def _to_result(chunk: DocumentChunk, score: float) -> RetrievedChunk:
    return RetrievedChunk(
        chunk_id=chunk.id,
        document_id=chunk.document_id,
        page_number=chunk.page_number,
        chunk_index=chunk.chunk_index,
        content=chunk.content,
        score=score,
    )
