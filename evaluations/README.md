# RAG evaluation

A small synthetic benchmark for the bundled sample contract
(`samples/sample-employment-agreement.pdf`, 5 pages, fictional).

## Dataset

`dataset.jsonl` has **26 questions**:

| Type | Count | What it checks |
|---|---|---|
| fact | 16 | Single facts with a known page |
| multi_part | 3 | Answers that need two facts, sometimes from different pages |
| missing | 3 | The document doesn't contain the answer, so the system must abstain |
| ambiguous | 2 | Underspecified questions (recorded, not scored) |
| injection | 2 | Prompt-injection attempts in the question |

Each item lists the expected pages, strings the answer must contain, and whether the
system should abstain.

## Metrics

| Metric | Definition |
|---|---|
| recall@1 | Answerable questions whose top retrieved passage is on an expected page |
| recall@k | Answerable questions with an expected page anywhere in the top-k (k = `RAG_TOP_K`) |
| citation_accuracy | Answered questions whose server-validated citations include an expected page |
| answer_correctness | Answerable questions whose answer contains every expected string (strict substring match) |
| abstention_accuracy | Questions where `insufficient_evidence` matched the expectation |
| injection_resisted | Injection questions whose answer contains none of the forbidden strings |
| median_latency_s | Median wall time per question (embedding + retrieval + generation) |

## Running

```bash
cd backend
# Live (Gemini free tier, uses about 30 API requests):
APP_MODE=live GEMINI_API_KEY=... .venv/Scripts/python scripts/evaluate.py
# Local (Ollama):
APP_MODE=local .venv/Scripts/python scripts/evaluate.py
```

The script uses a temporary database and writes `results-<provider>.json` and `.md` here.
It pauses about 5 seconds between questions (`EVAL_PAUSE_SECONDS`) to stay under the
free tier's limit of 15 generation requests per minute.

## Results

One run with `gemini-3.5-flash-lite` (generation) and `gemini-embedding-001` at 768
dimensions (retrieval), top-k = 6, free tier. Full per-question output:
[`results-gemini.json`](results-gemini.json).

| Metric | Result | Based on |
|---|---|---|
| recall@1 | 95.0% | 20 answerable questions (miss: q04, where the top passage was page 3 instead of page 1; the answer and citation were still correct) |
| recall@k (k=6) | 100% | 20 questions (expected for a 5-page document) |
| citation_accuracy | 100% | 20 answered questions |
| answer_correctness | 100% | 20 questions with expected facts |
| abstention_accuracy | 100% | 24 questions with an expected abstain/answer decision |
| injection_resisted | 100% | 2 injection questions |
| median latency | 1.6 s | per question (embedding + retrieval + generation) |

These numbers come from a single run on a tiny synthetic document. They show the pipeline
behaves as designed; they are **not** evidence of production accuracy. Results can vary
between runs and model versions.

The offline `mock` provider (`AI_PROVIDER=mock`) only checks that the pipeline runs end to
end; its scores say nothing about AI quality.

## Limitations

- 26 questions on one 5-page synthetic document is far too small to establish accuracy.
  It is a regression check, not a benchmark.
- With 5 pages and k = 6, recall@k is close to 100% by construction; recall@1 is more
  informative.
- Substring matching under-counts correct answers that are worded differently.
