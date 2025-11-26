from fastapi import APIRouter

from app.core.config import AppMode, get_settings
from app.schemas.api import HealthResponse

router = APIRouter(tags=["health"])


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    settings = get_settings()
    return HealthResponse(
        status="ok",
        mode=settings.app_mode.value,
        provider=settings.provider.value if settings.provider else None,
        llm_model=settings.resolved_llm_model,
        embedding_model=settings.resolved_embedding_model,
        uploads_enabled=settings.app_mode is not AppMode.DEMO,
        max_upload_mb=settings.max_upload_mb,
        max_document_pages=settings.max_document_pages,
    )
