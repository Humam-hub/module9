"""Diagnose logs/sample_failure.jsonl: onset, what changed, which alert, mitigation.

Run: python analyze_incident.py  -> writes reports/incident_diagnosis.md
"""
import json
from collections import Counter, defaultdict
from pathlib import Path

from aisvc.telemetry import percentile

ROOT = Path(__file__).resolve().parent
LOG = ROOT / "logs" / "sample_failure.jsonl"
OUT = ROOT / "reports" / "incident_diagnosis.md"
ERROR_RATE_ALERT = 0.10
P95_ALERT = 200.0


def minute(ts):
    return ts[:16]  # YYYY-MM-DDTHH:MM


def main():
    rows = [json.loads(l) for l in LOG.read_text(encoding="utf-8").splitlines() if l.strip()]
    reqs = sorted((r for r in rows if r.get("event", "request") == "request"), key=lambda r: r.get("ts", ""))
    if not reqs:
        print("no request rows found")
        return

    changes, last = [], None
    for r in reqs:
        v = (r.get("model_version"), r.get("prompt_version"))
        if v != last:
            changes.append((r.get("ts"), v))
            last = v

    buckets = defaultdict(list)
    for r in reqs:
        buckets[minute(r.get("ts", ""))].append(r)
    table, onset = [], None
    for m in sorted(buckets):
        rs = buckets[m]
        n = len(rs)
        errs = sum(1 for r in rs if r.get("status", 200) >= 500)
        er = round(errs / n, 3)
        p95 = percentile([r.get("latency_ms", 0) for r in rs], 95)
        alert = er > ERROR_RATE_ALERT or p95 > P95_ALERT
        if alert and onset is None:
            onset = m
        table.append((m, n, er, p95, alert))

    codes = Counter(r.get("error_code") for r in reqs
                    if onset and minute(r.get("ts", "")) >= onset and r.get("error_code"))
    prompt_flip = any(a[1][1] != b[1][1] for a, b in zip(changes, changes[1:]))
    if prompt_flip:
        mitigation = "A prompt version change coincides with the incident. Roll back to the previous prompt (v1); the release gate blocks the regressed prompt on groundedness."
    elif codes.get("PROVIDER_TIMEOUT"):
        mitigation = "Provider timeouts dominate. Add per-attempt timeouts + retries with backoff and a fallback provider; roll back the recent deploy if it introduced the regression."
    elif codes.get("PROVIDER_ERROR"):
        mitigation = "Provider errors dominate. Inspect the upstream provider, add retries/fallback, roll back the recent deploy; the error-rate alert pages on-call."
    else:
        mitigation = "Latency regressed without errors. Profile the slow path, scale out or roll back the recent deploy; the P95 alert pages on-call."

    lines = [
        "# Incident diagnosis: logs/sample_failure.jsonl", "",
        f"- Requests analysed: {len(reqs)}",
        f"- Time span: {reqs[0].get('ts')} -> {reqs[-1].get('ts')}",
        f"- Incident onset (first alerting minute): **{onset}**", "",
        "## Version timeline", "",
    ]
    for ts, v in changes:
        lines.append(f"- {ts}: model={v[0]} prompt={v[1]}")
    lines += ["", "## Per-minute metrics", "", "| minute | requests | error_rate | P95 ms | alert |", "|---|---|---|---|---|"]
    for m, n, er, p95, alert in table:
        lines.append(f"| {m} | {n} | {er} | {p95} | {'ALERT' if alert else ''} |")
    lines += ["", "## Error codes after onset", ""]
    for code, n in codes.items():
        lines.append(f"- {code}: {n}")
    lines += ["", "## Which alert would have caught it", "",
              f"- error_rate > {ERROR_RATE_ALERT} and/or latency_p95_ms > {P95_ALERT} ms (the rules used in monitor.py).",
              "", "## Mitigation", "", mitigation]
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"requests={len(reqs)} onset={onset}")
    print("version changes:", changes)
    print("error codes after onset:", dict(codes))
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()