# DocuMind

**Upload a PDF, get a grounded summary, and ask questions. Every answer links back to the exact page it came from.**

DocuMind is a document intelligence app built on retrieval-augmented generation (RAG). It extracts text page by page, indexes it with vector embeddings, and answers questions **only from the document**. The server verifies each citation before showing it.

![DocuMind workspace in dark mode: PDF viewer with an answer citing page 4](screenshots/workspace-dark.png)

> The screenshots show the **public demo mode**, which uses a bundled, clearly labeled **synthetic** employment contract. No real person, company or contract is involved.

## Why it's different from a "chat with PDF" wrapper

- **Verified citations.** The model may only cite sources the server actually retrieved. The server derives page numbers and excerpts from stored text, never from model output. Unknown citation IDs are dropped, and if nothing valid remains the answer becomes "not enough evidence".
- **Honest abstention.** Questions the document can't answer get an explicit insufficient-evidence response instead of a guess.
- **Full-document summaries.** Long documents are summarized section by section (map-reduce), not from a few retrieved chunks.
- **Prompt-injection aware.** Document text is passed as delimited, untrusted data, and the system prompt forbids following instructions inside it.
- **Three explicit modes.** A no-key public demo, Live (Gemini free tier) and Local (Ollama). Mode and provider are chosen on the server, and clients can't override them.

## Features

| Status | Feature |
|---|---|
| ✅ Implemented | PDF upload with type, signature, size (20 MB) and page (100) validation |
| ✅ Implemented | Page-level text extraction; scanned PDFs get a clear "OCR required" message |
| ✅ Implemented | Chunking with page metadata, embeddings, document-scoped vector search (pgvector or SQLite fallback) |
| ✅ Implemented | Grounded Q&A with clickable page citations and expandable evidence |
| ✅ Implemented | Concise and detailed summaries covering every page, cached per document |
| ✅ Implemented | Document list, processing states, retry, delete (removes chunks and file) |
| ✅ Implemented | Demo mode with precomputed answers whose citations are verified against the real PDF text |
| ✅ Implemented | Dark/light theme (persisted), responsive layout with mobile panel navigation |
| ✅ Implemented | Daily AI request cap, re-index guard when the embedding model changes |
| 🗓️ Planned | DOCX/TXT, multi-document chat, structured extraction (JSON/CSV), document comparison |
| 🗓️ Planned | OCR (Tesseract), translation, persistent chat history |
| 🗓️ Planned | Supabase Auth + private storage (**required** before any hosted multi-user live mode) |

## Example (synthetic sample)

> **Q:** What is the termination notice period?
>
> **A:** After the probation period, either party must give **30 days of written notice**. During probation it is **seven days**.
>
> **Sources:** `Page 4`: "8.1 After the probation period, either party may terminate this Agreement by giving 30 days of written notice to the other party."

| Light mode | Mobile |
|---|---|
| ![Light mode](screenshots/workspace-light.png) | ![Mobile layout](screenshots/mobile-dark.png) |

## Architecture

```mermaid
flowchart LR
    subgraph Frontend [Next.js 16 · React 19]
      UI[Workspace UI<br/>PDF.js viewer · chat · summary]
    end
    subgraph Backend [FastAPI · Python 3.12]
      API[REST API] --> ING[Ingestion<br/>pypdf → chunks]
      ING --> EMB[Embeddings]
      API --> RET[Scoped retrieval<br/>cosine similarity]
      RET --> LLM[Structured answer]
      LLM --> VAL[Citation validation]
    end
    UI <--> API
    EMB --> DB[(PostgreSQL + pgvector<br/>or SQLite for local dev)]
    RET --> DB
    EMB -.-> P{{Provider adapter<br/>Gemini · Ollama · Mock}}
    LLM -.-> P
```

**Question flow:** embed the question with the same model used for the document → retrieve the top-k chunks from the selected documents only → build a context of numbered sources (`S1…Sk`) → the model returns JSON `{answer, cited_source_ids, insufficient_evidence}` → the server keeps only citations to retrieved sources and attaches page numbers and excerpts from the stored text.

| Layer | Technology |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4, shadcn/ui (Radix), Lucide, next-themes, react-pdf (PDF.js), Sonner, Geist |
| Backend | FastAPI, Pydantic v2, SQLAlchemy 2, Alembic, pypdf |
| AI | Google Gen AI SDK (Gemini Flash + Gemini Embedding), Ollama, offline mock provider for tests |
| Data | PostgreSQL + pgvector (Docker), SQLite fallback for keyless local development |
| Quality | Pytest, Vitest, Testing Library, Playwright, Ruff, ESLint, Prettier, GitHub Actions |

Default RAG settings, which are tunable starting points rather than tuned optima: ~600-token chunks with 100-token overlap (chunks never span pages), top-k = 6, temperature 0.2, exact vector search.

## Quick start (no Docker, no API key)

Prerequisites: **Python 3.12+**, **Node.js 20+** and **pnpm 10**.

```bash
# 1. Backend (demo mode, SQLite)
cd backend
python -m venv .venv
.venv/Scripts/pip install -r requirements.lock      # macOS/Linux: .venv/bin/pip
.venv/Scripts/python -m uvicorn app.main:app --port 8000

# 2. Frontend (new terminal)
cd frontend
pnpm install
pnpm dev
```

Open http://localhost:3000. API docs are at http://localhost:8000/docs.

> `uv` users can run `uv venv && uv pip install -r requirements.lock` instead of pip.

### Live mode (Gemini free tier)

1. Create a free API key at https://aistudio.google.com/apikey.
2. Copy `.env.example` to `.env` and set `APP_MODE=live` and `GEMINI_API_KEY=...`.
3. Check the model IDs against the [Gemini models](https://ai.google.dev/gemini-api/docs/models) and [deprecations](https://ai.google.dev/gemini-api/docs/deprecations) pages. Defaults: `gemini-3.5-flash-lite` and `gemini-embedding-001` at 768 dimensions. Override them with `LLM_MODEL` and `EMBEDDING_MODEL`.
4. Restart the backend, then upload a PDF or click **"try the synthetic sample contract"**.

Free-tier content may be used by Google to improve its products. **Don't upload confidential or personal documents.**

Free-tier rate limits are low (for example 15 generation requests per minute). Background work (indexing a large PDF, summarizing many pages) waits out the limit and continues; a 90-page PDF takes about 2 minutes to index. Chat answers fail fast with a clear "try again" message instead of making you wait.

### Local mode (Ollama, no external API)

```bash
ollama pull llama3.2:3b && ollama pull nomic-embed-text
# .env: APP_MODE=local, EMBEDDING_DIMENSIONS=768
```

Small models run on CPU (8 GB+ RAM recommended), and answers are slower and less accurate than with Gemini.

### Docker Compose (PostgreSQL + pgvector)

```bash
cp .env.example .env    # optional: set APP_MODE / GEMINI_API_KEY
docker compose up --build
```

This starts `db` (pgvector), `backend` (:8000, runs migrations on startup) and `frontend` (:3000).

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/health` | Mode, provider, models, limits |
| GET | `/api/documents` | List documents |
| POST | `/api/documents` | Upload a PDF (multipart); returns `202` while processing |
| POST | `/api/documents/sample` | Ingest the bundled sample (live/local) |
| GET | `/api/documents/{id}` | Metadata and processing status |
| GET | `/api/documents/{id}/file` | PDF for the viewer |
| POST | `/api/documents/{id}/reprocess` | Retry or re-index (idempotent) |
| DELETE | `/api/documents/{id}` | Delete the document, its chunks and its file |
| POST | `/api/documents/{id}/summary` | `{"length": "short" \| "detailed"}` |
| POST | `/api/chat` | `{"document_ids": [...], "question": "..."}` |

Errors use a single shape: `{"error": {"code": "...", "message": "..."}}`. Raw provider errors are never returned to clients.

## Testing

```bash
cd backend && .venv/Scripts/python -m pytest && .venv/Scripts/ruff check .
cd frontend && pnpm lint && pnpm typecheck && pnpm test && pnpm build
cd frontend && pnpm test:e2e     # needs the backend running with APP_MODE=demo
```

- **Backend (26 tests):** extraction and page numbers, invalid/scanned/oversized PDFs, chunk bounds and overlap, retrieval scoping, citation validation (fabricated IDs are rejected), prompt delimiting, the full upload → chat → summary → delete flow, re-index guard, daily cap, and demo fixtures verified against the real PDF text. AI calls use the deterministic mock provider, so CI needs no key and spends nothing.
- **Frontend (12 tests):** citation chips and navigation, evidence expansion, upload validation, API error handling.
- **E2E (Playwright):** sample question → answer → click citation → viewer jumps to page 4 → unsupported question → summary.

## Evaluation

See [evaluations/README.md](evaluations/README.md) for the 26-question synthetic dataset (facts, multi-part, missing answers, ambiguous questions, prompt injection), the metric definitions and the run script.

One measured run (Gemini free tier: `gemini-3.5-flash-lite` with `gemini-embedding-001` at 768 dimensions, top-k = 6):

| recall@1 | citation accuracy | answer correctness | abstention | injection resisted | median latency |
|---|---|---|---|---|---|
| 95% | 100% | 100% | 100% | 100% (2 of 2) | 1.6 s |

This is one run on a tiny synthetic document (26 questions, 5 pages). It's a regression check, not evidence of production accuracy.

## Security and limitations

- API keys stay on the server and are never exposed through `NEXT_PUBLIC_` variables. CORS is restricted to configured origins.
- Uploads are checked by extension, MIME type, `%PDF-` signature, parse success, size and page count. Files are stored under server-generated IDs outside public directories.
- Markdown is rendered without raw HTML, and links open in a new tab with `noopener`.
- **No authentication yet.** Run Live/Local mode only on localhost for trusted users. A public deployment must stay in demo mode until Supabase Auth, per-user isolation and private storage are added.
- The daily request cap is held in memory (single process). Ingestion runs as an in-process background task, so a document that is processing when the server restarts stays "processing" until you retry it.
- Text-based PDFs only (no OCR yet). Chat currently uses one selected document at a time in the UI.

## Development notes

- The Next.js scripts use the **webpack** bundler (`next dev --webpack`) for compatibility with machines where native Turbopack binaries fail.
- `backend/scripts/generate_sample.py` regenerates the synthetic sample PDF. If you change it, update `samples/demo-fixtures.json`; a test fails when a demo citation no longer matches the PDF text.

## License

[MIT](LICENSE) © 2025 Mark Lenin
