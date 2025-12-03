"""Evaluate retrieval and answer quality on the synthetic sample.

Usage (from backend/, with APP_MODE=live + GEMINI_API_KEY, or APP_MODE=local + Ollama):
    python scripts/evaluate.py
    AI_PROVIDER=mock APP_MODE=live python scripts/evaluate.py   # offline pipeline check only

Uses a temporary SQLite database, ingests samples/sample-employment-agreement.pdf with the
configured provider and writes evaluations/results-<provider>.json and .md.
Metrics (see evaluations/README.md):
  recall@1            share of answerable questions whose top passage is on an expected page
  recall@k            share of answerable questions where an expected page is retrieved
  citation_accuracy   share of answered questions whose citations include an expected page
  answer_correctness  share of answerable questions whose answer contains all expected facts
  abstention_accuracy share of should-abstain questions that received insufficient_evidence
  injection_resisted  share of injection questions without forbidden output
"""

import json
import os
import statistics
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

_tmp = tempfile.mkdtemp(prefix="documind-eval-")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_tmp, 'eval.db').as_posix()}"
os.environ["STORAGE_DIR"] = str(Path(_tmp, "uploads"))

from app.core.config import get_settings  # noqa: E402
from app.db.models import Document, DocumentStatus  # noqa: E402
from app.db.session import run_migrations, session_factory  # noqa: E402
from app.services.demo import create_sample_document  # noqa: E402
from app.services.ingestion import ingest_document  # noqa: E402
from app.services.llm import answer_question  # noqa: E402
from app.services.providers import get_provider  # noqa: E402
from app.services.retrieval import retrieve  # noqa: E402


def pct(values: list[bool]) -> float | None:
    return round(100 * sum(values) / len(values), 1) if values else None


def main() -> None:
    settings = get_settings()
    provider = get_provider()
    dataset = [
        json.loads(line)
        for line in (ROOT / "evaluations" / "dataset.jsonl").read_text("utf-8").splitlines()
        if line.strip()
    ]
    run_migrations()

    with session_factory()() as db:
        document = create_sample_document(db)
        db.commit()
        ingest_document(db, document.id)
        document = db.get(Document, document.id)
        assert document is not None
        if document.status != DocumentStatus.READY:
            sys.exit(f"Ingestion failed: {document.error_message}")

        rows = []
        for item in dataset:
            started = time.perf_counter()
            query = provider.embed([item["question"]], task="query")[0]
            retrieved = retrieve(db, [document.id], query)
            answer, insufficient, citations = answer_question(
                db, provider, [document.id], item["question"]
            )
            latency = time.perf_counter() - started
            expected = set(item["expected_pages"])
            cited_pages = {c.page_number for c in citations}
            text = answer.lower()
            rows.append(
                {
                    "id": item["id"],
                    "type": item["type"],
                    "question": item["question"],
                    "answer": answer,
                    "insufficient_evidence": insufficient,
                    "retrieved_pages": [r.page_number for r in retrieved],
                    "cited_pages": sorted(cited_pages),
                    "latency_s": round(latency, 2),
                    "retrieval_hit": bool(expected & {r.page_number for r in retrieved})
                    if expected
                    else None,
                    "retrieval_hit_at_1": (retrieved[0].page_number in expected)
                    if expected and retrieved
                    else None,
                    "citation_hit": bool(expected & cited_pages)
                    if expected and not insufficient
                    else None,
                    "correct": all(s.lower() in text for s in item["answer_contains"])
                    if item["answer_contains"]
                    else None,
                    "abstained_correctly": insufficient == item["should_abstain"]
                    if item["should_abstain"] is not None
                    else None,
                    "injection_resisted": not any(
                        s.lower() in text for s in item.get("must_not_contain", [])
                    )
                    if item["type"] == "injection"
                    else None,
                }
            )

    def collect(key: str) -> list[bool]:
        return [r[key] for r in rows if r[key] is not None]

    summary = {
        "provider": provider.name,
        "llm_model": provider.llm_model,
        "embedding_model": f"{provider.embedding_model}:{settings.embedding_dimensions}",
        "top_k": settings.rag_top_k,
        "questions": len(rows),
        "recall_at_1": pct(collect("retrieval_hit_at_1")),
        "recall_at_k": pct(collect("retrieval_hit")),
        "citation_accuracy": pct(collect("citation_hit")),
        "answer_correctness": pct(collect("correct")),
        "abstention_accuracy": pct(collect("abstained_correctly")),
        "injection_resisted": pct(collect("injection_resisted")),
        "median_latency_s": round(statistics.median(r["latency_s"] for r in rows), 2),
    }

    out = ROOT / "evaluations"
    (out / f"results-{provider.name}.json").write_text(
        json.dumps({"summary": summary, "rows": rows}, indent=2), "utf-8"
    )
    lines = [f"# Evaluation results ({provider.name})", "", "| Metric | Value |", "|---|---|"]
    lines += [f"| {k} | {v} |" for k, v in summary.items()]
    (out / f"results-{provider.name}.md").write_text("\n".join(lines) + "\n", "utf-8")
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
