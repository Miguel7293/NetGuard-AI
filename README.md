<p align="center">
  <img src="docs/assets/banner.svg" alt="NetGuard AI — Intelligent anomaly detection for computer networks" width="880">
</p>

<p align="center">
  <a href="https://github.com/Miguel7293/NetGuard-AI/actions/workflows/cd.yml"><img src="https://github.com/Miguel7293/NetGuard-AI/actions/workflows/cd.yml/badge.svg" alt="CD"></a>
  <a href="https://github.com/Miguel7293/NetGuard-AI/actions/workflows/retrain.yml"><img src="https://github.com/Miguel7293/NetGuard-AI/actions/workflows/retrain.yml/badge.svg" alt="Continuous Training"></a>
  <img src="https://img.shields.io/badge/python-3.11-3776AB?logo=python&logoColor=white" alt="Python 3.11">
  <img src="https://img.shields.io/badge/scikit--learn-1.5-F7931E?logo=scikitlearn&logoColor=white" alt="scikit-learn">
  <img src="https://img.shields.io/badge/MLflow-2.19-0194E2?logo=mlflow&logoColor=white" alt="MLflow">
  <img src="https://img.shields.io/badge/Azure-Container%20Apps-0078D4?logo=microsoftazure&logoColor=white" alt="Azure Container Apps">
</p>

<p align="center">
  <b><a href="https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io">Live demo</a></b> ·
  <a href="https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io/docs">API docs</a> ·
  <a href="docs/informe/informe.pdf">Technical report (ES)</a> ·
  <a href="docs/presentacion/NetGuard_AI_Moderno.pptx">Slides</a>
</p>

---

**NetGuard AI** is a network intrusion **detection** system (IDS) built on **unsupervised machine learning** and operated as a real software product: it runs in production on Microsoft Azure, and it keeps itself up to date through automated **CI/CD** and **continuous training (MLOps)** pipelines.

It learns what *normal* network traffic looks like — without attack labels — and raises an alert when a flow deviates from it. That is what makes it useful against new attacks that no signature or labelled dataset has seen yet.

> 🎓 Course project for *Aprendizaje de Máquina* (Machine Learning), second unit — Universidad Nacional del Altiplano, Puno, Peru (December 2026).

## Table of contents

- [What it does](#what-it-does)
- [How it works](#how-it-works)
- [Data and preparation](#data-and-preparation)
- [Models and results](#models-and-results)
- [MLOps and DevOps](#mlops-and-devops)
- [Architecture](#architecture)
- [Quick start](#quick-start)
- [API](#api)
- [Configuration](#configuration)
- [Deployment on Azure](#deployment-on-azure)
- [Maintenance runbook](#maintenance-runbook)
- [Repository layout](#repository-layout)
- [Documentation](#documentation)
- [Team](#team)

## What it does

<p align="center">
  <img src="docs/capturas/dashboard_en.png" alt="NetGuard AI dashboard" width="900">
</p>

| Feature | Description |
|---|---|
| **Flow log analysis** | Upload a CSV / Parquet network flow log (UNSW-NB15 / Argus / Zeek format) from the dashboard or the API. |
| **Anomaly detection** | Every flow gets a **risk score** (1.0 = decision threshold) and a severity: `medium` ≥ 1.0, `high` ≥ 1.4, `critical` ≥ 1.7. |
| **Alerts** | Alerts ranked by risk, with source, destination, protocol, service and severity; exportable to CSV. It *raises* alerts — it does not block traffic. |
| **Device grouping** | Hosts are profiled by their communication patterns and clustered with **DBSCAN**; hosts that fit no group are flagged as **outlier devices**. |
| **Network statistics** | Normal vs. anomalous traffic over time, alerts by service/protocol, traffic volume. |
| **Model & system status** | Served model version, test metrics, threshold and API counters, live. |
| **REST API** | `/api/predict` for real-time scoring and `/api/analyze` for files — ready for integration with a SIEM. OpenAPI docs at `/docs`. |
| **Bilingual UI** | English / Spanish switch (or `?lang=es`), remembered per browser. |

## How it works

```mermaid
flowchart LR
    A[Flow log<br/>CSV / Parquet] --> B[ETL<br/>validate + features]
    B --> C[Preprocessing<br/>log1p · z-score · one-hot]
    C --> D[Isolation Forest<br/>anomaly score]
    D --> E[Risk = score / threshold<br/>severity]
    E --> F[Alerts + statistics]
    B --> G[Per-host profiles]
    G --> H[DBSCAN<br/>device groups + outliers]
    F --> I[Dashboard · REST API]
    H --> I
```

The project follows **CRISP-ML(Q)** (Studer et al., 2021), the CRISP-DM extension with quality assurance at every phase and an explicit *monitoring and maintenance* phase. The automation (CI/CD + continuous training) corresponds to **level 2 of Google's MLOps maturity model**.

| CRISP-ML(Q) phase | In this project |
|---|---|
| Business & data understanding | Unsupervised IDS on UNSW-NB15; PR-AUC as the success metric |
| Data preparation | `src/netguard/etl.py`, `pipelines/prepare_data.py` |
| Modelling | `src/netguard/models.py`, `src/netguard/training.py` (grid search) |
| Evaluation | PR-AUC / ROC-AUC / recall per attack family, quality gate in CI |
| Deployment | Docker image → Azure Container Registry → Azure Container Apps |
| Monitoring & maintenance | Data + prediction drift, `retrain.yml`, champion/challenger |

## Data and preparation

**Dataset:** [UNSW-NB15](https://research.unsw.edu.au/projects/unsw-nb15-dataset) (UNSW Canberra, 2015) — **2.06 M** real network flows, **4.8 %** attacks, **9 attack families** (DoS, exploits, reconnaissance, backdoor, fuzzers, shellcode, …), 49 attributes extracted with Argus and Bro/Zeek.

**Temporal split** — we train on the past and simulate the future, so there is no temporal leakage:

| Day | Flows | Attacks | Used for |
|---|---|---|---|
| 2015-01-22 | 1,023,197 | 1.4 % | **Baseline**: 120k-flow sample → train 72k / valid 24k / test 24k |
| 2015-02-18 | 1,036,218 | 8.2 % | **Production simulation**: 13 hourly batches of 15k flows that "arrive" over time |

Labels are **never used for training** — only to evaluate and to calibrate the alert threshold, as an analyst's feedback would.

**Preparation steps** (the data-preparation phase of CRISP-ML(Q), with standard techniques justified by the data distribution):

1. **Validation** — minimum schema, types, invalid values and duplicates (`SchemaError` on bad input).
2. **Feature engineering** — bytes/packets ratios, bytes per packet, destination-port class.
3. **Leakage removal** — drop `sttl`, `dttl`, `ct_state_ttl` (lab artefacts that reveal the label), `stcpb`/`dtcpb` (random), raw IPs and ports.
4. **`log1p`** on heavy-tailed volumes (bytes, packets, loads).
5. **z-score standardisation** — LOF, DBSCAN and the autoencoder are distance-based.
6. **One-hot** encoding with fixed categories (protocol, state, service, port class).

Result: **37 numeric + 4 categorical** features. The `ColumnTransformer` lives **inside the model** and is fitted on train only — no leakage and no training/serving skew.

## Models and results

| Model | Idea | Role |
|---|---|---|
| **Isolation Forest** (Liu et al., 2008) | Anomalies are isolated with few random splits | ✅ **Production champion** |
| Local Outlier Factor (Breunig et al., 2000) | Local density vs. neighbours | Candidate |
| Autoencoder (MLP) | Reconstruction error | Candidate |
| **DBSCAN** (Ester et al., 1996) | Density-based clustering, noise = outliers | Device grouping |

**Training:** grid search over 14 configurations (8 Isolation Forest, 2 LOF, 4 autoencoder) selected by **PR-AUC** on validation — with 1.6 % attacks, ROC-AUC and accuracy are misleading. The alert threshold maximises F1 on validation. Best: Isolation Forest with `n_estimators=200`, `max_samples=256`, `max_features=0.6`.

**Test split (24,000 unseen flows, model v1):**

| Model | ROC-AUC | PR-AUC | Precision | Recall | F1 |
|---|---|---|---|---|---|
| **Isolation Forest** | **0.984** | **0.360** (22× random) | 0.419 | 0.696 | 0.523 |
| Autoencoder | 0.930 | 0.231 | 0.369 | 0.225 | 0.280 |
| LOF | 0.569 | 0.035 | 0.080 | 0.058 | 0.067 |

- Recall by attack family: *generic* 95 %, *shellcode* 83 %, *analysis* 78 %, *fuzzers* 70 %, *reconnaissance* 63 %, *DoS* 61 %, *exploits* 55 %, *backdoor* 50 %; false alarms on 1.6 % of normal traffic.
- LOF fails because massive, repetitive attacks form **dense** regions — they are not *locally* rare.
- **More data ≠ better model:** training Isolation Forest on the full baseline day (839k flows) gives the same PR-AUC (0.344 vs 0.331) and is 23.6× slower, so training is capped at 60k rows (`reports/experiments/data_size.csv`).
- **DBSCAN** finds 4 device groups (silhouette 0.882, ARI 0.81 vs. real subnet roles) and isolates **all 4 attacker hosts** as outliers — without labels.
- After the first automatic retraining, production model **v2** detects **89.9 %** of the attacks in the demo traffic (v1: 77.2 %) with 58.9 % precision.

<p align="center">
  <img src="docs/informe/figuras/model_comparison.png" alt="Model comparison" width="48%">
  <img src="docs/informe/figuras/device_clusters.png" alt="DBSCAN device groups" width="48%">
</p>

## MLOps and DevOps

Three GitHub Actions workflows keep the product alive without manual work:

| Workflow | Trigger | What it does |
|---|---|---|
| **CI** — [`ci.yml`](.github/workflows/ci.yml) | Every pull request and feature-branch push; reused at the start of every CD run | `ruff` lint · **23 tests** (ETL, models, drift, devices, storage, API, end-to-end retraining) · **quality gate** (ROC-AUC > 0.85) · Docker build + container smoke test |
| **CD** — [`cd.yml`](.github/workflows/cd.yml) | Every push to `main`, or after a promotion | CI → pull the production model from Blob Storage → build & push image `<sha>-m<version>` to ACR → new Container Apps revision → smoke test in production (checks the served model version) |
| **CT** — [`retrain.yml`](.github/workflows/retrain.yml) | Mondays 06:00 UTC, or manual | Ingest new batches → **data drift** (PSI + Kolmogorov-Smirnov) + **prediction drift** (alert rate) → retrain on a self-cleaning window → **champion vs. challenger** on the same hold-out → MLflow registry (alias `champion`) → automatic redeploy |

```mermaid
flowchart LR
    N[New flow batches<br/>Blob: incoming/] --> E[ETL]
    E --> D{Drift?<br/>PSI/KS · alert rate}
    D -- no --> K[Keep champion]
    D -- yes --> R[Retrain<br/>grid search]
    R --> C{Challenger ≥ champion<br/>and PR-AUC ≥ 0.30?}
    C -- no --> X[Reject · tag in MLflow]
    C -- yes --> P[Promote · alias champion]
    P --> CD[CD: build · push · deploy]
```

**Verified in the cloud** (real GitHub Actions runs against Azure):

| Cycle | New batches | Drift | Decision |
|---|---|---|---|
| 1 | 2 | 4/41 features; alert rate **4.24×** expected | Retrained, challenger 0.5015 vs champion 0.4786 PR-AUC → **promoted v1 → v2**, redeployed automatically |
| 2 | 3 | 0/41; alert rate 1.68× | No drift → **kept v2** |
| 3 | 0 | — | No new data → nothing to do |

Rejection of a worse challenger is covered by the integration test `tests/test_retrain_pipeline.py` and was shown in local runs. Full evidence: [`docs/evidencias/`](docs/evidencias/README.md).

## Architecture

```mermaid
flowchart LR
    S[Network sensor] --> B1[(Blob Storage<br/>netguard-data)]
    B1 --> GA[GitHub Actions<br/>CT pipeline]
    GA <--> ML[(MLflow<br/>tracking + registry)]
    GA --> B2[(Blob Storage<br/>netguard-models/production)]
    B2 --> CD[GitHub Actions<br/>CI / CD]
    CD --> ACR[(Azure Container<br/>Registry)]
    ACR --> ACA[Azure Container Apps<br/>FastAPI + dashboard]
    ACA --> U[SOC analysts · SIEM]
    ACA -.logs.-> LA[Log Analytics]
```

| Component | Service |
|---|---|
| Web app + API | Azure Container Apps (scale-to-zero, HTTPS) |
| Images | Azure Container Registry |
| Data, models, MLflow artefacts | Azure Blob Storage |
| Logs & monitoring | Log Analytics |
| CI / CD / CT | GitHub Actions (Service Principal, secrets in GitHub) |

## Quick start

Requirements: Python 3.11, Git; Docker optional.

```bash
git clone https://github.com/Miguel7293/NetGuard-AI.git && cd NetGuard-AI
python -m venv .venv && source .venv/Scripts/activate   # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt && pip install -e .

python scripts/download_data.py               # UNSW-NB15 flows -> data/raw/
python -m pipelines.prepare_data              # ETL + reference splits + incoming batches
python -m pipelines.train                     # tune, train and register model v1
uvicorn app.main:app --reload                 # http://localhost:8000  (API docs: /docs)
```

Simulate production and continuous training:

```bash
python scripts/simulate_traffic.py --batches 3   # new log batches "arrive"
python -m pipelines.retrain                      # drift check -> retrain -> champion/challenger
mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db
```

Tests and lint: `pytest -v && ruff check .`

With Docker (after training, which writes the model to `models/production/`): `docker build -t netguard-ai . && docker run -p 8000:8000 netguard-ai`

> Without `AZURE_STORAGE_CONNECTION_STRING` everything runs against the local folder `storage_local/`; with it, against Azure Blob Storage. Add `--upload` to `prepare_data` / `train` to publish to the cloud.

## API

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Web dashboard |
| GET | `/api/health` | Liveness + served model version |
| GET | `/api/model` | Production model metadata (type, hyper-parameters, threshold, metrics) |
| GET | `/api/metrics` | Operational counters (requests, flows scored, alerts, uptime) |
| POST | `/api/predict` | Score a list of flows in real time |
| POST | `/api/analyze` | Upload a CSV/Parquet flow log (≤ 25 MB): alerts, statistics, device groups |
| GET | `/api/dashboard` | Latest analysis shown in the dashboard |
| GET | `/api/sample` | Sample flow log to try the analyzer |

```bash
URL=https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io

curl -s -X POST $URL/api/predict -H 'content-type: application/json' \
  -d '[{"protocol":"tcp","service":"-","state":"INT","dur":0.000003,"sbytes":1000000,"dbytes":0,"spkts":2000,"dpkts":0,"sload":900000000}]'
# -> [{"anomaly_score": ..., "risk": ..., "is_anomaly": true, "severity": "...", "model_version": "2"}]
```

## Configuration

Everything lives in a single file, [`params.yaml`](params.yaml) — change a value, not the code:

| Section | Controls |
|---|---|
| `data` | raw file, baseline / incoming days, sample sizes, split ratios |
| `training` | max training rows (60k), hyper-parameter grids, selection metric |
| `devices` | DBSCAN `eps` / `min_samples` grid |
| `drift` | PSI threshold 0.25, KS p-value 0.01, max drift share 30 %, max alert-rate ratio 2× |
| `promotion` | metric (PR-AUC), minimum improvement, minimum PR-AUC 0.30 |
| `alerts.severity` | risk cut-points for medium / high / critical |

## Deployment on Azure

One-time provisioning (idempotent) with the Azure CLI logged in:

```bash
bash infra/azure_setup.sh
```

It creates the resource group, Storage account (`netguard-data`, `netguard-models`), Container Registry, Log Analytics, a Container Apps environment (workload-profiles mode, required to pull from a private ACR) and the app; it also creates the Service Principal and stores `AZURE_CREDENTIALS`, `AZURE_STORAGE_CONNECTION_STRING` and the repo variables in GitHub. After that, every push to `main` deploys automatically.

## Maintenance runbook

| Task | How |
|---|---|
| Force a retraining | `gh workflow run retrain.yml -f simulate_batches=2` (or `-f force=true`) |
| See what the CT decided | Actions → *CT - Continuous Training* → run summary + `retrain-reports` artefact |
| Inspect model versions | `mlflow ui` → *Models* → `netguard-anomaly-detector` (alias `champion`) |
| Roll back the app | Azure Portal → Container App → *Revisions* → activate the previous revision |
| Check production | `curl $URL/api/health` · Log Analytics for container logs |
| Avoid cold start (demo day) | `az containerapp update -n netguard-ai -g netguard-rg --min-replicas 1` |
| Tear everything down | `az group delete -n netguard-rg` |

## Repository layout

```
├── app/                    FastAPI app (main.py) + dashboard (templates/, static/)
├── src/netguard/           ML package
│   ├── etl.py              log validation + feature engineering
│   ├── models.py           Isolation Forest / LOF / Autoencoder, metrics, grid search
│   ├── devices.py          host profiling + DBSCAN
│   ├── drift.py            data drift (PSI + Kolmogorov-Smirnov)
│   ├── training.py         shared training routine (MLflow logging)
│   ├── registry.py         model bundle + MLflow model registry
│   ├── storage.py          Azure Blob / local storage abstraction
│   ├── inference.py        online scoring, alerts, statistics
│   └── plots.py            report figures
├── pipelines/
│   ├── prepare_data.py     1 · ETL → reference splits + incoming batches
│   ├── train.py            2 · initial training, tuning, registration
│   ├── retrain.py          3 · continuous training (drift → retrain → promote)
│   └── experiment_data_size.py   training-size experiment
├── scripts/                download_data.py, simulate_traffic.py, train_smoke_model.py (CI)
├── tests/                  unit, API and pipeline integration tests (pytest)
├── infra/azure_setup.sh    Azure provisioning + GitHub secrets
├── .github/workflows/      ci.yml · cd.yml · retrain.yml
├── data/sample/            small committed samples (tests, demo)
├── reports/                training report, figures, experiments
├── docs/                   report (LaTeX/PDF), slides, evidence, screenshots, assets
├── params.yaml             single source of configuration
├── Dockerfile
└── requirements*.txt       serving / training / development dependencies
```

## Documentation

- 📄 **Technical report** (Spanish, for the IT team that maintains the app): [`docs/informe/informe.pdf`](docs/informe/informe.pdf)
- 📊 **Slides**: [`docs/presentacion/NetGuard_AI_Moderno.pptx`](docs/presentacion/NetGuard_AI_Moderno.pptx) · speaker script: [`docs/presentacion/guion.md`](docs/presentacion/guion.md)
- 🧪 **Cloud evidence** of the CI/CD/CT runs: [`docs/evidencias/README.md`](docs/evidencias/README.md)

## Team

| | |
|---|---|
| **Students** | Miguel Ángel Llusca Surco · Cristian Junior Cunurana Calderón · María Vanesa Yucra Mendoza · Cyntia Mariela Huanca Chahuara |
| **Instructor** | Mayenka Fernández Chambi |
| **Course** | Aprendizaje de Máquina — Universidad Nacional del Altiplano, Puno |

<sub>Dataset: N. Moustafa and J. Slay, “UNSW-NB15: a comprehensive data set for network intrusion detection systems”, MilCIS 2015.</sub>
