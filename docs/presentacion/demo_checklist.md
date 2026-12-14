# NetGuard AI: checklist de la demo en vivo

URL de producción: **https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io**
Repositorio: **https://github.com/Miguel7293/NetGuard-AI**

Todos los comandos se ejecutan en **Git Bash** desde la raíz del repo, salvo que se indique otra cosa.

---

## A. Preparación (el día anterior)

- [ ] `gh auth status`: sesión activa con permiso sobre `Miguel7293/NetGuard-AI`.
- [ ] `az account show`: sesión de Azure activa (suscripción Azure for Students).
- [ ] Hay al menos **un run verde** de cada workflow en GitHub Actions: `CI`, `CD - Deploy to Azure` y `CT - Continuous Training`. Son el plan B si un run en vivo tarda o falla.
- [ ] Descargar el archivo de ejemplo y dejarlo en el escritorio, por si `/api/sample` falla:
      ```bash
      curl -sf -o ~/Desktop/netguard_sample_flows.csv \
        https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io/api/sample
      ```
      (También existe en el repo: `data/sample/demo_traffic.csv`.)
- [ ] Copia local de la base de MLflow de producción (ver sección F) ya descargada y probada.
- [ ] Capturas de pantalla de respaldo en `docs/presentacion/capturas/` (no se versionan): dashboard con un análisis, `/docs`, los tres workflows en verde, el resumen del run de CT, MLflow (experimentos y Models) y Azure Portal (Container App, revisiones, ACR, Storage).
- [ ] Abrir `docs/presentacion/NetGuard_AI.pptx` en el equipo de la exposición y revisar que se vean las figuras.

## B. 10 minutos antes de empezar

1. **Despertar la app** (Container Apps escala a cero; el arranque en frío tarda unos 30 s):
   ```bash
   curl -s https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io/api/health
   # esperado: {"status":"ok","model_version":"<n>","app_version":"..."}
   ```
   Repetirlo **2 minutos antes** de la demo de la app y dejar la pestaña del dashboard abierta.
2. Anotar la `model_version` que devuelve `/api/health`: se menciona en la demo y en CD.
3. Pestañas del navegador, en este orden:
   1. Dashboard: `https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io/`
   2. Swagger: `https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io/docs`
   3. GitHub Actions: `https://github.com/Miguel7293/NetGuard-AI/actions`
   4. MLflow local: `http://127.0.0.1:5000` (después de la sección F)
   5. Azure Portal: grupo de recursos `netguard-rg`
4. Terminal Git Bash con letra grande (Ctrl + rueda), en la raíz del repo.
5. Cerrar notificaciones, correo y chats. Nunca mostrar en pantalla `AZURE_STORAGE_CONNECTION_STRING`, los secretos del repositorio ni las variables de entorno de la Container App.

---

## C. Demo 1: la aplicación (Integrante 3, en inglés)

1. **Dashboard** (pestaña 1). Mostrar el badge con la versión del modelo y el panel de tráfico de demostración que carga por defecto.
2. Descargar el ejemplo: abrir `…/api/sample` en una pestaña nueva; se descarga `netguard_sample_flows.csv`.
3. En el dashboard: **Choose file** → `netguard_sample_flows.csv` → **Analyze**.
4. Recorrer el resultado:
   - Indicadores: flujos, alertas, tasa de alertas, dispositivos, grupos, dispositivos atípicos, bytes, y recall/precision si el archivo trae etiquetas.
   - *Network activity over time*, *Alerts by severity*, *Anomalies by service*.
   - *Device groups (DBSCAN)* y la tabla *Devices*.
   - *Top alerts*: ordenadas por riesgo, con severidad medium / high / critical.
5. **Swagger** (pestaña 2): abrir `/docs`, desplegar `POST /api/predict` → *Try it out* → *Execute* con el ejemplo por defecto.
6. **curl** en la terminal:
   ```bash
   URL=https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io

   # tráfico normal: una consulta DNS
   curl -s -X POST $URL/api/predict -H 'content-type: application/json' \
     -d '[{"protocol":"udp","service":"dns","state":"CON","sbytes":132,"dbytes":164,"spkts":2,"dpkts":2}]'

   # flujo sospechoso: mucho volumen de salida, sin respuesta, estado INT
   curl -s -X POST $URL/api/predict -H 'content-type: application/json' \
     -d '[{"protocol":"tcp","service":"-","state":"INT","dur":0.000003,"sbytes":1000000,"dbytes":0,"spkts":2000,"dpkts":0,"sload":900000000}]'

   curl -s $URL/api/model   | python -m json.tool | head -40   # metadatos y métricas del modelo servido
   curl -s $URL/api/metrics                                     # contadores operativos
   ```
   Respuesta de `/api/predict`: `anomaly_score`, `risk` (1.0 = umbral), `is_anomaly`, `severity` y `model_version`.
   > Probado en local con el modelo v1 (TestClient): DNS → `risk 0.97, is_anomaly false`; flujo sospechoso → `risk 1.48, is_anomaly true, severity medium`.
   > **Ensayarlo antes contra producción:** confirmar que el segundo flujo sale como anómalo con el modelo en producción. Si no, buscar una fila con `attack_label` distinto de `normal` en `data/sample/demo_traffic.csv` y usar sus valores.

## D. Demo 2: CI y CD (Integrante 4)

1. GitHub → **Actions** → workflow **CI** → último run verde: jobs *Lint & tests* y *Docker build & smoke test*; mostrar el paso de pytest (23 passed) y el artefacto `test-report`.
2. Workflow **CD - Deploy to Azure** → último run en `main`: job `ci` reutilizado + *Build, push & deploy*; abrir el paso *Smoke test production* (versión del modelo servida) y el environment `production` con la URL.
3. Opcional, por terminal:
   ```bash
   gh run list --workflow ci.yml -L 3
   gh run list --workflow cd.yml -L 3
   ```

## E. Demo 3: Continuous Training (Integrante 4)

**Lanzarlo al inicio de la exposición** (en el minuto 0–2), porque tarda varios minutos:
```bash
gh workflow run retrain.yml -f simulate_batches=2
gh run list --workflow retrain.yml -L 1            # obtener el ID
gh run watch <ID>                                  # o verlo en la pestaña Actions
```
Cuando llegue su turno, mostrar en el run:
1. *Simulate new traffic*: se publican 2 lotes horarios nuevos en `incoming/`.
2. *Run continuous-training pipeline*: drift de datos (PSI/KS, rasgos con drift), drift de predicción (tasa de alertas frente a la esperada), decisión, métricas champion vs challenger, PROMOTE o REJECT.
3. **Summary** del run: tabla de drift y decisión.
4. Artefacto `retrain-reports-<n>`: `drift_report.json` y `figures/drift_report.png`.
5. Si se promovió: el job **Redeploy promoted model** llama a `cd.yml`. Después, `curl $URL/api/health` debe devolver la nueva `model_version`.

Si el challenger **no** se promueve, también sirve como prueba: el champion se mantiene porque el challenger no lo supera en el mismo hold-out. Para forzar un reentrenamiento:
`gh workflow run retrain.yml -f simulate_batches=1 -f force=true`.

## F. Demo 4: MLflow (Integrante 4)

La base de MLflow de producción vive en Blob Storage: contenedor `netguard-models`, blob `mlflow/mlflow.db`.
```bash
# 1. respaldar la base local (el download la sobrescribe)
cp mlruns/mlflow.db mlruns/mlflow.local.bak.db 2>/dev/null || true

# 2. descargar la base de producción (la connection string se pega en la terminal, fuera de pantalla)
export AZURE_STORAGE_CONNECTION_STRING='<pegar sin mostrar>'
.venv/Scripts/python -c "from pathlib import Path; from netguard.storage import Storage, MODELS_CONTAINER; print(Storage().download(MODELS_CONTAINER, 'mlflow/mlflow.db', Path('mlruns/mlflow.db')))"
#   debe imprimir True
#   alternativa con Azure CLI:
#   az storage blob download --connection-string "$AZURE_STORAGE_CONNECTION_STRING" \
#     -c netguard-models -n mlflow/mlflow.db -f mlruns/mlflow.db

# 3. abrir la UI
.venv/Scripts/mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db
# -> http://127.0.0.1:5000
```
Qué mostrar: experimentos y runs (parámetros de la grilla, PR-AUC/ROC-AUC, tiempo de ajuste), el run de drift (`drift_share`, `n_drifted`, `drift_report.json`) y **Models → netguard-anomaly-detector** con sus versiones y cuál es la de producción.
Al terminar, si hace falta, restaurar la base local: `mv mlruns/mlflow.local.bak.db mlruns/mlflow.db`.

## G. Demo 5: Azure Portal (Integrante 3)

Grupo de recursos **`netguard-rg`** (eastus2):
1. **Container App `netguard-ai`**: Overview (URL, estado) → *Revisions and replicas* (una revisión por despliegue, con el tag `<sha>-m<versión>`) → *Scale* (mín. 0, máx. 2 réplicas) → *Log stream* o *Logs*.
2. **Container Registry `netguardacr…`** → Repositories → `netguard-ai`: lista de tags.
3. **Storage account `netguardst…`** → Containers: `netguard-data` (`incoming/`, `reference/`, `state/manifest.json`) y `netguard-models` (`production/`, `mlflow/`).
4. **Log Analytics `netguard-logs`** (opcional).

No abrir *Access keys*, *Secrets* ni *Environment variables*.

---

## H. Plan B

| Si falla… | Hacer esto |
|---|---|
| La app tarda en responder (arranque en frío ~30 s) | Seguir hablando del dashboard con la captura y reintentar `curl …/api/health`. Por eso se despierta 2 min antes. |
| La app no responde (5xx o timeout) | Levantarla en local: `.venv/Scripts/uvicorn app.main:app --port 8000` y hacer la misma demo en `http://localhost:8000` (mismo código y mismo modelo si `models/production` está al día). Si Docker está disponible: `docker build -t netguard-ai . && docker run -p 8000:8000 netguard-ai`. |
| `/api/sample` no descarga | Usar `~/Desktop/netguard_sample_flows.csv` o `data/sample/demo_traffic.csv`. |
| Sin internet | App en local (fila anterior) + capturas de GitHub Actions y Azure + MLflow local (`mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db`). |
| `gh workflow run` falla (auth o permisos) | Lanzarlo desde la web: Actions → *CT - Continuous Training* → *Run workflow* → `simulate_batches = 2`. Si tampoco se puede, mostrar el último run verde. |
| El run de CT no termina a tiempo | Mostrar los pasos ya completados y el último run verde anterior (Summary + artefacto). |
| CT falla | Abrir el log del paso que falló y explicarlo como lo que es, una prueba del pipeline; mostrar el run verde previo. |
| MLflow no abre (puerto ocupado) | `mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db --port 5001`. |
| No se puede descargar `mlflow.db` | Usar la base local `mlruns/mlflow.db` (entrenamiento local) y aclararlo. |
| Azure Portal pide MFA o va lento | Mostrar lo mismo con Azure CLI: `az containerapp revision list -g netguard-rg -n netguard-ai -o table` y `az acr repository show-tags -n <acr> --repository netguard-ai -o table`, o las capturas. |
| El proyector corta la pantalla | Cambiar a 1920×1080 y zoom 125 % en el navegador. |

## I. Al terminar

- [ ] Detener `mlflow ui` y `uvicorn` locales (Ctrl+C).
- [ ] Restaurar `mlruns/mlflow.db` si se sobrescribió.
- [ ] `unset AZURE_STORAGE_CONNECTION_STRING`.
