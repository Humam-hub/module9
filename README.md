# Observable AI Service

A production-style FastAPI backend for the PSEB AI Engineering Bootcamp (Module 9). Employees ask questions about company policies; the service retrieves relevant passages and returns grounded answers. The project demonstrates evaluation, monitoring, safe release, and rollback.

## Setup

```bash
git clone https://github.com/Humam-hub/module9.git
cd module9

python3 -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate

pip install -r requirements.txt

export MLFLOW_ALLOW_FILE_STORE=true   # MLflow 3.x: opt out of the file-store restriction

python -m pytest                                        # expect 22 passed
python evaluate.py                                      # expect GATE: PASSED
python evaluate.py --prompt-version v2                  # expect GATE: FAILED groundedness 0.6 < 0.9

## Run the service

```bash
uvicorn aisvc.main:app --port 8000
```

In another terminal:

```bash
python smoke_test.py
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/v1/version
curl http://127.0.0.1:8000/v1/metrics
```

Every response carries `X-Request-ID`; the server prints one JSON log line per request with
`request_id`, `latency_ms`, `model_version`, `prompt_version`, status, tokens and cost.

## MLflow tracking (Section 02)

```bash
python track_runs.py
mlflow ui --backend-store-uri ./mlruns --port 5000
```

Open http://127.0.0.1:5000 -> experiment `module9-release-gate` -> select both runs -> **Compare**.
Evidence: `screenshots/mlflow_comparison.jpg`.

## Monitoring, alerts and drift (Section 04)

```bash
python monitor.py
```

Simulates 84 requests in three windows and writes `logs/traffic_*.jsonl` plus
`reports/monitoring_report.{json,md}`. Alert rules: error_rate > 0.10, latency_p95_ms > 200.
Input drift uses PSI on question length (>= 0.25 = major drift).

## Incident diagnosis

```bash
python analyze_incident.py
```

Diagnoses `logs/sample_failure.jsonl` -> `reports/incident_diagnosis.md`.
Narrative: `reports/incident_narrative.md`.

## Rollback and recovery (Section 05)

```bash
git checkout v1.1.0-rc.1   # blocked candidate: gate fails on groundedness
python evaluate.py --prompt-version v2

git checkout v1.0.0        # known-good baseline
python -m pytest           # 17 passed
python evaluate.py         # GATE: PASSED

git checkout main          # back to current work (22 tests)
```

CI evidence: run #7 on tag `v1.1.0-rc.1` failed at the evaluation gate (release job skipped);
runs on `main` are green. See the Actions tab.

## Evidence map

| Requirement | Where to look |
|---|---|
| AI service | `aisvc/`, `smoke_test.py` |
| MLflow runs | `track_runs.py`, `screenshots/mlflow_comparison.jpg` |
| Golden dataset + gate | `eval/`, `evaluate.py`, `reports/eval_v1.json`, `reports/eval_v2.json` |
| Monitoring + drift | `monitor.py`, `logs/traffic_*.jsonl`, `reports/monitoring_report.md` |
| Incident | `analyze_incident.py`, `reports/incident_diagnosis.md`, `reports/incident_narrative.md` |
| CI / versioning / rollback | `.github/workflows/ci.yml`, tags `v1.0.0` + `v1.1.0-rc.1`, Actions tab |
| Security triage | `SECURITY.md` |
| Release notes / model card | `RELEASE.md`, `MODEL_CARD.md` |