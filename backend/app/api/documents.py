import hashlib
import uuid
from pathlib import PurePath

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import AppMode, get_settings
from app.core.errors import AppError, not_found
from app.db.models import Document, DocumentStatus
from app.db.session import get_db, session_factory
from app.schemas.api import (
    DocumentList,
    DocumentOut,
    SampleQuestions,
    SummaryRequest,
    SummaryResponse,
)
from app.services import quota, storage
from app.services.demo import create_sample_document, demo_summary, sample_questions
from app.services.ingestion import extract_pages, ingest_document
from app.services.llm import summarize_document
from app.services.providers import ProviderError, get_provider

router = APIRouter(tags=["documents"])

ALLOWED_CONTENT_TYPES = {"application/pdf", "application/x-pdf", "application/octet-stream"}


def _is_demo() -> bool:
    return get_settings().app_mode is AppMode.DEMO


def _visible(document: Document) -> bool:
    """Demo mode exposes only the seeded sample; other modes hide demo-only records."""
    is_demo_record = document.embedding_model == "demo"
    return is_demo_record if _is_demo() else not is_demo_record


def get_visible_document(db: Session, document_id: uuid.UUID) -> Document:
    document = db.get(Document, document_id)
    if document is None or not _visible(document):
        raise not_found()
    return document


def _require_live_mode() -> None:
    if _is_demo():
        raise AppError(
            403,
            "demo_mode",
            "Uploads and live AI are disabled in demo mode. Run DocuMind in Live or Local "
            "mode to analyze your own documents.",
        )


def _run_ingestion(document_id: uuid.UUID) -> None:
    with session_factory()() as db:
        ingest_document(db, document_id)


@router.get("/documents", response_model=DocumentList)
def list_documents(db: Session = Depends(get_db)) -> DocumentList:
    documents = db.scalars(select(Document).order_by(Document.created_at.desc())).all()
    return DocumentList(documents=[DocumentOut.model_validate(d) for d in documents if _visible(d)])


@router.post("/documents", response_model=DocumentOut, status_code=202)
async def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    _require_live_mode()
    settings = get_settings()

    filename = PurePath(file.filename or "document.pdf").name[:200] or "document.pdf"
    if not filename.lower().endswith(".pdf") or (
        file.content_type and file.content_type not in ALLOWED_CONTENT_TYPES
    ):
        raise AppError(415, "unsupported_type", "Only PDF files are supported.")

    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise AppError(413, "file_too_large", f"The file exceeds {settings.max_upload_mb} MB.")
    if not data:
        raise AppError(400, "empty_file", "The uploaded file is empty.")

    pages = extract_pages(data)  # fast validation; raises a user-facing AppError

    content_hash = hashlib.sha256(data).hexdigest()
    duplicate = db.scalar(
        select(Document).where(
            Document.content_hash == content_hash,
            Document.status != DocumentStatus.FAILED,
            Document.embedding_model.is_distinct_from("demo"),
        )
    )
    if duplicate is not None:
        return JSONResponse(
            status_code=200, content=DocumentOut.model_validate(duplicate).model_dump(mode="json")
        )

    document = Document(
        id=uuid.uuid4(),
        filename=filename,
        mime_type="application/pdf",
        size_bytes=len(data),
        storage_key="pending",
        page_count=len(pages),
        status=DocumentStatus.PROCESSING,
        content_hash=content_hash,
    )
    document.storage_key = storage.save_file(document.id, data)
    db.add(document)
    db.commit()
    background.add_task(_run_ingestion, document.id)
    return DocumentOut.model_validate(document)


@router.post("/documents/sample", response_model=DocumentOut, status_code=202)
def load_sample(background: BackgroundTasks, db: Session = Depends(get_db)):
    """Ingest the bundled synthetic sample with the configured live/local provider."""
    _require_live_mode()
    existing = db.scalar(
        select(Document).where(
            Document.is_sample.is_(True),
            Document.embedding_model.is_distinct_from("demo"),
            Document.status != DocumentStatus.FAILED,
        )
    )
    if existing is not None:
        return JSONResponse(
            status_code=200, content=DocumentOut.model_validate(existing).model_dump(mode="json")
        )
    document = create_sample_document(db)
    db.commit()
    background.add_task(_run_ingestion, document.id)
    return DocumentOut.model_validate(document)


@router.get("/documents/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, db: Session = Depends(get_db)) -> DocumentOut:
    return DocumentOut.model_validate(get_visible_document(db, document_id))


@router.get("/documents/{document_id}/file")
def get_document_file(document_id: uuid.UUID, db: Session = Depends(get_db)) -> FileResponse:
    document = get_visible_document(db, document_id)
    path = storage.file_path(document.storage_key)
    if not path.exists():
        raise not_found("File")
    return FileResponse(
        path,
        media_type="application/pdf",
        headers={
            "Content-Disposition": "inline",
            "X-Content-Type-Options": "nosniff",
            "Cache-Control": "private, max-age=300",
        },
    )


@router.delete("/documents/{document_id}", status_code=204)
def delete_document(document_id: uuid.UUID, db: Session = Depends(get_db)) -> None:
    _require_live_mode()
    document = get_visible_document(db, document_id)
    key = document.storage_key
    db.delete(document)  # chunks are removed by the FK cascade
    db.commit()
    storage.delete_file(key)


@router.post("/documents/{document_id}/reprocess", response_model=DocumentOut, status_code=202)
def reprocess_document(
    document_id: uuid.UUID, background: BackgroundTasks, db: Session = Depends(get_db)
) -> DocumentOut:
    _require_live_mode()
    document = get_visible_document(db, document_id)
    if document.status == DocumentStatus.PROCESSING:
        raise AppError(409, "already_processing", "The document is already being processed.")
    document.status = DocumentStatus.PROCESSING
    document.error_message = None
    db.commit()
    background.add_task(_run_ingestion, document.id)
    return DocumentOut.model_validate(document)


def ensure_ready(document: Document) -> None:
    if document.status == DocumentStatus.PROCESSING:
        raise AppError(409, "not_ready", f"“{document.filename}” is still processing.")
    if document.status == DocumentStatus.FAILED:
        raise AppError(409, "failed", f"“{document.filename}” failed to process. Retry it first.")
    if not _is_demo():
        expected = (
            f"{get_settings().resolved_embedding_model}:{get_settings().embedding_dimensions}"
        )
        if document.embedding_model != expected:
            raise AppError(
                409,
                "reindex_required",
                f"“{document.filename}” was indexed with a different embedding model. "
                "Re-process it before asking questions.",
            )


@router.post("/documents/{document_id}/summary", response_model=SummaryResponse)
def summarize(
    document_id: uuid.UUID, body: SummaryRequest, db: Session = Depends(get_db)
) -> SummaryResponse:
    document = get_visible_document(db, document_id)
    ensure_ready(document)
    if _is_demo():
        return SummaryResponse(
            document_id=document.id,
            length=body.length,
            summary=demo_summary(body.length),
            pages_covered=document.page_count,
            source="demo",
        )

    cached = document.summary_short if body.length == "short" else document.summary_detailed
    if cached:
        return SummaryResponse(
            document_id=document.id,
            length=body.length,
            summary=cached,
            pages_covered=document.page_count,
            source="cached",
        )

    quota.consume()
    try:
        summary, pages = summarize_document(db, get_provider(), document, body.length)
    except ProviderError as exc:
        raise AppError(429 if exc.quota else 502, "provider_error", exc.message) from exc
    if body.length == "short":
        document.summary_short = summary
    else:
        document.summary_detailed = summary
    db.commit()
    return SummaryResponse(
        document_id=document.id,
        length=body.length,
        summary=summary,
        pages_covered=pages,
        source="generated",
    )


@router.get("/demo/questions", response_model=SampleQuestions)
def demo_questions() -> SampleQuestions:
    return SampleQuestions(questions=sample_questions())
