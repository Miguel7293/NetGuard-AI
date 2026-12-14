# NetGuard AI: guion de la exposición (≈ 24 min)

- **Diapositivas:** `docs/presentacion/NetGuard_AI.pptx` (18 diapositivas; las notas del orador también traen este resumen).
- **Demo:** pasos y comandos exactos en `docs/presentacion/demo_checklist.md`.
- **Idioma:** todo en español excepto **la aplicación** (diapositiva 10 y la demo en vivo de la app), que va **en inglés**, como pide la rúbrica.
- **Cifras:** las de entrenamiento salen de `reports/training_report.json` (modelo v1, Isolation Forest, conjunto de prueba); las del CT en la nube y del modelo v2 que hoy está en producción, de `docs/evidencias/README.md`. Si se reentrena antes de exponer, regenerar las diapositivas (`.venv/Scripts/python docs/presentacion/build_slides.py`) y revisar los números citados aquí.

| Bloque | Tiempo | Quién | Rúbrica |
|---|---|---|---|
| Introducción, problema y arquitectura | 0:00 – 3:30 | Integrante 1 | — |
| Datos, modelos, hiperparámetros, resultados y DBSCAN | 3:30 – 10:30 | Integrante 2 | Entrenamiento del modelo (3 pts) |
| Aplicación + demo en vivo **(English)** | 10:30 – 15:30 | Integrante 3 | Funcionamiento de la app (3 pts) |
| Despliegue en Azure | 15:30 – 17:30 | Integrante 3 | Despliegue (2 pts) |
| CI, CD y CT | 17:30 – 20:30 | Integrante 4 | Pipelines de mantenimiento e IC (2 pts) |
| Pruebas + demo de pipelines y MLflow | 20:30 – 23:00 | Integrante 4 | Pruebas de mantenimiento e IC (2 pts) |
| Conclusiones y preguntas | 23:00 – 24:00 (+ preguntas) | Integrante 1 | — |

> **Antes de empezar (Integrante 4):** lanzar el Continuous Training para que haya terminado cuando llegue la demo:
> `gh workflow run retrain.yml -f simulate_batches=2`. **2 minutos antes** de la demo de la app (Integrante 3): abrir la URL de producción para evitar el arranque en frío (~30 s).

---

## 0:00 – 0:45 · Diapositiva 1: portada · Integrante 1
**En pantalla:** portada.

> Buenos días. Somos [nombres] y les presentamos **NetGuard AI**, un sistema que detecta tráfico de red anómalo **sin necesitar etiquetas** y que se mantiene solo en producción gracias a un flujo MLOps en Microsoft Azure. La aplicación está desplegada y la vamos a usar en vivo.

## 0:45 – 2:00 · Diapositiva 2: el problema · Integrante 1
**En pantalla:** las tres tarjetas y "Nuestra solución".

> Una red mediana genera millones de registros de flujo al día; nadie puede revisarlos a mano. El enfoque supervisado clásico necesita etiquetas, que son caras, y los ataques nuevos nunca las tienen. Además, el tráfico normal cambia con el tiempo, así que un modelo entrenado una sola vez se degrada.
> Por eso aprendemos cómo es el tráfico **normal** y alertamos lo que se desvía, con tres familias de detectores no supervisados; agrupamos los dispositivos por su patrón de comunicación con DBSCAN, y automatizamos integración, despliegue y reentrenamiento.

## 2:00 – 3:30 · Diapositiva 3: arquitectura · Integrante 1
**En pantalla:** diagrama; señalar cada caja al nombrarla.

> El flujo va así. Arriba, los sensores dejan lotes horarios de flujos en **Azure Blob Storage**. Un workflow de **GitHub Actions** de entrenamiento continuo hace el ETL, mide el drift, reentrena y enfrenta el modelo actual, el *champion*, contra el nuevo, el *challenger*. Todo queda registrado en **MLflow**.
> Si el challenger gana, se dispara el workflow de despliegue: construye una imagen Docker, la sube a **Azure Container Registry** y crea una nueva revisión en **Azure Container Apps**, donde los analistas usan el dashboard y la API.
> Un detalle de diseño: toda la configuración vive en `params.yaml`; cambiar un umbral ahí cambia el comportamiento de los tres pipelines.
> Le paso la palabra a [Integrante 2] para el modelo.

---

## 3:30 – 4:45 · Diapositiva 4: dataset y ETL · Integrante 2
**En pantalla:** cifras a la izquierda, pasos del ETL al centro, tabla de particiones a la derecha.

> Usamos **UNSW-NB15**: 2,06 millones de flujos reales con nueve familias de ataque. Tomamos un día de referencia, el 22 de enero de 2015, con 120 mil flujos para entrenar, validar y probar (72 mil, 24 mil y 24 mil), y otro día posterior partido en **13 lotes horarios de 15 mil flujos** que simulan los logs que llegan a producción.
> El ETL valida el esquema, limpia tipos, duplicados y faltantes, normaliza categorías y crea rasgos como el ratio de bytes, bytes por paquete o la clase del puerto destino. Usamos **41 características**: 37 numéricas y 4 categóricas.
> Excluimos a propósito `sttl`, `dttl` y `ct_state_ttl`, que en este dataset delatan la etiqueta. Y las etiquetas **nunca** se usan para entrenar, solo para evaluar.
> Fíjense en la tabla: la referencia tiene ~1,5 % de anomalías y los lotes nuevos entre 6 y 9 %. Es un cambio de distribución real que el pipeline de reentrenamiento tiene que detectar.

## 4:45 – 6:00 · Diapositiva 5: modelos e hiperparámetros · Integrante 2
**En pantalla:** las tres tarjetas; la de Isolation Forest resaltada.

> Comparamos tres familias. **Isolation Forest** aísla puntos con particiones aleatorias: las anomalías se aíslan en pocos cortes. **LOF** compara la densidad local de un flujo con la de sus vecinos. El **autoencoder** reconstruye el flujo y usa el error de reconstrucción como score.
> Hicimos búsqueda en grilla con **14 configuraciones**: número de árboles, `max_samples` y `max_features` para Isolation Forest; vecinos para LOF; arquitectura y regularización para el autoencoder. Elegimos con **PR-AUC** en validación, porque con ~1,5 % de anomalías la exactitud o incluso el ROC-AUC engañan.
> El umbral de alerta se calibra maximizando F1 sobre validación, como si fuera el feedback de un analista. Ganó **Isolation Forest con 200 árboles, max_samples 256 y max_features 0,6**.

## 6:00 – 7:30 · Diapositiva 6: resultados · Integrante 2
**En pantalla:** las cuatro cifras grandes, la tabla y el gráfico de comparación.

> En el conjunto de **prueba**, que el modelo nunca vio: ROC-AUC **0,984**, PR-AUC **0,360**. Ojo, el azar en PR-AUC es la tasa de anomalías, 0,016; estamos unas 23 veces por encima. Detectamos el **69,6 %** de los ataques, y el **41,9 %** de las alertas son ataques reales.
> El autoencoder queda segundo (PR-AUC 0,231) y LOF no funciona bien en este espacio de alta dimensión (0,035). En validación el PR-AUC fue 0,354 y en prueba 0,360: no hay sobreajuste. El entrenamiento tarda menos de un segundo, lo que permite reentrenar en GitHub Actions.

## 7:30 – 8:30 · Diapositiva 7: resultados por ataque · Integrante 2
**En pantalla:** recall por categoría (izquierda) y curvas precision-recall (derecha).

> Por familia: *generic* se detecta al 95 %, *shellcode* al 83 %; lo más difícil es *backdoor* (50 %) y *exploits* (55 %), porque se parecen a tráfico legítimo. Sobre tráfico normal solo alertamos el 1,6 %: es la tasa de falsos positivos. A la derecha, las curvas precision-recall confirman que Isolation Forest domina en casi todo el rango.

## 8:30 – 9:30 · Diapositiva 8: tamaño de entrenamiento · Integrante 2
**En pantalla:** barras de PR-AUC y línea de tiempo de ajuste.

> También medimos cuántos datos hacen falta (`reports/experiments/data_size.csv`). Con Isolation Forest, pasar de 10 mil a 839 mil flujos no mejora el PR-AUC, que se mantiene entre 0,28 y 0,34 (0,331 con 60 mil), pero el tiempo de ajuste sube de 0,54 s a 67,5 s. El autoencoder queda entre 0,15 y 0,22 y tarda hasta 78 s; LOF, que guarda todo el entrenamiento en memoria, solo se midió hasta 60 mil filas y empeora con más datos (de 0,041 a 0,018). Por eso limitamos el entrenamiento a 60 mil filas: igual calidad y reentrenamiento barato.

## 9:30 – 10:30 · Diapositiva 9: DBSCAN · Integrante 2
**En pantalla:** proyección PCA de los dispositivos y las cifras.

> El segundo objetivo es entender los **dispositivos**. Resumimos cada IP con un perfil de 19 rasgos: volumen, protocolos, servicios, puertos y estados de conexión. DBSCAN no necesita fijar el número de grupos y marca como **ruido** a los dispositivos que no se parecen a ninguno.
> Con eps 1,2 y min_samples 2, elegidos por silhouette, salen **4 grupos sobre 31 hosts**, silhouette 0,88, y un ARI de 0,81 contra los roles reales de subred: los grupos tienen sentido (servidores, clientes, infraestructura) y los atípicos incluyen los hosts atacantes.
> Ahora [Integrante 3] les muestra la aplicación, en inglés.

---

## 10:30 – 11:15 · Diapositiva 10: the application · Integrante 3 (**English**)
**En pantalla:** captura del dashboard de producción (modelo v2), tabla de endpoints y severidades.

> NetGuard AI is a **FastAPI** web service with a SOC-style dashboard, in English and Spanish. A security analyst uploads a flow log, as CSV or Parquet, and gets alerts ranked by risk, traffic statistics and device groups. Everything in the dashboard is also available through a REST API: `/api/analyze` for files, `/api/predict` for real-time scoring, and `/api/model`, `/api/health` and `/api/metrics` for operations.
> Each flow gets a **risk score** where 1.0 is the decision threshold. Above it, the flow is an alert: *medium* from 1.0, *high* from 1.4 and *critical* from 1.7.
> This screenshot is production today, serving **model v2**, which was promoted automatically by our continuous-training pipeline. On the demo traffic it catches **89.9 %** of the labelled attacks (model v1 caught 77.2 %), and **58.9 %** of its alerts are real attacks. Let's see it live.

## 11:15 – 15:30 · Live demo of the application · Integrante 3 (**English**)
**En pantalla:** navegador → dashboard de producción (checklist, sección C).

1. **Dashboard (≈ 45 s).**
   > This is the production app running on Azure Container Apps. The status at the top says the API is online, and I can switch the interface between English and Spanish here. When it starts, the dashboard shows demo traffic. On the right, the *Model & system status* panel shows the model being served, **version 2**, with its test metrics and service counters.
2. **Download the sample and analyze it (≈ 1 min 30 s).** Botón *Sample file* (o `/api/sample`), luego *Upload CSV / Parquet* → *Analyze*.
   > The app ships a sample log in the raw UNSW-NB15 format. I'll upload it… In about a second we get the summary: number of flows, alerts and alert rate, how many devices and groups were found, and how many outlier devices. This sample has analyst labels, so the app also reports recall and precision on this file. The model never sees those labels; they are only used to evaluate it. Here: about 90 % of the attacks detected, and about 59 % of the alerts are real attacks.
   > Here is the traffic overview, normal versus anomalous flows every five minutes, and the alerts by service or protocol. Below, the recent alerts, sorted by risk, with severity, source, destination and service; that's where an analyst starts the investigation. Then the traffic breakdown, the DBSCAN device groups and the devices table, with outlier devices first. With *Export report* the analyst can download the analysis.
3. **Swagger (≈ 45 s).** Abrir `/docs` → `POST /api/predict` → *Try it out* → *Execute*.
   > The API is documented automatically with OpenAPI. Any system, for example a SIEM, can integrate with it. Each flow returns an anomaly score, the risk, whether it is an anomaly, the severity and the model version.
4. **curl (≈ 1 min).** Terminal: los dos `curl` de la sección C del checklist.
   > From the command line: a normal DNS query gets a risk below 1, so no alert. A flow that sends a megabyte with no response and an unfinished TCP state gets a risk above 1 and is flagged as an anomaly. And `/api/model` shows the metadata of the model in production: its type, hyper-parameters, threshold and test metrics, the same ones we presented.

> *Plan B:* si la app no responde, seguir con `http://localhost:8000` (`uvicorn app.main:app`) o con las capturas (checklist, sección H).

## 15:30 – 17:30 · Diapositiva 11: despliegue en Azure · Integrante 3
**En pantalla:** diapositiva 11 (≈ 1 min) y después **Azure Portal** (≈ 1 min, checklist sección G).

> Volvemos al español. La aplicación corre en **Azure Container Apps**: un contenedor Docker con HTTPS público, revisiones versionadas y escalado a cero para no gastar crédito cuando no se usa. Por eso la primera petición puede tardar unos segundos.
> La imagen se guarda en **Azure Container Registry** con un tag que une el commit y la versión del modelo. Los datos y el modelo de producción viven en **Blob Storage**, y los logs en **Log Analytics**. La imagen se construye sobre `python:3.11-slim`, con usuario no root y healthcheck, y el endpoint `/api/health` dice qué versión del modelo se está sirviendo.
> *[Portal]* Aquí está el grupo de recursos: la Container App con sus revisiones, una por despliegue; el registro con los tags; y el storage con los datos entrantes y el modelo en producción. Nada de esto se configuró a mano después del aprovisionamiento inicial: todo lo despliega GitHub Actions. [Integrante 4] les cuenta cómo.

---

## 17:30 – 18:30 · Diapositiva 12: CI · Integrante 4
**En pantalla:** diapositiva 12.

> **Integración continua** corre en cada pull request y en cada push a ramas de trabajo. Primero `ruff` para el estilo; luego **23 pruebas** con pytest: ETL, modelos, drift, DBSCAN, almacenamiento, la API y el pipeline de reentrenamiento completo. Una de ellas es un **quality gate**: si el modelo no supera tres veces el PR-AUC del azar, el build falla.
> Después se construye la imagen Docker y se prueba **el contenedor real** con curl: health, predict, analyze y el dashboard. Un cambio que rompe la aplicación nunca llega a `main`.

## 18:30 – 19:15 · Diapositiva 13: CD · Integrante 4
**En pantalla:** diapositiva 13.

> **Despliegue continuo**: cada push a `main` vuelve a pasar CI, descarga el modelo de producción desde Blob, construye y sube la imagen a ACR y crea una revisión nueva en Container Apps. Al final hace un smoke test **contra producción**: espera a que `/api/health` sirva exactamente la versión del modelo publicada; si no, el despliegue falla. Nunca corren dos despliegues a la vez.

## 19:15 – 20:30 · Diapositiva 14: CT · Integrante 4
**En pantalla:** diapositiva 14.

> El corazón del mantenimiento es el **entrenamiento continuo**. Corre cada lunes o a demanda. Toma los lotes nuevos, los pasa por el mismo ETL y mide dos tipos de drift. **Drift de datos**: PSI y Kolmogorov-Smirnov por característica; si más del 30 % deriva, hay drift. **Drift de predicción**: si la tasa de alertas supera el doble de la esperada.
> Si hay drift, reentrena con una ventana de los 3 lotes más recientes y enfrenta **champion contra challenger sobre el mismo hold-out**. El challenger solo se promueve si iguala o supera el PR-AUC del champion y pasa un mínimo de 0,3. Si gana, se registra en MLflow, se sube a producción y el workflow llama a CD: el modelo nuevo queda desplegado sin intervención humana.

## 20:30 – 21:15 · Diapositiva 15: pruebas · Integrante 4
**En pantalla:** tabla de los 3 ciclos de CT en la nube, tabla de pruebas y cifras.

> Así probamos que esto funciona. Las 23 pruebas automáticas cubren cada pieza, incluida una prueba de integración que ejecuta el pipeline de reentrenamiento de punta a punta. Y lo probamos **en la nube**, con tres ciclos reales de GitHub Actions contra Azure:
> - **Ciclo 1**, con 2 lotes nuevos: solo 4 de 41 características derivaron, pero la tasa de alertas fue **4,24 veces** la esperada, o sea, drift de predicción. El pipeline reentrenó y, en el mismo hold-out, el challenger sacó PR-AUC **0,5015** frente a **0,4786** del champion. Se **promovió la versión 2**, se redesplegó sola y `/api/health` confirmó la versión 2.
> - **Ciclo 2**, con 3 lotes: sin drift de datos y un ratio de alertas de 1,68, por debajo del límite de 2. Se mantuvo la versión 2, sin reentrenar.
> - **Ciclo 3**, sin lotes nuevos: no hizo nada.
> El efecto se ve en la aplicación: sobre el tráfico demo, la versión 1 detectaba el 77,2 % de los ataques y la versión 2 el **89,9 %**, con 58,9 % de precisión. Todo está documentado en `docs/evidencias/README.md`.

## 21:15 – 23:00 · Diapositiva 16 → demo de pipelines y MLflow · Integrante 4
**En pantalla:** diapositiva 16 unos segundos; luego GitHub Actions y MLflow (checklist, secciones D, E y F).

1. **CI (≈ 20 s):** último run verde, los dos jobs, "23 passed".
2. **CD (≈ 20 s):** último run en `main`, paso *Smoke test production* y el environment `production`.
3. **CT (≈ 45 s):** el run lanzado al inicio (`gh workflow run retrain.yml -f simulate_batches=2`; quedan 8 lotes en `staging/`). Si no se lanzó, mostrar el run del ciclo 1 (49240685981).
   > Al comenzar la exposición lanzamos este run, el cuarto ciclo, con dos lotes nuevos simulados. Aquí se publicaron los lotes; aquí está el reporte de drift: cuántas características derivaron y la tasa de alertas frente a la esperada; aquí la decisión y la comparación champion contra challenger. [Si se promovió:] Como el challenger ganó, se disparó el redespliegue: este job es el workflow de CD, y si consultamos `/api/health` ya responde la versión nueva. [Si no:] El challenger no superó al champion, así que producción no cambió, que es justo lo que queremos.
4. **MLflow (≈ 20 s):** `mlflow ui --backend-store-uri sqlite:///mlruns/mlflow.db`.
   > En MLflow queda cada experimento con sus parámetros y métricas, y en el registro de modelos cada versión de `netguard-anomaly-detector`, con la que está en producción marcada.

> *Plan B:* si el run de CT sigue corriendo, mostrar los pasos ya terminados y el último run verde anterior.

---

## 23:00 – 24:00 · Diapositivas 17 y 18: conclusiones y cierre · Integrante 1
**En pantalla:** diapositiva 17 y después la 18.

> En resumen: elegimos un detector no supervisado entre tres familias y 14 configuraciones, con ROC-AUC de 0,984 y casi el 70 % de los ataques detectados en prueba; lo servimos en una aplicación web y una API en Azure, y lo mantenemos con CI, CD y entrenamiento continuo que detecta drift y solo promueve un modelo cuando es mejor. Eso ya pasó en la nube: el pipeline promovió y desplegó solo la versión 2, que detecta el 89,9 % de los ataques del tráfico demo.
> Limitaciones: la precisión de alertas es moderada (42 % en la prueba de v1, 59 % de v2 en el tráfico demo), así que el analista sigue revisando falsos positivos, y el umbral se calibró con etiquetas de validación; en una empresa vendrían del feedback del SOC. Como trabajo futuro: capturar ese feedback en el dashboard y entrenar detectores por grupo de dispositivos.
> Muchas gracias. ¿Preguntas?

---

## Preguntas probables (respuestas cortas)

- **¿Por qué no supervisado si el dataset tiene etiquetas?** En una red real no hay etiquetas y los ataques nuevos no se parecen a los conocidos. Usamos las etiquetas solo para medir y calibrar el umbral.
- **¿Por qué PR-AUC y no accuracy?** Con ~1,5 % de anomalías, un modelo que dice "todo normal" tiene 98,5 % de accuracy. PR-AUC mide la calidad de las alertas.
- **¿Por qué LOF rinde tan poco?** Se basa en distancias, que pierden contraste en alta dimensión con variables muy sesgadas, y en modo novelty se limita a 15 mil filas en memoria.
- **¿Qué pasa si el reentrenamiento produce un modelo peor?** No se promueve: champion y challenger se comparan en el mismo hold-out y además hay un PR-AUC mínimo de 0,3.
- **¿Cuánto cuesta?** Container Apps escala a cero; el entrenamiento tarda segundos en los runners gratuitos de GitHub.
- **¿Cómo se versiona todo?** El tag de la imagen une el commit con la versión del modelo; MLflow guarda parámetros, métricas y el registro de versiones; `/api/health` expone la versión servida.
