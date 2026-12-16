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
- [ ] Abrir `docs/presentacion/NetGuard_AI_Moderno.pptx` en el equipo de la exposición y revisar que se vean las figuras.

## B. 10 minutos antes de empezar

1. **Despertar la app** (Container Apps escala a cero; el arranque en frío tarda unos 30 s):
   ```bash
   curl -s https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io/api/health
   # esperado hoy: {"status":"ok","model_version":"2","app_version":"1.0.0"}   (v2, promovido por el CT ciclo 1)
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

## C. Demo 1: la aplicación (Miguel Ángel, en inglés)

1. **Dashboard** (pestaña 1, tema oscuro). Poner el selector de idioma arriba a la derecha en **EN**. Mostrar el indicador *Online*, el tráfico demo que carga por defecto y el panel *Model & system status*, que debe decir **Model version v2**.
   Referencias visuales: `docs/informe/figuras/dashboard.png` (producción, v2) y `docs/capturas/dashboard_en.png` (inglés, v1).
2. Descargar el ejemplo con el botón **Sample file** (o abrir `…/api/sample`); se descarga `netguard_sample_flows.csv`.
3. En el dashboard: **Upload CSV / Parquet** → `netguard_sample_flows.csv` → **Analyze**.
4. Recorrer el resultado:
   - Tarjetas: *Flows analyzed*, *Alerts raised*, *Critical alerts* (medium/high/critical), *Outlier devices*, *Traffic volume*.
   - *Labels found in this file*: recall y precisión. Con v2 sobre el tráfico demo: **recall 89,9 %, precisión 58,9 %** (v1 tenía 77,2 %).
   - *Traffic overview* (normal vs. anómalo cada 5 min) y *Alerts by service* / *Protocol*.
   - *Recent alerts* (ordenadas por riesgo) y *Model & system status*.
   - *Traffic breakdown*, *Device groups (DBSCAN)* y *Devices*.
   - Opcional: **Export report** y cambiar a **ES** para mostrar que es bilingüe.
   - Severidades: medium ≥ 1.0 · high ≥ 1.4 · critical ≥ 1.7 (risk 1.0 = umbral).
5. **Swagger** (pestaña 2): abrir `/docs`, desplegar `POST /api/predict` → *Try it out* → *Execute* con el ejemplo por defecto.
6. **curl** en la terminal:
   ```bash
   URL=https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io

   # tráfico normal: una consulta DNS
   curl -s -X POST $URL/api/predict -H 'content-type: application/json' \
     -d '[{"protocol":"udp","service":"dns","state":"CON","dur":0.001131,"sbytes":146,"dbytes":178,"spkts":2,"dpkts":2,"sload":516357,"dload":629531,"smeansz":73,"dmeansz":89,"ct_srv_src":5,"ct_srv_dst":5,"ct_dst_ltm":4,"ct_src_ltm":4,"ct_dst_src_ltm":3}]'

   # flujo sospechoso: mucho volumen de salida, sin respuesta, estado INT
   curl -s -X POST $URL/api/predict -H 'content-type: application/json' \
     -d '[{"protocol":"tcp","service":"-","state":"INT","dur":0.000003,"sbytes":1000000,"dbytes":0,"spkts":2000,"dpkts":0,"sload":900000000}]'

   curl -s $URL/api/model   | python -m json.tool | head -40   # metadatos y métricas del modelo servido
   curl -s $URL/api/metrics                                     # contadores operativos
   ```
   Respuesta de `/api/predict`: `anomaly_score`, `risk` (1.0 = umbral), `is_anomaly`, `severity` y `model_version`.
   > Verificado contra producción (modelo v2) el 16-12-2026: consulta DNS real del tráfico demo → `risk 0.19, is_anomaly false, severity normal`; flujo sospechoso → `risk 1.77, is_anomaly true, severity critical`. Ojo: un flujo DNS con pocos campos (sin `dur`, `sload`, contadores `ct_*`) sale como anómalo, porque los campos faltantes se rellenan con 0 y eso no es tráfico típico; usa el ejemplo completo de arriba.
   > **Ensayarlo antes contra producción:** confirmar que el segundo flujo sale como anómalo con el modelo en producción. Si no, buscar una fila con `attack_label` distinto de `normal` en `data/sample/demo_traffic.csv` y usar sus valores.

## D. Demo 2: CI y CD (Cyntia)

1. GitHub → **Actions** → workflow **CI** → último run verde: jobs *Lint & tests* y *Docker build & smoke test*; mostrar el paso de pytest (23 passed) y el artefacto `test-report`.
2. Workflow **CD - Deploy to Azure** → último run en `main`: job `ci` reutilizado + *Build, push & deploy*; abrir el paso *Smoke test production* (versión del modelo servida) y el environment `production` con la URL.
3. Opcional, por terminal:
   ```bash
   gh run list --workflow ci.yml -L 3
   gh run list --workflow cd.yml -L 3
   ```

## E. Demo 3: Continuous Training (Cyntia)

Estado de partida: ya hubo 3 ciclos en la nube (ver `docs/evidencias/README.md`): v1 → v2 promovido, v2 mantenido, sin datos. **Quedan 8 lotes en `staging/`**, así que `simulate_batches=2` se puede lanzar hasta 4 veces.

**Lanzarlo al inicio de la exposición** (en el minuto 0–2), porque tarda varios minutos:
```bash
set -a; source .env; set +a                       # carga la cadena de conexión (fuera de pantalla)
.venv/Scripts/python scripts/simulate_traffic.py --status   # opcional: ver lotes liberados/pendientes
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

Si no da tiempo, mostrar los runs ya hechos: ciclo 1 (promoción) https://github.com/Miguel7293/NetGuard-AI/actions/runs/49240685981 y ciclo 2 (sin drift) https://github.com/Miguel7293/NetGuard-AI/actions/runs/49241893102.

**Reiniciar la demo de CT** (vacía `incoming/` y el manifiesto en Blob, para volver a liberar los lotes desde el principio):
```bash
set -a; source .env; set +a                       # AZURE_STORAGE_CONNECTION_STRING del .env (no mostrar)
.venv/Scripts/python scripts/simulate_traffic.py --reset
```
> ⚠️ `--reset` **no revierte el modelo**: producción sigue sirviendo la última versión promovida (hoy v2), y el registro de MLflow conserva todas las versiones. Tras un reset, el siguiente ciclo compara contra ese champion. Sin la cadena de conexión cargada, el script actúa sobre `storage_local/` y no sobre Azure.

Si el challenger **no** se promueve, también sirve como prueba: el champion se mantiene porque el challenger no lo supera en el mismo hold-out. Para forzar un reentrenamiento:
`gh workflow run retrain.yml -f simulate_batches=1 -f force=true`.

## F. Demo 4: MLflow (Cyntia)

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

## G. Demo 5: Azure Portal (Miguel Ángel)

Recorrido en el **mismo orden que el diagrama de la diapositiva 15** (los nombres del menú son los del Portal en español). Entrar por *Inicio → Grupos de recursos → `netguard-rg`*.

0. **`netguard-rg` → Información general:** los 5 recursos creados por `infra/azure_setup.sh`. Opcional: menú izquierdo **Visualizador de recursos** (grafo de cómo se relacionan).
1. **Blob Storage · `netguardst6080fb`** → menú izquierdo **Almacenamiento de datos → Contenedores**.
   - `netguard-data` → carpetas `incoming/` (lotes que ya "llegaron"), `staging/` (lotes que aún no llegan; la simulación los mueve a `incoming/`), `reference/` (particiones de entrenamiento).
   - `netguard-models` → `production/` (`detector.joblib` = modelo servido, `metadata.json`), `versions/v2/`, `mlflow/mlflow.db` + `mlflow-artifacts/` (MLflow), `reports/` (un informe por ciclo de CT).
   - Si al abrir un contenedor sale *"no tiene permisos para enumerar los datos"*, pulsar **Cambiar a clave de acceso** (método de autenticación) arriba de la lista.
2. **(GitHub Actions y MLflow los muestra Cyntia después.)**
3. **Container Registry · `netguardacr6080fb`** → menú izquierdo **Servicios → Repositorios** → `netguard-ai`: tags `<commit>-m<versión del modelo>` (`acabf71-m1` … `b739cde-m2`, `c3aae51-m2`, `6f26e74-m2`) y `latest`.
4. **Container App · `netguard-ai`** →
   - **Información general:** *URL de la aplicación*, estado *En ejecución*, entorno `netguard-env-std`, imagen actual.
   - **Aplicación → Revisiones y réplicas:** revisión activa (`netguard-ai--0000004`, 100 % del tráfico, imagen `6f26e74-m2`); pestaña **Revisiones inactivas**: las anteriores, a las que se puede volver (rollback).
   - **Aplicación → Escala:** mín. 0, máx. 2 réplicas (escala a cero).
5. **Log Analytics** → dentro de `netguard-ai`: **Supervisión → Flujo de registro** (logs en vivo del contenedor; recargar la app para ver las peticiones).

No abrir *Claves de acceso*, *Secretos* ni *Variables de entorno* (se proyectarían contraseñas).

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
