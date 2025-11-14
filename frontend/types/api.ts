// Types mirroring the FastAPI schemas in backend/app/schemas/api.py.

export type AppMode = "demo" | "live" | "local";
export type DocumentStatus = "processing" | "ready" | "failed";
export type SummaryLength = "short" | "detailed";

export interface Health {
  status: "ok";
  mode: AppMode;
  provider: string | null;
  llm_model: string;
  embedding_model: string;
  uploads_enabled: boolean;
  max_upload_mb: number;
  max_document_pages: number;
}

export interface DocumentInfo {
  id: string;
  filename: string;
  mime_type: string;
  size_bytes: number;
  page_count: number;
  status: DocumentStatus;
  error_message: string | null;
  is_sample: boolean;
  created_at: string;
  updated_at: string;
}

export interface Citation {
  document_id: string;
  chunk_id: string;
  page_number: number;
  excerpt: string;
}

export interface ChatResponse {
  answer: string;
  insufficient_evidence: boolean;
  citations: Citation[];
  mode: AppMode;
}

export interface SummaryResponse {
  document_id: string;
  length: SummaryLength;
  summary: string;
  pages_covered: number;
  source: "generated" | "cached" | "demo";
}

export interface ApiErrorBody {
  error: { code: string; message: string };
}
