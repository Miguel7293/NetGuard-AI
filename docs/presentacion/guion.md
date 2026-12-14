# NetGuard AI: guion de la exposición (≈ 24 min)

**Curso:** Aprendizaje de Máquina · **Docente:** Mayenka Fernández Chambi
**Equipo:** Miguel Ángel Llusca Surco · Cristian Junior Cunurana Calderón · María Vanesa Yucra Mendoza · Cyntia Mariela Huanca Chahuara

- **Diapositivas:** `docs/presentacion/NetGuard_AI_Moderno.pptx` (21 diapositivas sobre la plantilla del equipo; cada una trae sus notas del orador). Se regenera con `.venv/Scripts/python docs/presentacion/build_slides_moderno.py`. Vista previa: `docs/presentacion/vista_previa/s01.png … s21.png`.
- **Demo:** pasos y comandos exactos en `docs/presentacion/demo_checklist.md`.
- **Idioma:** todo en español excepto **la aplicación** (diapositiva 14 y la demo en vivo de la app), que va **en inglés**, como pide la rúbrica.
- **Cifras:**
  - entrenamiento: `reports/training_report.json` (modelo v1, conjunto de prueba);
  - experimento de tamaño de datos: `reports/experiments/data_size.csv`;
  - CT en la nube y modelo v2: `docs/evidencias/README.md`;
  - dataset: el informe (`docs/informe/informe.tex`).
- **Orden pedido:** (a) enfoque → (b) datos y metodología → (c) modelos, entrenamiento y análisis → aplicación → (d) MLOps y DevOps → pruebas → cierre.

| Bloque | Diapositivas | Tiempo | Quién | Rúbrica (exposición, 12 pts) |
|---|---|---|---|---|
| Enfoque, problemas y metodología | 1 – 4 | 0:00 – 3:50 | María Vanesa Yucra Mendoza | contexto (respalda todo) |
| Dataset, preparación, modelos, entrenamiento, resultados y análisis | 5 – 11 | 3:50 – 11:00 | Cristian Junior Cunurana Calderón | **Entrenamiento del modelo (3 pts)** |
| Experimento de tamaño de datos y DBSCAN | 12 – 13 | 11:00 – 12:40 | Miguel Ángel Llusca Surco | Entrenamiento (cierre del análisis) |
| Aplicación + demo en vivo **(English)** | 14 | 12:40 – 17:00 | Miguel Ángel Llusca Surco | **Funcionamiento de la app en inglés (3 pts)** |
| Arquitectura y despliegue en Azure (+ Portal) | 15 | 17:00 – 18:30 | María Vanesa Yucra Mendoza | **Despliegue de la aplicación (2 pts)** |
| DevOps (CI/CD) y MLOps (CT) | 16 – 17 | 18:30 – 20:30 | Cyntia Mariela Huanca Chahuara | **Pipelines de mantenimiento e IC (2 pts)** |
| Pruebas en la nube + demo de GitHub Actions y MLflow | 18 | 20:30 – 23:00 | Cyntia Mariela Huanca Chahuara | **Pruebas de mantenimiento e IC (2 pts)** |
| Conclusiones, cita y cierre; modera las preguntas | 19 – 21 | 23:00 – 24:10 | María Vanesa Yucra Mendoza | — |

### Reparto por integrante (exposición + informe)

Cada integrante domina su parte de la exposición **y** la sección del informe que le corresponde (el informe vale 8 pts; el video se graba aparte y no se reparte aquí), para poder responder preguntas del docente sobre ella. Toda la exposición corre desde la laptop de Miguel (cuentas de Azure, GitHub y MLflow); quien habla pide el cambio de pantalla.

**Miguel Ángel Llusca Surco** · ≈ 6 min · Funcionamiento de la aplicación en inglés (3 pts)
- Explica: el experimento **"¿más datos, mejor modelo?"** (por qué 60 000 filas) y los **grupos de dispositivos con DBSCAN** (enlace natural hacia la app); luego, **todo en inglés**, la aplicación y la **demo en vivo**: dashboard, subir el archivo de ejemplo, KPIs, alertas y severidades, dispositivos atípicos, exportar CSV, cambio ES/EN, Swagger (`/docs`) y los `curl` a la API.
- Informe: sección de **herramientas, plataformas y aplicaciones** (1 pt): Python, scikit-learn, FastAPI, Docker, MLflow, GitHub Actions y los servicios de Azure.
- Debe saber responder (en inglés): qué es el risk score, qué significan las severidades, que es un **detector (IDS) y no bloquea**, qué modelo sirve producción (v2) y cómo se integraría con un SIEM vía API. Apoya en preguntas técnicas de Azure y del repositorio.

**Cristian Junior Cunurana Calderón** · ≈ 7 min · Entrenamiento del modelo (3 pts)
- Explica: dataset **UNSW-NB15** y partición temporal (sin fuga de etiquetas); **preparación y normalización** (validación, ingeniería de características, exclusión de variables con fuga, `log1p`, z-score, one-hot dentro del pipeline); por qué **Isolation Forest, LOF, Autoencoder y DBSCAN**; **grid search** de 14 configuraciones, **hiperparámetros óptimos** (200 / 256 / 0,6), umbral calibrado por F1; **métricas** (ROC-AUC 0,984, PR-AUC 0,360, recall 69,6 %) y el análisis (curvas PR, recall por familia, por qué falla LOF).
- Informe: sección de **organización del código fuente** (1 pt): `src/netguard`, `pipelines/`, `app/`, `tests/`, `params.yaml`.
- Debe saber responder: por qué PR-AUC y no accuracy, por qué se excluyen `sttl`/`dttl`, qué significa risk = 1, por qué no se usan las etiquetas para entrenar.

**María Vanesa Yucra Mendoza** · ≈ 6 min · Despliegue de la aplicación (2 pts)
- Explica: abre la exposición (presenta al equipo, el problema y por qué **no supervisado**, la metodología **CRISP-ML(Q)** y el nivel 2 de madurez MLOps); después de la demo, la **arquitectura en Azure** (Blob Storage, ACR, Container Apps, Log Analytics) y el **despliegue inicial** con `infra/azure_setup.sh`, mostrando el **Azure Portal**; cierra con conclusiones y limitaciones y modera las preguntas.
- Informe: sección de **consideraciones de despliegue inicial** (1 pt), incluidos los problemas reales de despliegue y su solución.
- Debe saber responder: por qué Azure Container Apps, qué hace el Service Principal, dónde están los secretos, por qué hay arranque en frío, cuánto cuesta y cómo se elimina todo.

**Cyntia Mariela Huanca Chahuara** · ≈ 5 min · Pipelines (2 pts) + Pruebas de mantenimiento e IC (2 pts)
- Explica: **CI** (`ci.yml`: ruff, 23 pruebas, compuerta de calidad, smoke test Docker), **CD** (`cd.yml`: imagen con el modelo de producción → ACR → nueva revisión → smoke test en producción), **entrenamiento continuo** (`retrain.yml`: ingesta + ETL, drift de datos PSI/KS y drift de predicción, reentrenamiento con ventana autolimpiada, champion vs challenger, registro en MLflow, redespliegue); y las **pruebas reales en la nube**: ciclo 1 promovió v1 → v2, ciclo 2 mantuvo v2 sin drift, ciclo 3 sin datos; demo en GitHub Actions y MLflow.
- Informe: sección de **flujos de mantenimiento e integración continua** (2 pts) y el capítulo de pruebas/evidencias.
- Debe saber responder: qué pasa si el modelo nuevo es peor (no se promueve; rechazos demostrados en local y en `tests/test_retrain_pipeline.py`), cada cuánto corre el CT, cómo se lanza a mano, qué dispara el reentrenamiento.

> **Antes de empezar (Cyntia):** lanzar el CT para que haya terminado cuando llegue la demo: `gh workflow run retrain.yml -f simulate_batches=2` (quedan 8 lotes en `staging/`).
> **2 minutos antes de la demo de la app (Miguel Ángel):** abrir la URL de producción para evitar el arranque en frío (~30 s).

---

## (a) Enfoque del proyecto · María Vanesa Yucra Mendoza

### 0:00 – 0:40 · Diapositiva 1: portada
> Buenos días, profesora Mayenka Fernández y compañeros. Somos Miguel Ángel Llusca, Cristian Cunurana, María Vanesa Yucra y Cyntia Huanca, y presentamos **NetGuard AI**: un sistema que detecta tráfico de red anómalo **sin necesitar etiquetas** y que se mantiene solo en producción gracias a MLOps en Microsoft Azure.
> Les contaremos cómo enfocamos el proyecto, cómo preparamos los datos, por qué elegimos los modelos y cómo aplicamos MLOps y DevOps. Al final usaremos la aplicación en vivo.

### 0:40 – 1:40 · Diapositiva 2: enfoque del proyecto
**En pantalla:** las tres cajas Problema / Enfoque / Producto.
> - **El problema:** en una red hay millones de flujos y los ataques nuevos no tienen firma ni etiqueta.
> - **Nuestro enfoque:** aprendizaje **no supervisado**. El modelo aprende cómo es el tráfico normal y alerta lo que se desvía, lo que sirve también para ataques nunca vistos.
> - **El producto** no es un notebook: es una aplicación web con API en producción en Azure, que se mantiene sola con CI/CD, detección de drift y reentrenamiento continuo.

### 1:40 – 2:40 · Diapositiva 3: problemas
> Atacamos cuatro problemas:
> 1. **Volumen:** nadie revisa millones de flujos a mano.
> 2. **Sin etiquetas:** los ataques nuevos no las tienen, así que un clasificador supervisado no los conoce.
> 3. **Drift:** el tráfico cambia y un modelo entrenado una sola vez se degrada.
> 4. **Operación:** el modelo debe versionarse, probarse, desplegarse y mantenerse como cualquier software.

### 2:40 – 3:50 · Diapositiva 4: metodología CRISP-ML(Q)
**En pantalla:** tabla fase → qué hicimos → artefacto.
> No improvisamos el proceso: seguimos **CRISP-ML(Q)** (Studer et al., 2021), que extiende CRISP-DM con aseguramiento de calidad en cada fase y añade una fase final de **monitoreo y mantenimiento**.
> La tabla muestra, fase por fase, qué hicimos y en qué archivo del repositorio está:
> - el objetivo y la métrica;
> - el ETL;
> - el modelado con grid search;
> - la evaluación con una compuerta de calidad;
> - el despliegue con Docker en Azure;
> - el monitoreo con drift y `retrain.yml`.
>
> La automatización que construimos, CI/CD más entrenamiento continuo, corresponde al **nivel 2 de madurez MLOps** descrito por Google. Le paso la palabra a Cristian.

---

## (b) Datos: preparación, normalización y metodología · Cristian Junior Cunurana Calderón

### 3:50 – 4:40 · Diapositiva 5: dataset UNSW-NB15
> Usamos **UNSW-NB15**, de UNSW Canberra (2015): **2,06 millones de flujos** reales con 49 atributos extraídos con Argus y Bro/Zeek.
> Solo el **4,8 %** son ataques, de **9 familias**: DoS, exploits, reconocimiento, backdoor y otras. Es un problema muy desbalanceado. El dataset trae etiquetas, pero solo las usamos para evaluar.

### 4:40 – 5:40 · Diapositiva 6: partición temporal
**En pantalla:** las dos filas de bloques.
> La partición es **temporal**:
> - **Día base, 22 de enero de 2015** (1,4 % de ataques): tomamos una muestra de 120 mil flujos, 72 mil para entrenar, 24 mil para validar y 24 mil para la prueba final.
> - **18 de febrero** (8,2 % de ataques): lo dividimos en **13 lotes horarios de 15 mil flujos**, que simulan los logs que llegan a producción y alimentan el reentrenamiento.
>
> Así evaluamos como en la vida real y evitamos la fuga temporal. Y lo repito: **las etiquetas nunca se usan para entrenar**.

### 5:40 – 7:10 · Diapositiva 7: preparación y normalización
**En pantalla:** los 6 pasos y el gráfico de `sbytes`, antes y después.
> La preparación tiene seis pasos:
> 1. **Validación:** revisamos el esquema y quitamos inválidos y duplicados.
> 2. **Ingeniería de características:** razones de bytes y paquetes, bytes por paquete y clase del puerto destino.
> 3. **Exclusión de fuga:** quitamos a propósito `sttl`, `dttl` y `ct_state_ttl`, artefactos del laboratorio que revelan la etiqueta, además de los números de secuencia TCP aleatorios y las IP y puertos crudos.
> 4. **log1p:** bytes, paquetes y cargas tienen colas larguísimas, como se ve en el gráfico de `sbytes` de arriba.
> 5. **z-score:** LOF, DBSCAN y el autoencoder usan distancias, así que necesitan la misma escala.
> 6. **One-hot** con categorías fijas.
>
> ¿En qué metodología se basa? No es una metodología propia: es la **fase de preparación de CRISP-ML(Q)**, con técnicas estándar justificadas por la distribución de los datos.
> Un detalle importante: el `ColumnTransformer` va **dentro del modelo** y se ajusta solo con train. Así no hay fuga ni diferencia entre entrenamiento y servicio (*training-serving skew*). En total usamos **37 variables numéricas y 4 categóricas**.

---

## (c) Modelos: por qué, entrenamiento y análisis · Cristian Junior Cunurana Calderón

### 7:10 – 8:10 · Diapositiva 8: ¿por qué estos modelos?
> Comparamos tres detectores con ideas distintas, más un algoritmo de agrupamiento:
> - **Isolation Forest** (Liu, 2008): aísla puntos con cortes aleatorios, y lo raro se aísla en pocos cortes. Escala de forma lineal y no depende de distancias.
> - **LOF** (Breunig, 2000): compara la densidad local de un flujo con la de sus vecinos.
> - **Autoencoder:** reconstruye el flujo y usa el error como puntaje; capta relaciones no lineales.
> - **DBSCAN** (Ester, 1996), para los dispositivos: agrupa sin fijar el número de grupos y marca como ruido a los dispositivos atípicos.
>
> La última columna muestra el riesgo de cada uno, que comprobamos en los resultados.

### 8:10 – 9:10 · Diapositiva 9: entrenamiento
> - **Grid search** con **14 configuraciones**: 8 de Isolation Forest, 2 de LOF y 4 del autoencoder. Para DBSCAN, eps y min_samples se eligieron por silhouette.
> - **Selección por PR-AUC** en validación, porque con 1,6 % de ataques el ROC-AUC y la exactitud engañan.
> - **Umbral** calibrado maximizando F1 en validación, simulando el feedback del analista. El puntaje se normaliza a un **riesgo** donde 1,0 es el umbral.
>
> Ganó **Isolation Forest con 200 árboles, max_samples 256 y max_features 0,6**.

### 9:10 – 10:10 · Diapositiva 10: resultados en prueba
> En el conjunto de **prueba**, que el modelo nunca vio:
> - ROC-AUC **0,984** y PR-AUC **0,360**, unas **22,6 veces el azar** (el azar es la tasa de ataques).
> - Detectamos el **69,6 %** de los ataques.
> - El **41,9 %** de las alertas son ataques reales.
> - Solo hay **1,6 %** de falsas alarmas sobre tráfico normal.
>
> El autoencoder queda segundo (PR-AUC 0,231) y LOF casi en el azar (0,035). Además, el modelo se entrena en menos de un segundo.

### 10:10 – 11:00 · Diapositiva 11: análisis del modelo
> A la izquierda, las curvas precision-recall: Isolation Forest domina casi todo el rango. A la derecha, el recall por familia: *generic* se detecta al 95 %, y lo más difícil es *backdoor*, al 50 %, porque se parece a tráfico legítimo.
> **¿Por qué falla LOF?** Muchos ataques de UNSW-NB15 son flujos masivos y repetitivos que forman **regiones densas**; para un método basado en densidad local, no son raros.
> El **autoencoder** ordena bien (ROC-AUC 0,930), pero con su umbral detecta menos (recall 22,5 %), porque aprende a reconstruir parte de esos ataques repetitivos. Miguel continúa con el análisis.

### 11:00 – 11:50 · Diapositiva 12: ¿más datos, mejor modelo? · Miguel Ángel Llusca Surco
> Medimos si más datos mejoran el modelo:
> - **Isolation Forest:** pasar de 60 mil a 839 mil flujos deja el PR-AUC casi igual (0,331 frente a 0,344), pero el ajuste es **23,6 veces más lento**.
> - **LOF:** empeora con más datos (0,041 → 0,018).
> - **Autoencoder:** no mejora (entre 0,15 y 0,22).
>
> Por eso limitamos el entrenamiento a **60 000 filas**: la misma calidad y un reentrenamiento barato en GitHub Actions.

### 11:50 – 12:40 · Diapositiva 13: dispositivos con DBSCAN · Miguel Ángel Llusca Surco
> Segundo objetivo: entender los **dispositivos**. Cada IP se resume con un perfil de 19 rasgos.
> DBSCAN encuentra **4 grupos**, con silhouette **0,882** y un ARI de **0,81** frente a los roles reales de subred.
> Lo más interesante: **los 4 hosts atacantes quedan aislados como dispositivos atípicos** sin haber visto ninguna etiqueta. Ahora les muestro la aplicación, en inglés.

---

## Aplicación (EN INGLÉS) · Miguel Ángel Llusca Surco

### 12:40 – 13:20 · Diapositiva 14: the application (**English**)
**En pantalla:** captura del dashboard de producción (modelo v2) y lista de funciones.
> NetGuard AI is a **FastAPI** web service with a SOC-style dashboard, running on Azure Container Apps. A security analyst uploads a flow log, as CSV or Parquet, and gets alerts ranked by a **risk score**. A risk of 1.0 is the decision threshold: *medium* from 1.0, *high* from 1.4 and *critical* from 1.7.
> The dashboard shows the traffic overview, alerts by service, device groups and the model and system status. Everything is also available through a REST API, `/api/predict` and `/api/analyze`, documented at `/docs`. And it is bilingual, English and Spanish.
> This screenshot is production today, serving **model v2**, which our continuous-training pipeline promoted automatically. On the demo traffic it catches **89.9 %** of the labelled attacks (model v1 caught 77.2 %), and **58.9 %** of its alerts are real attacks. Let's see it live.

### 13:20 – 17:00 · Live demo of the application (**English**)
**En pantalla:** navegador → dashboard de producción (checklist, sección C).

1. **Dashboard (≈ 40 s).**
   > This is the production app. The status at the top says the API is online, and I can switch the interface between English and Spanish here. On the right, the *Model & system status* panel shows the model being served, **version 2**, with its test metrics and service counters.
2. **Sample file + Analyze (≈ 1 min 20 s).** Botón *Sample file* (o `/api/sample`), luego *Upload CSV / Parquet* → *Analyze*.
   > The app ships a sample log in the raw UNSW-NB15 format. I'll upload it… We get the summary: flows analyzed, alerts raised, critical alerts, outlier devices and traffic volume. This sample has analyst labels, so the app also reports recall and precision. The model never sees those labels: about 90 % of the attacks are detected, and about 59 % of the alerts are real attacks.
   > Here is the traffic overview, normal versus anomalous flows every five minutes, and the alerts by service. Below, the recent alerts, sorted by risk, with severity, source, destination and service; that's where an analyst starts the investigation. Then come the DBSCAN device groups and the devices table, with outlier devices first. With *Export report*, the analyst can download the analysis.
3. **Swagger (≈ 40 s).** Abrir `/docs` → `POST /api/predict` → *Try it out* → *Execute*.
   > The API is documented automatically with OpenAPI, so any system, for example a SIEM, can integrate with it. Each flow returns an anomaly score, the risk, whether it is an anomaly, the severity and the model version.
4. **curl (≈ 1 min).** Terminal: los `curl` de la sección C del checklist.
   > From the command line: a normal DNS query gets a low risk, so no alert; a flow that sends a megabyte with no response gets a higher risk and is flagged. And `/api/model` shows the metadata of the production model: type, hyper-parameters, threshold and metrics.

> *Plan B:* si la app no responde, usar `http://localhost:8000` (`uvicorn app.main:app`) o las capturas (checklist, sección H).

---

## (d) MLOps y DevOps

### 17:00 – 18:30 · Diapositiva 15: arquitectura y despliegue en Azure · María Vanesa Yucra Mendoza
**En pantalla:** diagrama (≈ 50 s) y después **Azure Portal** (≈ 40 s, checklist sección G).
> *(Miguel: "Now María Vanesa will explain how it is deployed.")* Volvemos al español. El recorrido es este:
> - Los logs del sensor llegan a **Blob Storage**.
> - **GitHub Actions** ejecuta el entrenamiento continuo: ETL, drift y reentrenamiento.
> - **MLflow** registra experimentos y versiones, y el modelo de producción queda en Blob.
> - El pipeline de CI/CD construye una imagen Docker con ese modelo, la sube a **Azure Container Registry** y despliega una nueva revisión en **Azure Container Apps**, que es lo que usan los analistas.
> - Los logs del contenedor van a **Log Analytics**.
>
> *[Portal]* Aquí están el grupo de recursos, la Container App con una revisión por despliegue, el registro con los tags `<sha>-m<versión>` y el storage con los datos entrantes y el modelo. Cyntia explica cómo se automatiza todo.

### 18:30 – 19:30 · Diapositiva 16: DevOps, CI/CD · Cyntia Mariela Huanca Chahuara
> - **Integración continua** (`ci.yml`): en cada cambio corren ruff, **23 pruebas** (ETL, modelos, drift, API y el pipeline de reentrenamiento completo), una **compuerta de calidad** que exige que el modelo supere ampliamente al azar y un smoke test del contenedor Docker real.
> - **Despliegue continuo** (`cd.yml`): cada push a `main` construye la imagen con el modelo de producción, la sube a ACR, crea una revisión nueva y verifica en producción que se sirve la versión esperada.
> - **Infraestructura como código:** `infra/azure_setup.sh` la crea de forma reproducible.
> - **Secretos:** viven en GitHub Secrets, nunca en el repositorio.

### 19:30 – 20:30 · Diapositiva 17: MLOps, entrenamiento continuo · Cyntia Mariela Huanca Chahuara
> El corazón del mantenimiento es `retrain.yml`, que corre cada lunes o a demanda:
> 1. Toma los lotes nuevos y los pasa por el **mismo ETL**.
> 2. Mide **drift de datos** con PSI y Kolmogorov-Smirnov.
> 3. Mide **drift de predicción**: si la tasa de alertas supera el doble de la esperada.
> 4. Si hay drift, **reentrena con una ventana autolimpiada**, que excluye los flujos que el campeón ya marcó como alerta para no aprender ataques como normales.
> 5. Compara **champion y challenger** en el mismo hold-out. El challenger solo se promueve si iguala o supera el PR-AUC y pasa un mínimo de 0,30.
> 6. Si gana, recibe el alias `champion` en el registro de MLflow y se **redespliega automáticamente**.

### 20:30 – 23:00 · Diapositiva 18: pruebas del CT en la nube + demo · Cyntia Mariela Huanca Chahuara
**En pantalla:** tabla de los 3 ciclos (≈ 1 min) y después GitHub Actions y MLflow (≈ 1 min 30 s, checklist secciones D, E y F).
> Así probamos el mantenimiento: con **tres ciclos reales** de GitHub Actions contra Azure.
> - **Ciclo 1**, con 2 lotes: solo 4 de 41 variables derivaron, pero la tasa de alertas fue **4,24 veces** la esperada. El pipeline reentrenó y el challenger ganó en el mismo hold-out, **0,5015 frente a 0,4786**. Se **promovió la versión 2** y se redesplegó sola.
> - **Ciclo 2**, con 3 lotes: sin drift y con un ratio de 1,68, así que se mantuvo la versión 2.
> - **Ciclo 3**, sin datos nuevos: no hizo nada.
>
> El efecto se ve en la aplicación: el recall en el tráfico demo pasó de **77,2 % a 89,9 %**. Cada redespliegue pasó las 23 pruebas, y resolvimos 3 incidencias de despliegue: el sufijo de revisión y el entorno *express*, que no podía descargar del ACR privado.

Demo en vivo:
1. **CI/CD (≈ 30 s):** último run verde de *CD - Deploy to Azure*, con los jobs de CI y el paso *Smoke test production*.
2. **CT (≈ 40 s):** el run lanzado al inicio.
   > Al comenzar la exposición lanzamos este run, el cuarto ciclo, con dos lotes nuevos. Aquí se publicaron los lotes; aquí están el reporte de drift y la decisión.
   > [Si se promovió:] Se disparó el redespliegue, y `/api/health` ya responde la versión nueva.
   > [Si no:] Producción no cambió, que es justo lo que queremos cuando el challenger no es mejor.

   *Si no se lanzó, mostrar el ciclo 1: https://github.com/Miguel7293/NetGuard-AI/actions/runs/49240685981*
3. **MLflow (≈ 20 s):** `mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db` → *Models → netguard-anomaly-detector*, con el alias `champion` en la versión 2.

---

## Cierre · María Vanesa Yucra Mendoza

### 23:00 – 23:45 · Diapositiva 19: conclusiones
> En resumen, construimos un **sistema de detección de intrusiones no supervisado** que está en producción y se mantiene solo: Isolation Forest con ROC-AUC 0,984 y PR-AUC 0,360, y un entrenamiento continuo que ya promovió y desplegó la versión 2 sin intervención.
> **Limitaciones:**
> - Es un IDS, no un IPS: alerta, pero no bloquea.
> - No identifica el tipo de ataque.
> - La ingesta es simulada con lotes del dataset.
>
> **Trabajo futuro:** feedback del analista en el dashboard, un clasificador de familias de ataque e ingesta en *streaming*.

### 23:45 – 24:00 · Diapositiva 20: cita
> Nos quedamos con un hallazgo: **más datos no siempre significan un mejor modelo**. Medimos antes de escalar, y eso nos dio un reentrenamiento rápido y barato.

### 24:00 – 24:10 · Diapositiva 21: gracias · todo el equipo
> Muchas gracias. La aplicación está en la URL de la diapositiva y el código en GitHub. ¿Preguntas?

---

## Preguntas probables (respuestas cortas)

- **¿Por qué no supervisado si el dataset tiene etiquetas?** En una red real no hay etiquetas y los ataques nuevos no se parecen a los conocidos. Usamos las etiquetas solo para medir y calibrar el umbral.
- **¿Por qué PR-AUC y no accuracy?** Con ~1,6 % de ataques, un modelo que dice "todo normal" tiene ~98 % de accuracy. PR-AUC mide la calidad de las alertas.
- **¿Qué metodología siguieron?** CRISP-ML(Q) (Studer et al., 2021). La preparación de datos es su fase 2, con técnicas estándar (log1p, z-score, one-hot) justificadas por la distribución.
- **¿Por qué rinde tan poco LOF?** Los ataques masivos y repetitivos forman regiones densas, así que no son "raros locales". Además, en modo novelty guarda en memoria hasta 15 000 filas.
- **¿Qué pasa si el reentrenamiento produce un modelo peor?** No se promueve: champion y challenger se comparan en el mismo hold-out y hay un PR-AUC mínimo de 0,30. En pruebas locales hubo dos rechazos (0,4206 frente a 0,4786 y 0,3849 frente a 0,5112).
- **¿Qué es la ventana autolimpiada?** Al reentrenar se excluyen los flujos que el campeón ya marcó como alerta (2 054 de 18 000 en el ciclo 1), para no enseñarle ataques como "normales".
- **¿Cuánto cuesta?** Container Apps escala a cero, y el entrenamiento tarda segundos en los runners gratuitos de GitHub.
- **¿Cómo se versiona todo?** El tag de la imagen une el commit con la versión del modelo; MLflow guarda parámetros, métricas y versiones (alias `champion`); `/api/health` expone la versión servida.
