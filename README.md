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