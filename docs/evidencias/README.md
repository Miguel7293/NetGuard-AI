# Evidencias: mantenimiento (CT) e integración/despliegue continuo en la nube

Fecha de ejecución: 14-12-2026. Todas las ejecuciones corrieron en GitHub Actions (`Miguel7293/NetGuard-AI`)
contra la infraestructura real de Azure. Los datos de abajo se copiaron de los logs y artefactos de los runs.

- Aplicación en producción: https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io
  (entorno de Container Apps `netguard-env-std`; la URL anterior `...proudplant-c16d3769...` ya no existe).
- Captura del dashboard de producción (provisional, modelo v1, Edge headless):
  [`dashboard_produccion.png`](dashboard_produccion.png), copiada a `docs/informe/figuras/dashboard.png`.
  El dashboard se está rediseñando, así que esta captura se reemplazará tras el próximo despliegue.

## 1. IC + CD

| Run | Workflow | Conclusión | Notas |
|---|---|---|---|
| [49239841354](https://github.com/Miguel7293/NetGuard-AI/actions/runs/49239841354) | CD - Deploy to Azure (incluye `ci.yml`) | success | Lint, pruebas, build + smoke test de Docker, push a ACR y despliegue. `/api/health` → `{"status":"ok","model_version":"1","app_version":"1.0.0"}` |

`ci.yml` no tiene ejecuciones independientes: se ejecuta como workflow reutilizable dentro de CD
(jobs `ci / Lint & tests` y `ci / Docker build & smoke test`) y también dentro del redespliegue de CT.
En el redespliegue del ciclo 1 de CT, `ruff check` dio "All checks passed!" y `pytest` reportó 23 passed.

### Incidencias resueltas

| Run | Conclusión | Paso | Causa | Solución |
|---|---|---|---|---|
| [49236117684](https://github.com/Miguel7293/NetGuard-AI/actions/runs/49236117684) | failure | Deploy new revision to Azure Container Apps | `ExpressRevisionSuffixNotSupported`: el sufijo de revisión no está soportado en entornos *express* | Se quitó `--revision-suffix` (commit 5b7bedb) |
| [49237007090](https://github.com/Miguel7293/NetGuard-AI/actions/runs/49237007090) | failure | Deploy new revision to Azure Container Apps | `Authentication failed when pulling container image 'netguardacr6080fb.azurecr.io/netguard-ai:5b7bedb-m1'`: el entorno *express* no puede descargar imágenes de un ACR privado | Se recreó el entorno como `netguard-env-std` (estándar) |
| [49237886383](https://github.com/Miguel7293/NetGuard-AI/actions/runs/49237886383) | failure | Deploy new revision to Azure Container Apps | Mismo error de autenticación con ACR (el entorno todavía era *express*) | Ídem; el siguiente CD (49239841354) fue exitoso |

## 2. Entrenamiento continuo (CT, `retrain.yml`)

Resumen extraído con
`gh run view <id> --log | grep -E "drift:|champion on new data|decision:|training window|holdout|promoted|no new data"`
(filtrado al job `Monitor, retrain & evaluate`). Los artefactos están en `run_<id>/`.

### Ciclo 1: `simulate_batches=2`: se promueve el modelo v2

- Run: https://github.com/Miguel7293/NetGuard-AI/actions/runs/49240685981 (conclusión: **success**)
- Jobs: `Monitor, retrain & evaluate` ✓; `Redeploy promoted model` (ci / Lint & tests ✓, ci / Docker build & smoke test ✓, Build, push & deploy ✓)

```
drift: 4/41 features (10%) dataset_drift=False
champion on new data: pr_auc=0.5156 alert_rate=0.112 (expected 0.026, x4.2) prediction_drift=True
decision: retrain: prediction drift
training window: excluded 2,054 of 18,000 recent flows flagged by champion
holdout pr_auc: champion=0.4786 challenger=0.5015 -> PROMOTE
model v2 promoted to production
```

- Variables con drift (PSI): `ackdat` 0.372, `ct_dst_src_ltm` 0.331, `sintpkt` 0.262, `dintpkt` 0.260
  (drift_share 0.0976 < máximo 0.3, por eso `dataset_drift=False`). Ratio de alertas 4.24 → drift de predicción.
- ETL: 2 lotes × 15 000 filas, 0 duplicados, 0 inválidos.
- Verificación tras el redespliegue: `/api/health` → `{"status":"ok","model_version":"2","app_version":"1.0.0"}` ✓
- Artefactos: `run_49240685981/retrain-reports-1/` (drift_report.json, retrain_report.json, figures/drift_report.png) y `test-report/junit.xml`.

### Ciclo 2: `simulate_batches=3`: se mantiene el champion

- Run: https://github.com/Miguel7293/NetGuard-AI/actions/runs/49241893102 (conclusión: **success**)
- Jobs: `Monitor, retrain & evaluate` ✓; `Redeploy promoted model` omitido (no hubo promoción)

```
drift: 0/41 features (0%) dataset_drift=False
champion on new data: pr_auc=0.5502 alert_rate=0.136 (expected 0.081, x1.7) prediction_drift=False
decision: keep champion (no drift)
```

- 3 lotes (45 000 flujos); champion v2 sobre los datos nuevos: ROC-AUC 0.957, PR-AUC 0.550, recall 0.877.
- `/api/health` sigue en `model_version` 2.
- Artefactos: `run_49241893102/retrain-reports-2/`. Su `drift_report.png` es el que se copió a `docs/informe/figuras/drift_report.png` (último ciclo con reporte de drift).

### Ciclo 3: `simulate_batches=0`: sin datos nuevos, no hace nada

- Run: https://github.com/Miguel7293/NetGuard-AI/actions/runs/49242099934 (conclusión: **success**)
- Jobs: `Monitor, retrain & evaluate` ✓; `Redeploy promoted model` omitido

```
no new data - nothing to do
```

- `retrain_report.json`: `{"champion_version": "2", "new_batches": [], "retrained": false, "promoted": false, "decision": "no new data"}`
- Artefactos: `run_49242099934/retrain-reports-3/`.

## 3. Tabla resumen

| Ciclo | Lotes | Drift de datos | Ratio alertas | Decisión | PR-AUC champion | PR-AUC challenger | Resultado |
|---|---|---|---|---|---|---|---|
| 1 | 2 | 4/41 | 4.24× | reentrenar (drift de predicción) | 0.4786 (holdout) | 0.5015 (holdout) | promovido v1 → v2 |
| 2 | 3 | 0/41 | 1.68× | mantener champion (sin drift) | 0.5502 (datos nuevos) | — | se mantiene v2 |
| 3 | 0 | — | — | sin datos nuevos | — | — | sin cambios |

Versión LaTeX: `docs/informe/ciclos.tex`; URLs: `docs/informe/evidencias.tex`.
