# NetGuard AI

**Intelligent anomaly detection for computer networks** - unsupervised machine learning in production, with automated maintenance and continuous integration (MLOps) on Microsoft Azure.

NetGuard AI analyzes network flow logs, detects traffic that deviates from normal behaviour, groups devices by their communication patterns, raises alerts with a severity level and shows network activity statistics in a web dashboard.

| | |
|---|---|
| **Models** | Isolation Forest, Local Outlier Factor, Autoencoder (anomaly detection) - DBSCAN (device grouping) |
| **Dataset** | [UNSW-NB15](https://research.unsw.edu.au/projects/unsw-nb15-dataset) network flows (2.06 M flows, 9 attack families) |
| **App** | FastAPI REST API + web dashboard, Docker |
| **MLOps** | GitHub Actions (CI / CD / Continuous Training), MLflow model registry, data & prediction drift detection |
| **Cloud** | Azure Container Apps, Azure Container Registry, Azure Blob Storage, Log Analytics |

## Architecture

```
 network sensor ──► Blob: netguard-data/incoming/   (raw flow logs, hourly batches)
                               │
   GitHub Actions CT (weekly / manual) ── ETL ─► drift check ─► retrain ─► champion vs challenger
                               │                                              │ promoted?
                     MLflow (tracking + registry)                              ▼
                     Blob: netguard-models/production  ──► GitHub Actions CD ─► ACR image ─► Azure Container App
                                                                                              │
                                                    users / SOC analysts ◄── dashboard + REST API
```

## Repository layout

```
├── app/                    FastAPI application (main.py) + dashboard (templates/, static/)
├── src/netguard/           ML package
│   ├── etl.py              log extraction/validation + feature engineering
│   ├── models.py           Isolation Forest / LOF / Autoencoder detectors, metrics, grid search
│   ├── devices.py          device profiling + DBSCAN clustering
│   ├── drift.py            data drift (PSI + Kolmogorov-Smirnov)
│   ├── training.py         shared training routine (MLflow logging)
│   ├── registry.py         model bundle persistence + MLflow model registry
│   ├── storage.py          Azure Blob Storage / local storage abstraction
│   ├── inference.py        online scoring, alerts, statistics
│   └── plots.py            report figures
├── pipelines/
│   ├── prepare_data.py     pipeline 1: ETL of the dataset -> reference splits + incoming batches
│   ├── train.py            pipeline 2: initial training, tuning, registration
│   └── retrain.py          pipeline 3: continuous training (drift -> retrain -> promote)
├── scripts/                simulate_traffic.py (new log batches), train_smoke_model.py (CI)
├── tests/                  unit, API and pipeline integration tests (pytest)
├── infra/azure_setup.sh    one-time Azure provisioning + GitHub secrets
├── .github/workflows/      ci.yml, cd.yml, retrain.yml
├── data/sample/            small committed samples (tests, demo)
├── docs/informe/           technical report (LaTeX)
├── params.yaml             single source of configuration (data, grids, drift, promotion)
├── Dockerfile
└── requirements*.txt       serving / training / development dependencies
```

## Quick start (local)

```bash
python -m venv .venv && source .venv/Scripts/activate     # Windows Git Bash (Linux/macOS: .venv/bin/activate)
pip install -r requirements-dev.txt && pip install -e .

python scripts/download_data.py              # UNSW-NB15 flows -> data/raw/
python -m pipelines.prepare_data --upload    # ETL + reference splits + batches into storage
python -m pipelines.train --upload           # train, tune, register model v1
uvicorn app.main:app --reload                # http://localhost:8000  (API docs: /docs)

python scripts/simulate_traffic.py --batches 3   # new logs arrive
python -m pipelines.retrain                      # drift check -> retrain -> champion/challenger
mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db   # experiment tracking & registry
pytest -v && ruff check .
```

Without `AZURE_STORAGE_CONNECTION_STRING` everything runs against `storage_local/`; with it, against Azure Blob Storage.

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Web dashboard |
| GET | `/api/health` | Liveness + served model version |
| GET | `/api/model` | Production model metadata (metrics, hyper-parameters) |
| GET | `/api/metrics` | Operational counters (requests, flows scored, alerts, uptime) |
| POST | `/api/predict` | Score a list of flows in real time |
| POST | `/api/analyze` | Upload a CSV/Parquet flow log: alerts, statistics, device groups |
| GET | `/api/dashboard` | Latest analysis shown in the dashboard |
| GET | `/api/sample` | Sample flow log to try the analyzer |

## CI/CD and continuous training

* **CI** (`ci.yml`) - every pull request / feature branch: ruff lint, 23 tests (ETL, models, model quality gate, drift, devices, storage, API, end-to-end retraining pipeline), Docker build and container smoke test.
* **CD** (`cd.yml`) - every push to `main`: CI, pull the production model from Blob Storage, build and push the image to ACR, roll out a new Container Apps revision, smoke-test production.
* **CT** (`retrain.yml`) - every Monday 06:00 UTC or on demand: ingest new batches, data drift (PSI/KS) + prediction drift (alert rate), retrain when needed, champion vs challenger on the same hold-out, MLflow registration, and automatic redeployment when the challenger is promoted.
