# Release Notes: v1.0.0

**Date:** 2026-12-25  
**Model version:** `mock-2025-01`  
**Prompt version:** `v1` (grounded)  
**Commit:** `d71cb30`  
**Tag:** `v1.0.0`

## What's in this release

A production-ready, observable AI service for the PSEB AI Engineering Bootcamp (Module 9). The service answers questions grounded in company policy documents, with full evaluation, monitoring, and safe-release infrastructure.

## Evaluation results (prompt v1)

All metrics exceed the release gate thresholds:

| Metric | Value | Threshold | Status |
|---|---|---|---|
| Correctness | 1.000 | ≥ 0.85 | ✅ |
| Groundedness | 1.000 | ≥ 0.90 | ✅ |
| Refusal accuracy | 1.000 | = 1.0 | ✅ |
| Retrieval hit@3 | 1.000 | ≥ 0.90 | ✅ |
| Schema validity | 1.000 | = 1.0 | ✅ |
| Latency P95 | 8.93 ms | ≤ 200 ms | ✅ |

**Gate verdict:** PASSED

## Blocked candidate (prompt v2)

The "chatty" prompt v2 was evaluated and **blocked** by the release gate:

- **Groundedness:** 0.60 < 0.90 (failed)
- **Root cause:** Prompt v2 appends "This is usually confirmed by your manager within 3 weeks" — a sentence that appears in no document. Each of the 16 answered cases now has one grounded sentence + one invented one → groundedness drops to 0.6.
- **Correctness stayed 1.0** — keyword checks alone would have shipped a hallucinating model. The groundedness metric caught the regression.

## Monitoring demo

Three traffic windows, 84 requests total:

| Window | Requests | Error rate | P95 ms | Alerts |
|---|---|---|---|---|
| Normal | 40 | 0.00 | 3.43 | none |
| Incident | 20 | 1.00 | 270.12 | error_rate, latency_p95 |
| Drifted | 24 | 0.00 | 4.63 | PSI = 7.94 (major drift) |

## Security

- **CVE-2026-137940** (pillow 13.0.0, via mlflow): documented exception in `SECURITY.md`. No upstream fix on PyPI yet; pillow is pinned to 13.0.0 and the vulnerable `ImageMath` code path is unreachable in this service.
- `pip-audit` runs in CI with `--ignore-vuln CVE-2026-137940`. All other vulnerabilities still block the pipeline.

## Known issues

- The `StarletteDeprecationWarning` about `httpx` appears in test output; it's a harmless notice from inside FastAPI/Starlette's test client.
- The commit message "added two files" at `7e16071` is non-descriptive; future commits use semantic messages.

## Rollback

To roll back to this known-good version:

```bash
git checkout v1.0.0
python -m pytest
python evaluate.py