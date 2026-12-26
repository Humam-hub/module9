# Monitoring report

Generated: 2026-12-26T11:08:28Z · model `mock-2025-01` · prompt `v1`

## Alert rules
- error_rate > 0.1
- latency_p95_ms > 200.0 ms
- input drift: PSI >= 0.25 (major drift)

## Traffic windows

| window | requests | error rate | P50 ms | P95 ms | alerts |
|---|---|---|---|---|---|
| normal | 40 | 0.0 | 2.06 | 3.75 | none |
| incident | 20 | 1.0 | 256.86 | 260.14 | error_rate 1.0 > 0.1; latency_p95_ms 260.14 > 200.0 |
| drifted | 24 | 0.0 | 2.69 | 5.73 | none |

## Input drift

- Feature: `question_length_chars` (reference n=36, current n=24)
- PSI = **7.9364** -> **major drift**
- Refusal rate: normal 0.111 -> drifted 1.0

## Interpretation

- Normal: no alerts; error rate 0 and P95 within the SLO.
- Incident: provider failures push error rate and P95 past the alert rules.
- Drifted: question lengths shift far from the reference; PSI flags major drift and the
  refusal rate jumps because the questions are off-topic for the knowledge base.
