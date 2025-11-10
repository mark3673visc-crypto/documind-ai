"""Pydantic request/response models for the public API."""

import uuid
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class HealthResponse(BaseModel):
    status: Literal["ok"]
    mode: str
    provider: str | None
    llm_model: str
    embedding_model: str
    uploads_enabled: bool
    max_upload_mb: int
    max_document_pages: int


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    mime_type: str
    size_bytes: int
    page_count: int
    status: str
    error_message: str | None
    is_sample: bool
    created_at: datetime
    updated_at: datetime


class DocumentList(BaseModel):
    documents: list[DocumentOut]


class SummaryRequest(BaseModel):
    length: Literal["short", "detailed"] = "short"


class SummaryResponse(BaseModel):
    document_id: uuid.UUID
    length: Literal["short", "detailed"]
    summary: str
    pages_covered: int
    source: Literal["generated", "cached", "demo"]


class ChatRequest(BaseModel):
    document_ids: list[uuid.UUID] = Field(min_length=1, max_length=5)
    question: str = Field(min_length=1, max_length=2000)


class Citation(BaseModel):
    document_id: uuid.UUID
    chunk_id: uuid.UUID
    page_number: int
    excerpt: str


class ChatResponse(BaseModel):
    answer: str
    insufficient_evidence: bool
    citations: list[Citation]
    mode: str


class SampleQuestions(BaseModel):
    questions: list[str]
