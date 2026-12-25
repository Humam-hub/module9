"""Track baseline (v1) and candidate (v2) evaluations in MLflow.

Run:  python track_runs.py
UI:   mlflow ui --backend-store-uri ./mlruns --port 5000
"""
import hashlib  # fingerprint the dataset (data version)
import json  # write the report artifact
import subprocess  # read the git commit (code version)
from pathlib import Path

import mlflow

from aisvc.config import Settings
from aisvc.evaluation import gate_check, load_thresholds, run_eval

ROOT = Path(__file__).resolve().parent
CASES = ROOT / "eval" / "golden_cases.jsonl"
THRESHOLDS = ROOT / "eval" / "thresholds.json"


def git_commit() -> str:
    """Code version: short hash of the current commit."""
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        return "unknown"


def file_sha256(path: Path) -> str:
    """Data version: fingerprint of the golden dataset."""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def track(prompt_version: str) -> dict:
    """Evaluate one prompt version and log everything to MLflow."""
    settings = Settings(prompt_version=prompt_version)
    report = run_eval(settings)
    gate = gate_check(report["metrics"], load_thresholds())
    report["gate"] = gate

    out = ROOT / "reports" / f"eval_{prompt_version}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")

    with mlflow.start_run(run_name=f"eval-prompt-{prompt_version}"):
        mlflow.log_params({
            "model_version": settings.model_version,
            "prompt_version": settings.prompt_version,
            "top_k": settings.top_k,
            "min_score": settings.min_score,
            "git_commit": git_commit(),
            "cases_sha256": file_sha256(CASES),
            "n_cases": report["cases"],
        })
        mlflow.log_metrics(report["metrics"])
        mlflow.log_metric("gate_passed", float(gate["passed"]))
        for artifact in (out, CASES, THRESHOLDS, ROOT / "requirements.txt"):
            mlflow.log_artifact(str(artifact))
        mlflow.set_tag("gate", "passed" if gate["passed"] else "failed")
        mlflow.set_tag("git_commit", git_commit())

    verdict = "PASSED" if gate["passed"] else "FAILED " + "; ".join(gate["failures"])
    print(f"prompt {prompt_version}: GATE {verdict}")
    return report


def main() -> None:
    mlflow.set_tracking_uri((ROOT / "mlruns").as_uri())  # local store, no server needed
    mlflow.set_experiment("module9-release-gate")
    baseline = track("v1")
    candidate = track("v2")
    print("\nmetric                        v1        v2")
    for name, a in baseline["metrics"].items():
        print(f"{name:22} {a:>10} {candidate['metrics'][name]:>9}")
    print("\nNow open the UI, select BOTH runs and click Compare:")
    print("  mlflow ui --backend-store-uri ./mlruns --port 5000")


if __name__ == "__main__":
    main()