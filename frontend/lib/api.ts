import type {
  ChatResponse,
  DocumentInfo,
  Health,
  SummaryLength,
  SummaryResponse,
} from "@/types/api";

export const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000"
).replace(/\/$/, "");

export class ApiError extends Error {
  constructor(
    message: string,
    public readonly status: number,
    public readonly code: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiError(
      "Cannot reach the DocuMind API. Make sure the backend is running.",
      0,
      "network_error",
    );
  }
  if (!response.ok) {
    throw await toApiError(response);
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

export async function toApiError(response: Response): Promise<ApiError> {
  let message = `Request failed (${response.status}).`;
  let code = "http_error";
  try {
    const body = await response.json();
    if (body?.error?.message) {
      message = body.error.message;
      code = body.error.code ?? code;
    }
  } catch {
    // Non-JSON error body: keep the generic message.
  }
  return new ApiError(message, response.status, code);
}

const json = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export const api = {
  health: () => request<Health>("/api/health"),
  listDocuments: () =>
    request<{ documents: DocumentInfo[] }>("/api/documents").then((r) => r.documents),
  getDocument: (id: string) => request<DocumentInfo>(`/api/documents/${id}`),
  uploadDocument: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<DocumentInfo>("/api/documents", { method: "POST", body: form });
  },
  loadSample: () => request<DocumentInfo>("/api/documents/sample", { method: "POST" }),
  reprocessDocument: (id: string) =>
    request<DocumentInfo>(`/api/documents/${id}/reprocess`, { method: "POST" }),
  deleteDocument: (id: string) => request<void>(`/api/documents/${id}`, { method: "DELETE" }),
  summarize: (id: string, length: SummaryLength) =>
    request<SummaryResponse>(`/api/documents/${id}/summary`, json({ length })),
  chat: (documentIds: string[], question: string) =>
    request<ChatResponse>("/api/chat", json({ document_ids: documentIds, question })),
  sampleQuestions: () =>
    request<{ questions: string[] }>("/api/demo/questions").then((r) => r.questions),
  fileUrl: (id: string) => `${API_BASE_URL}/api/documents/${id}/file`,
};
