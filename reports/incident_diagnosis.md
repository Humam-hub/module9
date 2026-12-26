# Incident diagnosis: logs/sample_failure.jsonl

- Requests analysed: 400
- Time span: 2026-12-13T09:00:00 -> 2026-12-13T09:19:57
- Incident onset (first alerting minute): **2026-12-13T09:00**

## Version timeline

- 2026-12-13T09:00:00: model=mock-2025-01 prompt=v1
- 2026-12-13T09:12:00: model=mock-2025-02 prompt=v1

## Per-minute metrics

| minute | requests | error_rate | P95 ms | alert |
|---|---|---|---|---|
| 2026-12-13T09:00 | 20 | 0.0 | 436.4 | ALERT |
| 2026-12-13T09:01 | 20 | 0.0 | 412.7 | ALERT |
| 2026-12-13T09:02 | 20 | 0.0 | 422.4 | ALERT |
| 2026-12-13T09:03 | 20 | 0.0 | 399.6 | ALERT |
| 2026-12-13T09:04 | 20 | 0.0 | 457.4 | ALERT |
| 2026-12-13T09:05 | 20 | 0.0 | 413.2 | ALERT |
| 2026-12-13T09:06 | 20 | 0.0 | 413.2 | ALERT |
| 2026-12-13T09:07 | 20 | 0.0 | 409.8 | ALERT |
| 2026-12-13T09:08 | 20 | 0.0 | 403.5 | ALERT |
| 2026-12-13T09:09 | 20 | 0.0 | 448.6 | ALERT |
| 2026-12-13T09:10 | 20 | 0.0 | 409.8 | ALERT |
| 2026-12-13T09:11 | 20 | 0.0 | 432.4 | ALERT |
| 2026-12-13T09:12 | 20 | 0.5 | 2217.0 | ALERT |
| 2026-12-13T09:13 | 20 | 0.4 | 2285.5 | ALERT |
| 2026-12-13T09:14 | 20 | 0.35 | 2310.8 | ALERT |
| 2026-12-13T09:15 | 20 | 0.25 | 2237.0 | ALERT |
| 2026-12-13T09:16 | 20 | 0.2 | 1991.3 | ALERT |
| 2026-12-13T09:17 | 20 | 0.35 | 2352.9 | ALERT |
| 2026-12-13T09:18 | 20 | 0.3 | 2142.7 | ALERT |
| 2026-12-13T09:19 | 20 | 0.45 | 2185.3 | ALERT |

## Error codes after onset

- PROVIDER_TIMEOUT: 56

## Which alert would have caught it

- error_rate > 0.1 and/or latency_p95_ms > 200.0 ms (the rules used in monitor.py).

## Mitigation

Provider timeouts dominate. Add per-attempt timeouts + retries with backoff and a fallback provider; roll back the recent deploy if it introduced the regression.
