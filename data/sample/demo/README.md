# Archivos de prueba para la demo

Flujos **reales** de UNSW-NB15 del 18-02-2015 (día que el modelo nunca usó para entrenar; se excluye la hora 3, que ya está en `../demo_traffic.csv`). Mismo formato crudo que acepta la app (`POST /api/analyze` o botón *Upload* del dashboard).

| Archivo | Flujos | Ataques | Resultado en producción (modelo v2, 16-12-2026) |
|---|---|---|---|
| `1_trafico_normal.csv` | 2000 | 0 | 141 alertas (7 %): son **falsas alarmas**; no hay ataques que detectar |
| `2_trafico_con_ataques.csv` | 3000 | 600 (20 %, mezcla de familias) | 726 alertas · **recall 91,0 %** · precisión 75,2 % |
| `3_trafico_sin_etiquetas.csv` | 3000 | (oculto) | mismo tráfico que el 2 **sin etiquetas**: 726 alertas, sin recall/precisión (caso real) |
| `4_reconocimiento_dos_exploits.csv` | 2000 | 200 (exploits, reconnaissance, DoS) | 301 alertas · **recall 86,5 %** · precisión 57,5 % |

Columnas mínimas obligatorias: `protocol`, `state`, `service`, `sbytes`, `dbytes`, `spkts`, `dpkts`, `dur`. Las etiquetas (`binary_label`, `attack_label`) son **opcionales**: el modelo nunca las usa para decidir; si vienen, la app solo las usa para mostrar cuántos ataques detectó.
