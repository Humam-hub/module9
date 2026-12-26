"""Monitoring demo (Section 04): 30+ requests, error rate + P95, alert trigger, input drift.

Three windows against the real app (in-process):
  normal   - healthy traffic (valid + a few invalid requests)
  incident - provider failures + added latency -> error-rate and P95 alerts fire
  drifted  - off-topic, much longer questions -> PSI input-drift alert

Outputs: logs/traffic_*.jsonl (real middleware lines) + reports/monitoring_report.{json,md}
Run: python monitor.py
"""
import json
import logging
import time
from pathlib import Path

from fastapi.testclient import TestClient

from aisvc.config import Settings
from aisvc.drift import drift_label, psi
from aisvc.evaluation import load_cases
from aisvc.main import create_app
from aisvc.telemetry import JsonFormatter, log_event

ROOT = Path(__file__).resolve().parent
LOGS = ROOT / "logs"
REPORTS = ROOT / "reports"

ALERT_RULES = {"error_rate": 0.10, "latency_p95_ms": 200.0}
DRIFT_THRESHOLD = 0.25  # PSI >= 0.25 = major drift

DRIFTED_QUESTIONS = [
    "Please write a detailed five hundred word essay about the history of the Roman Empire, covering its rise, the transition from republic to empire, the major emperors, and the eventual fall of the western half.",
    "Can you explain in depth how photosynthesis works at the molecular level, including the light dependent reactions, the Calvin cycle, and the role of ATP and NADPH in producing glucose?",
    "I would like a comprehensive comparison of the Python and Rust programming languages for building high performance backend services, including memory safety, concurrency models, and ecosystem maturity.",
    "Describe the main causes of the French Revolution and explain how the social structure of the three estates, the financial crisis, and Enlightenment ideas combined to trigger the events of 1789.",
    "Could you give me a thorough overview of how large language models are trained, covering tokenization, pretraining on large corpora, fine tuning, and reinforcement learning from human feedback?",
    "Write a long creative story about a lighthouse keeper who discovers a mysterious door at the bottom of the sea, with vivid descriptions of the setting and the characters emotions throughout.",
    "Explain the theory of general relativity in detail, including how mass curves spacetime, what the equivalence principle means, and how predictions like gravitational lensing have been confirmed.",
    "I need a detailed meal plan for a marathon training week, with breakfast, lunch, dinner and snacks for each day, plus hydration strategy and carbohydrate loading before race day.",
    "Summarize the plot of every major Shakespeare tragedy and compare how each one explores themes of ambition, jealousy, revenge, and the downfall of the protagonist in considerable depth.",
    "Give me an in depth explanation of how a modern central processing unit executes instructions, covering pipelining, branch prediction, cache hierarchies, and out of order execution.",
    "Please describe the water cycle in great detail, including evaporation, condensation, precipitation, infiltration, runoff, and how human activity is altering each of these stages.",
    "Write an extended analysis of the causes and consequences of the 2008 global financial crisis, covering subprime mortgages, securitization, leverage, and the regulatory response afterwards.",
]


def make_client(logfile: Path, **overrides):
    """Fresh app; capture its structured log lines to a file."""
    app = create_app(Settings(log_to_stdout=False, **overrides))
    client = TestClient(app)
    handler = logging.FileHandler(logfile, mode="w", encoding="utf-8")
    handler.setFormatter(JsonFormatter())
    logging.getLogger("aisvc").addHandler(handler)
    return client, handler


def close(handler):
    logging.getLogger("aisvc").removeHandler(handler)
    handler.close()


def window(client, questions, invalid=0):
    """Send traffic; return (metrics snapshot, question lengths, refusal rate)."""
    lengths, refused, valid = [], 0, 0
    for q in questions:
        r = client.post("/v1/ask", json={"question": q})
        if r.status_code == 200:
            valid += 1
            lengths.append(len(q))
            refused += int(r.json().get("refused", False))
    for _ in range(invalid):
        client.post("/v1/ask", json={"question": "hi"})  # too short -> 422
    snap = client.app.state.metrics.snapshot()
    return snap, lengths, round(refused / valid, 3) if valid else 0.0


def alerts_for(snapshot):
    fired = []
    if snapshot["error_rate"] > ALERT_RULES["error_rate"]:
        fired.append(f"error_rate {snapshot['error_rate']} > {ALERT_RULES['error_rate']}")
    if snapshot["latency_p95_ms"] > ALERT_RULES["latency_p95_ms"]:
        fired.append(f"latency_p95_ms {snapshot['latency_p95_ms']} > {ALERT_RULES['latency_p95_ms']}")
    return fired


def write_markdown(report):
    w, d = report["windows"], report["drift"]
    lines = [
        "# Monitoring report", "",
        f"Generated: {report['generated_at']} · model `{report['model_version']}` · prompt `{report['prompt_version']}`",
        "", "## Alert rules",
        f"- error_rate > {ALERT_RULES['error_rate']}",
        f"- latency_p95_ms > {ALERT_RULES['latency_p95_ms']} ms",
        f"- input drift: PSI >= {DRIFT_THRESHOLD} (major drift)",
        "", "## Traffic windows", "",
        "| window | requests | error rate | P50 ms | P95 ms | alerts |",
        "|---|---|---|---|---|---|",
    ]
    for name in ("normal", "incident", "drifted"):
        s = w[name]
        lines.append(f"| {name} | {s['requests']} | {s['error_rate']} | {s['latency_p50_ms']} | {s['latency_p95_ms']} | {'; '.join(s['alerts']) or 'none'} |")
    lines += [
        "", "## Input drift", "",
        f"- Feature: `{d['feature']}` (reference n={d['reference_n']}, current n={d['current_n']})",
        f"- PSI = **{d['psi']}** -> **{d['label']}**",
        f"- Refusal rate: normal {d['refusal_rate_normal']} -> drifted {d['refusal_rate_drifted']}",
        "", "## Interpretation", "",
        "- Normal: no alerts; error rate 0 and P95 within the SLO.",
        "- Incident: provider failures push error rate and P95 past the alert rules.",
        "- Drifted: question lengths shift far from the reference; PSI flags major drift and the",
        "  refusal rate jumps because the questions are off-topic for the knowledge base.",
    ]
    (REPORTS / "monitoring_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    LOGS.mkdir(exist_ok=True)
    REPORTS.mkdir(exist_ok=True)
    base = Settings()
    questions = [c.question for c in load_cases()]

    # 1) normal: 36 valid (cycle the 20 golden questions) + 4 invalid = 40 requests
    c, h = make_client(LOGS / "traffic_normal.jsonl")
    normal, ref_lengths, normal_refusal = window(c, [questions[i % len(questions)] for i in range(36)], invalid=4)
    close(h)

    # 2) incident: provider errors + 250 ms latency, 20 requests -> alerts fire
    c, h = make_client(LOGS / "traffic_incident.jsonl", simulate_failure="error", provider_delay_ms=250)
    incident, _, _ = window(c, questions)
    fired = alerts_for(incident)
    for msg in fired:
        log_event(level=logging.ERROR, event="alert", rule=msg, model_version=base.model_version)
    close(h)

    # 3) drifted: 24 long off-topic questions -> PSI drift alert
    c, h = make_client(LOGS / "traffic_drifted.jsonl")
    drifted, cur_lengths, drift_refusal = window(c, [DRIFTED_QUESTIONS[i % len(DRIFTED_QUESTIONS)] for i in range(24)])
    score = psi(ref_lengths, cur_lengths)
    label = drift_label(score)
    if score >= DRIFT_THRESHOLD:
        log_event(level=logging.WARNING, event="drift_alert", psi=score, label=label, feature="question_length_chars")
    close(h)

    report = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model_version": base.model_version, "prompt_version": base.prompt_version,
        "alert_rules": ALERT_RULES, "drift_threshold": DRIFT_THRESHOLD,
        "windows": {
            "normal": {**normal, "alerts": alerts_for(normal), "refusal_rate": normal_refusal},
            "incident": {**incident, "alerts": fired},
            "drifted": {**drifted, "alerts": alerts_for(drifted), "refusal_rate": drift_refusal},
        },
        "drift": {
            "feature": "question_length_chars", "reference_n": len(ref_lengths), "current_n": len(cur_lengths),
            "psi": score, "label": label,
            "refusal_rate_normal": normal_refusal, "refusal_rate_drifted": drift_refusal,
        },
    }
    (REPORTS / "monitoring_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    write_markdown(report)

    total = sum(w["requests"] for w in report["windows"].values())
    print(f"total requests: {total}")
    for name, s in report["windows"].items():
        print(f"  {name:9} requests={s['requests']:3} error_rate={s['error_rate']:.2f} p95={s['latency_p95_ms']}ms alerts={s['alerts'] or 'none'}")
    print(f"  drift     PSI={score} ({label})")


if __name__ == "__main__":
    main()