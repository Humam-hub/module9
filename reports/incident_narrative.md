# Incident diagnosis: logs/sample_failure.jsonl

## Summary

Between 09:00 and 09:19 on 2026-12-13, the service experienced sustained high latency (P95 > 400 ms) from the first minute, followed by a deployment at 09:12 that introduced a 50% error rate (PROVIDER_TIMEOUT) and pushed P95 above 2 seconds. The incident was detectable from the start via the P95 alert, and the post-deploy regression would have been caught by the error-rate alert.

## Timeline

- **09:00:00** — Service starts with model=mock-2025-01, prompt=v1. P95 is already 436 ms (ALERT).
- **09:00–09:11** — Sustained high latency (P95 399–457 ms), no errors. The P95 alert (> 200 ms) fires every minute.
- **09:12:00** — Version change: model=mock-2025-02, prompt=v1 (a deployment occurred).
- **09:12–09:19** — Error rate jumps to 0.2–0.5 (PROVIDER_TIMEOUT: 56 occurrences). P95 spikes to 1991–2352 ms. Both alerts fire.

## Which alert catches it

- **P95 > 200 ms** catches the sustained latency from 09:00 onward.
- **Error rate > 0.1** catches the post-deploy regression at 09:12.

## Mitigation

The root cause is provider timeouts (PROVIDER_TIMEOUT). Mitigations:

1. **Immediate:** Roll back to the previous version (mock-2025-01) if the deployment introduced the regression.
2. **Short-term:** Add per-attempt timeouts with retries and backoff (already implemented in `aisvc/services.py`).
3. **Long-term:** Add a fallback provider (e.g., a secondary mock or a real model) so timeouts don't surface as 504s to users.
4. **Monitoring:** The error-rate alert pages on-call; the P95 alert flags latency regressions before they cause errors.

## Reproducibility

Run `python analyze_incident.py` to regenerate this diagnosis from the log file. The script computes per-minute metrics, identifies the onset, and matches error codes to mitigations.