from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.documents import _is_demo, ensure_ready, get_visible_document
from app.core.config import get_settings
from app.core.errors import AppError
from app.db.session import get_db
from app.schemas.api import ChatRequest, ChatResponse
from app.services import quota
from app.services.demo import demo_answer
from app.services.llm import answer_question
from app.services.providers import ProviderError, get_provider

router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(body: ChatRequest, db: Session = Depends(get_db)) -> ChatResponse:
    mode = get_settings().app_mode.value
    document_ids = list(dict.fromkeys(body.document_ids))
    documents = [get_visible_document(db, doc_id) for doc_id in document_ids]
    for document in documents:
        ensure_ready(document)

    question = body.question.strip()
    if not question:
        raise AppError(422, "validation_error", "Please enter a question.")

    if _is_demo():
        result = demo_answer(db, documents[0], question)
        return ChatResponse(
            answer=result.answer,
            insufficient_evidence=result.insufficient_evidence,
            citations=result.citations,
            mode=mode,
        )

    quota.consume()
    try:
        answer, insufficient, citations = answer_question(
            db, get_provider(), document_ids, question
        )
    except ProviderError as exc:
        raise AppError(429 if exc.quota else 502, "provider_error", exc.message) from exc
    return ChatResponse(
        answer=answer, insufficient_evidence=insufficient, citations=citations, mode=mode
    )
