# NetGuard AI

Intelligent anomaly detection for computer networks using unsupervised machine learning and MLOps.

NetGuard AI analyzes network traffic flows, detects anomalous behavior (Isolation Forest, Local Outlier Factor, Autoencoder), groups devices by their communication patterns (DBSCAN), raises alerts and shows network activity statistics.

## Stack

- **ML:** scikit-learn (Isolation Forest, LOF, DBSCAN, Autoencoder), MLflow model registry
- **App:** FastAPI + web dashboard, Docker
- **CI/CD & MLOps:** GitHub Actions (tests, build, deploy, scheduled retraining, data drift detection)
- **Cloud:** Microsoft Azure (Container Apps, Container Registry, Blob Storage)
- **Dataset:** UNSW-NB15

> Project for the course *Aprendizaje de Máquina* - Second unit.
