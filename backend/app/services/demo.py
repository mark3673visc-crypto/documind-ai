"""Demo mode: the bundled synthetic sample with precomputed answers.

No AI provider is called. Every precomputed citation is verified against the sample's
real extracted page text when served, so the demo can never show a fabricated reference.
"""

import hashlib
import json
import logging
import re
import uuid
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import AppMode, get_settings
from app.db.models import Document, DocumentChunk, DocumentStatus
from app.schemas.api import Citation
from app.services import storage
from app.services.ingestion import chunk_pages, extract_pages

logger = logging.getLogger("documind.demo")


@dataclass(frozen=True)
class DemoAnswer:
    answer: str
    insufficient_evidence: bool
    citations: list[Citation]


def _fixtures_path() -> Path:
    return get_settings().samples_dir / "demo-fixtures.json"


@lru_cache
def load_fixtures() -> dict:
    return json.loads(_fixtures_path().read_text(encoding="utf-8"))


def sample_pdf_path() -> Path:
    return get_settings().samples_dir / load_fixtures()["sample_file"]


def sample_questions() -> list[str]:
    return [item["question"] for item in load_fixtures()["qa"]]


def _squash(text: str) -> str:
    return " ".join(text.split()).lower()


def create_sample_document(db: Session) -> Document:
    """Store the sample PDF as a regular document record (status: processing)."""
    data = sample_pdf_path().read_bytes()
    document = Document(
        id=uuid.uuid4(),
        filename=load_fixtures()["display_name"],
        mime_type="application/pdf",
        size_bytes=len(data),
        storage_key="pending",
        page_count=0,
        status=DocumentStatus.PROCESSING,
        content_hash=hashlib.sha256(data).hexdigest(),
        is_sample=True,
    )
    document.storage_key = storage.save_file(document.id, data)
    db.add(document)
    db.flush()
    return document


def seed_demo_document(db: Session) -> None:
    """In demo mode, make sure the sample exists with extracted (unembedded) chunks."""
    if get_settings().app_mode is not AppMode.DEMO:
        return
    existing = db.scalar(
        select(Document).where(Document.is_sample.is_(True), Document.embedding_model == "demo")
    )
    if existing is not None and storage.file_path(existing.storage_key).exists():
        return
    if existing is not None:
        db.delete(existing)
        db.flush()

    document = create_sample_document(db)
    pages = extract_pages(storage.file_path(document.storage_key).read_bytes())
    for chunk in chunk_pages(pages):
        db.add(
            DocumentChunk(
                document_id=document.id,
                page_number=chunk.page_number,
                chunk_index=chunk.chunk_index,
                content=chunk.content,
            )
        )
    document.page_count = len(pages)
    document.embedding_model = "demo"
    document.status = DocumentStatus.READY
    db.commit()
    logger.info("Seeded demo sample document %s", document.id)


def _matches(question: str, patterns: list[list[str]]) -> bool:
    text = question.lower()
    return any(
        all(re.search(rf"\b{re.escape(term)}", text) for term in group) for group in patterns
    )


def _verify_citations(db: Session, document: Document, raw: list[dict]) -> list[Citation]:
    chunks = db.scalars(select(DocumentChunk).where(DocumentChunk.document_id == document.id)).all()
    citations = []
    for item in raw:
        needle = _squash(item["excerpt"])
        match = next(
            (c for c in chunks if c.page_number == item["page"] and needle in _squash(c.content)),
            None,
        )
        if match is None:
            logger.error("Demo citation not found on page %s; skipping", item["page"])
            continue
        citations.append(
            Citation(
                document_id=document.id,
                chunk_id=match.id,
                page_number=match.page_number,
                excerpt=item["excerpt"],
            )
        )
    return citations


def demo_answer(db: Session, document: Document, question: str) -> DemoAnswer:
    fixtures = load_fixtures()
    for item in fixtures["qa"]:
        if _matches(question, item["patterns"]):
            citations = _verify_citations(db, document, item["citations"])
            if citations:
                return DemoAnswer(item["answer"], False, citations)
    return DemoAnswer(fixtures["unsupported_message"], True, [])


def demo_summary(length: str) -> str:
    return load_fixtures()["summaries"][length]
