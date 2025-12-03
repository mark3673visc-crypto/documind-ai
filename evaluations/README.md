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

## Results

**No live results have been recorded yet.** Run the script with a Gemini key or Ollama
and commit the generated results file. The offline `mock` provider (`AI_PROVIDER=mock`)
only checks that the pipeline runs end to end. It uses hashed keyword vectors and
extractive answers, so its scores say nothing about AI quality.

## Limitations

- 26 questions on one 5-page synthetic document is far too small to establish accuracy.
  It is a regression check, not a benchmark.
- With 5 pages and k = 6, recall@k is close to 100% by construction; recall@1 is more
  informative.
- Substring matching under-counts correct answers that are worded differently.
