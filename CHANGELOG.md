# Changelog

## v1.1.0
- Prompt `v1` is the release prompt (grounded answers only). Model `mock-2025-01`.
- Evaluation gate added to CI (groundedness, correctness, refusal accuracy, retrieval hit rate, latency).

## v1.0.0
- First release: `/v1/ask`, `/health`, `/v1/version`, `/v1/metrics`, structured JSON logs.

- Security: triaged CVE-2026-137940 (pillow, via mlflow). No upstream fix on PyPI yet;
  documented risk-based exception in SECURITY.md with a review trigger.