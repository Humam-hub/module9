# Model Card: Observable AI Service

## Model details

- **Model version:** `mock-2025-01`
- **Prompt version:** `v1` (grounded)
- **Architecture:** FastAPI + mock LLM provider (deterministic, offline)
- **Retrieval:** Keyword overlap with stopword filtering, top-k=3, min_score=0.34
- **Training data:** None (mock provider, no real model)

## Intended use

Answer employee questions grounded in company policy documents. The service refuses out-of-scope questions and never invents information not present in the retrieved passages.

## Metrics

| Metric | Value | Interpretation |
|---|---|---|
| Correctness | 1.0 | All expected keywords found in answers |
| Groundedness | 1.0 | All answer sentences supported by source documents |
| Refusal accuracy | 1.0 | All out-of-scope questions correctly refused |
| Retrieval hit@3 | 1.0 | Correct source document retrieved for all answerable cases |
| Schema validity | 1.0 | All responses follow the API contract |
| Latency P95 | 8.93 ms | 95th percentile request latency |

## Evaluation data

20 golden cases: 16 answerable questions from company policies (leave, remote work, expenses, security, onboarding, IT support) + 4 out-of-scope refusals. Cases are in `eval/golden_cases.jsonl` with version fingerprint `cases_sha256` logged to MLflow.

## Limitations

- **Mock provider:** This service uses a deterministic mock LLM, not a real model. The evaluation demonstrates the infrastructure (gate, monitoring, rollback) rather than model quality.
- **Keyword retrieval:** The retrieval is a simple keyword overlap system, not a semantic search or dense retriever. It works well for the small policy corpus but would not scale to large document collections.
- **Single language:** Only English is supported.
- **No real-world testing:** The evaluation uses synthetic golden cases, not live user traffic.

## Ethical considerations

- **Privacy:** The service logs `question_hash` (a SHA-256 fingerprint) instead of raw question text. No user data is stored in logs or MLflow.
- **Refusal behavior:** The service explicitly refuses out-of-scope questions rather than hallucinating answers. This is a safety feature, not a bug.
- **No bias mitigation:** Since this is a mock service with no real model, bias in model outputs is not applicable. A real deployment would require bias testing on the underlying LLM.

## Reproducibility

All runs are tracked in MLflow with parameters (model/prompt versions, retrieval settings), metrics (all 6 evaluation scores), artifacts (eval reports, golden dataset, requirements.txt), and code/data versions (`git_commit`, `cases_sha256`). Run `python track_runs.py` to reproduce the two-run comparison.