"""PDF validation, page-level text extraction, chunking and the ingestion job."""

import io
import logging
import re
import uuid
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PdfReadError
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.db.models import Document, DocumentChunk, DocumentStatus
from app.services import storage
from app.services.providers import ProviderError, get_provider

logger = logging.getLogger("documind.ingestion")

# Rough conversion used for chunk sizing without a tokenizer dependency.
WORDS_PER_TOKEN = 0.75
MIN_TEXT_CHARS = 40


@dataclass(frozen=True)
class PageText:
    page_number: int  # 1-based
    text: str


@dataclass(frozen=True)
class Chunk:
    page_number: int
    chunk_index: int
    content: str


def normalize_text(text: str) -> str:
    """Collapse whitespace noise while keeping paragraph breaks."""
    text = text.replace("\x00", "")
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)  # re-join hyphenated line breaks
    text = re.sub(r"[ \t\f\v]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract_pages(data: bytes, max_pages: int | None = None) -> list[PageText]:
    """Validate a PDF and return normalized text for every page.

    Raises AppError with a user-facing message for invalid, encrypted, oversized
    or text-less (scanned) PDFs.
    """
    if not data.startswith(b"%PDF-"):
        raise AppError(400, "invalid_file", "The file is not a valid PDF.")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise AppError(400, "encrypted_pdf", "Password-protected PDFs are not supported.")
        page_count = len(reader.pages)
    except PdfReadError as exc:
        raise AppError(
            400, "invalid_file", "The PDF could not be read. It may be damaged."
        ) from exc

    if page_count == 0:
        raise AppError(400, "empty_pdf", "The PDF has no pages.")
    limit = max_pages if max_pages is not None else get_settings().max_document_pages
    if page_count > limit:
        raise AppError(
            400, "too_many_pages", f"The PDF has {page_count} pages; the limit is {limit}."
        )

    pages: list[PageText] = []
    for index, page in enumerate(reader.pages, start=1):
        try:
            raw = page.extract_text() or ""
        except Exception:  # pypdf can fail on individual malformed pages
            raw = ""
        pages.append(PageText(page_number=index, text=normalize_text(raw)))

    if sum(len(p.text) for p in pages) < MIN_TEXT_CHARS:
        raise AppError(
            422,
            "no_text",
            "No readable text was found. This looks like a scanned PDF; scanned documents "
            "require OCR, which is not supported yet.",
        )
    return pages


def chunk_pages(
    pages: list[PageText], chunk_tokens: int | None = None, overlap_tokens: int | None = None
) -> list[Chunk]:
    """Split each page into overlapping word windows. Chunks never span pages,
    so every chunk maps to exactly one verifiable page number."""
    settings = get_settings()
    chunk_words = max(20, int((chunk_tokens or settings.chunk_size_tokens) * WORDS_PER_TOKEN))
    overlap_words = int((overlap_tokens or settings.chunk_overlap_tokens) * WORDS_PER_TOKEN)
    overlap_words = min(overlap_words, chunk_words // 2)
    step = chunk_words - overlap_words

    chunks: list[Chunk] = []
    for page in pages:
        words = page.text.split()
        if not words:
            continue
        start = 0
        while True:
            window = words[start : start + chunk_words]
            content = " ".join(window).strip()
            if content:
                chunks.append(Chunk(page.page_number, len(chunks), content))
            if start + chunk_words >= len(words):
                break
            start += step
    return chunks


def ingest_document(db: Session, document_id: uuid.UUID) -> None:
    """Extract, chunk and embed a stored document. Idempotent: existing chunks are
    replaced, so retries never create duplicates."""
    document = db.get(Document, document_id)
    if document is None:
        return
    settings = get_settings()
    try:
        provider = get_provider()
        data = storage.file_path(document.storage_key).read_bytes()
        pages = extract_pages(data)
        chunks = chunk_pages(pages)
        vectors = provider.embed([c.content for c in chunks], task="document")

        db.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
        for chunk, vector in zip(chunks, vectors, strict=True):
            db.add(
                DocumentChunk(
                    document_id=document.id,
                    page_number=chunk.page_number,
                    chunk_index=chunk.chunk_index,
                    content=chunk.content,
                    embedding=vector,
                )
            )
        document.page_count = len(pages)
        document.embedding_model = f"{provider.embedding_model}:{settings.embedding_dimensions}"
        document.status = DocumentStatus.READY
        document.error_message = None
        document.summary_short = None
        document.summary_detailed = None
        db.commit()
        logger.info("Ingested document %s (%d chunks)", document.id, len(chunks))
    except (AppError, ProviderError) as exc:
        db.rollback()
        _mark_failed(db, document_id, exc.message)
    except Exception:
        db.rollback()
        logger.exception("Ingestion failed for %s", document_id)
        _mark_failed(db, document_id, "Processing failed unexpectedly. Please retry.")


def _mark_failed(db: Session, document_id: uuid.UUID, message: str) -> None:
    document = db.get(Document, document_id)
    if document is not None:
        document.status = DocumentStatus.FAILED
        document.error_message = message
        db.commit()
