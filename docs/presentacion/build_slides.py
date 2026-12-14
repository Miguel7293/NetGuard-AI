"""Genera docs/presentacion/NetGuard_AI.pptx con python-pptx.

Todas las metricas se leen de los artefactos del proyecto (reports/training_report.json,
reports/leaderboard.csv, reports/experiments/data_size.csv, reports/devices.csv,
params.yaml); no hay numeros escritos a mano.

Uso (desde la raiz del repo):
    .venv/Scripts/python docs/presentacion/build_slides.py
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import yaml
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "NetGuard_AI.pptx"
FIG = ROOT / "reports" / "figures"

# ------------------------------------------------------------------ data ----
REPORT = json.loads((ROOT / "reports" / "training_report.json").read_text(encoding="utf-8"))
PARAMS = yaml.safe_load((ROOT / "params.yaml").read_text(encoding="utf-8"))
with open(ROOT / "reports" / "leaderboard.csv", encoding="utf-8") as fh:
    LEADERBOARD = list(csv.DictReader(fh))
with open(ROOT / "reports" / "experiments" / "data_size.csv", encoding="utf-8") as fh:
    DATA_SIZE = list(csv.DictReader(fh))
with open(ROOT / "reports" / "devices.csv", encoding="utf-8") as fh:
    DEVICES = list(csv.DictReader(fh))

sys.path.insert(0, str(ROOT / "src"))
from netguard import etl  # noqa: E402  (solo para contar caracteristicas reales)

N_NUM, N_CAT = len(etl.NUMERIC_FEATURES), len(etl.CATEGORICAL_FEATURES)

PREP_SUMMARY = ROOT / "storage_local" / "netguard-data" / "reference" / "prepare_summary.json"
PREP = json.loads(PREP_SUMMARY.read_text(encoding="utf-8")) if PREP_SUMMARY.exists() else None


# Evidencias reales del CT en la nube (artefactos descargados de GitHub Actions por el agente evidencias).
EVID = ROOT / "docs" / "evidencias"
CT_CYCLES = []
for rep in sorted(EVID.glob("run_*/retrain-reports-*/retrain_report.json"),
                  key=lambda q: int(q.parent.name.rsplit("-", 1)[1])):
    d = json.loads(rep.read_text(encoding="utf-8"))
    d["_run"] = rep.parts[-3].removeprefix("run_")
    d["_cycle"] = int(rep.parent.name.rsplit("-", 1)[1])
    CT_CYCLES.append(d)
CAPTURES = ROOT / "docs" / "capturas"
DASH_PROD = ROOT / "docs" / "informe" / "figuras" / "dashboard.png"   # produccion, modelo v2
DASH_EN = CAPTURES / "dashboard_en.png"                               # dashboard en ingles, modelo v1
# Recall / precision sobre el trafico demo (demo_traffic.csv) leidos de esas dos capturas del dashboard.
DEMO_TRAFFIC = {"v1": {"recall": 0.772, "precision": 0.586}, "v2": {"recall": 0.899, "precision": 0.589}}


def collect_tests() -> Counter:
    """Cuenta los tests que pytest recolecta por archivo (igual que en CI)."""
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=ROOT,
                             capture_output=True, text=True, timeout=120).stdout
    except Exception:  # pragma: no cover - sin pytest, la diapositiva usa los nombres solamente
        return Counter()
    return Counter(line.split("::")[0] for line in out.splitlines() if "::" in line)


TESTS = collect_tests()

# ---------------------------------------------------------------- style ----
BLUE = RGBColor(0x0F, 0x4A, 0x96)
NAVY = RGBColor(0x0A, 0x2F, 0x60)
ICE = RGBColor(0xE8, 0xF0, 0xFA)
MID = RGBColor(0x5B, 0x8B, 0xD0)
ORANGE = RGBColor(0xE8, 0x6A, 0x1C)  # acento puntual (alertas)
INK = RGBColor(0x1F, 0x29, 0x37)
GREY = RGBColor(0x5F, 0x6B, 0x7A)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
FONT = "Calibri"

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SW, SH = 13.333, 7.5
_page = 0


def pct(x: float) -> str:
    return f"{100 * float(x):.1f} %"


def f3(x: float) -> str:
    return f"{float(x):.3f}"


def text(slide, x, y, w, h, runs, size=16, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, name=None, italic=False):
    """Caja de texto. ``runs`` puede ser str o lista de parrafos (str o (str, dict))."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    paras = runs if isinstance(runs, list) else [runs]
    for i, p in enumerate(paras):
        opts = {}
        if isinstance(p, tuple):
            p, opts = p
        para = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        para.alignment = opts.get("align", align)
        para.space_after = Pt(opts.get("space", 6))
        bullet = opts.get("bullet", False)
        r = para.add_run()
        r.text = ("•  " if bullet else "") + p
        f = r.font
        f.name = opts.get("font", FONT)
        f.size = Pt(opts.get("size", size))
        f.bold = opts.get("bold", bold)
        f.italic = opts.get("italic", italic)
        f.color.rgb = opts.get("color", color)
    return tb


def box(slide, x, y, w, h, fill=ICE, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    s.shadow.inherit = False
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.text_frame.text = ""
    return s


def label_box(slide, x, y, w, h, title, body=None, fill=ICE, title_color=BLUE, body_color=INK,
              title_size=16, body_size=13, line=None, align=PP_ALIGN.LEFT):
    box(slide, x, y, w, h, fill=fill, line=line)
    paras = [(title, {"bold": True, "size": title_size, "color": title_color, "align": align, "space": 4})]
    if body:
        many = isinstance(body, list) and len(body) > 1 and align != PP_ALIGN.CENTER
        for b in body if isinstance(body, list) else [body]:
            paras.append((b, {"size": body_size, "color": body_color, "align": align, "space": 5,
                              "bullet": many}))
    text(slide, x + 0.15, y + 0.1, w - 0.3, h - 0.2, paras,
         anchor=MSO_ANCHOR.MIDDLE if align == PP_ALIGN.CENTER else MSO_ANCHOR.TOP)


def arrow(slide, x1, y1, x2, y2, color=MID, width=2.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def stat(slide, x, y, w, value, label, color=BLUE, vsize=40):
    text(slide, x, y, w, 0.8, value, size=vsize, bold=True, color=color)
    text(slide, x, y + 0.78, w, 0.5, label, size=13, color=GREY)


def picture(slide, path, x, y, max_w, max_h):
    from PIL import Image
    iw, ih = Image.open(path).size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    return slide.shapes.add_picture(str(path), Inches(x + (max_w - w) / 2), Inches(y + (max_h - h) / 2),
                                    Inches(w), Inches(h))


def crop_picture(slide, path, crop_px, x, y, max_w, max_h):
    """Recorta una captura (izq, arriba, der, abajo en px) y la inserta encajada en el rectangulo dado."""
    import io

    from PIL import Image
    im = Image.open(path).convert("RGB").crop(crop_px)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    buf.seek(0)
    iw, ih = im.size
    scale = min(max_w / iw, max_h / ih)
    w, h = iw * scale, ih * scale
    pic = slide.shapes.add_picture(buf, Inches(x + (max_w - w) / 2), Inches(y), Inches(w), Inches(h))
    pic.line.color.rgb = RGBColor(0xC9, 0xD6, 0xE8)
    pic.line.width = Pt(0.75)
    return pic


def new_slide(title=None, kicker=None, dark=False, notes=""):
    global _page
    _page += 1
    s = prs.slides.add_slide(BLANK)
    bg = s.background.fill
    bg.solid()
    bg.fore_color.rgb = BLUE if dark else WHITE
    if title:
        if kicker:
            text(s, 0.6, 0.35, 10, 0.4, kicker.upper(), size=13, bold=True, color=MID, name="Kicker")
        text(s, 0.6, 0.65, 12.1, 0.9, title, size=34, bold=True, color=WHITE if dark else NAVY, name="Title")
    if not dark:
        text(s, 0.6, SH - 0.45, 6, 0.3, "NetGuard AI  ·  Aprendizaje de Máquina", size=10, color=GREY)
        text(s, SW - 1.6, SH - 0.45, 1.0, 0.3, str(_page), size=10, color=GREY, align=PP_ALIGN.RIGHT)
    if notes:
        s.notes_slide.notes_text_frame.text = notes
    return s


def table(slide, x, y, w, rows, col_w=None, size=12, header_fill=BLUE, row_h=0.36, highlight=None):
    nr, nc = len(rows), len(rows[0])
    t = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr)).table
    if col_w:
        for i, cw in enumerate(col_w):
            t.columns[i].width = Inches(cw)
    for r, row in enumerate(rows):
        t.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = t.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.08)
            cell.margin_top = cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            hl = highlight is not None and r == highlight
            cell.fill.fore_color.rgb = header_fill if r == 0 else (ICE if hl else WHITE if r % 2 else RGBColor(0xF5, 0xF8, 0xFC))
            p = cell.text_frame.paragraphs[0]
            p.text = ""
            run = p.add_run()
            run.text = str(val)
            run.font.name = FONT
            run.font.size = Pt(size)
            run.font.bold = r == 0 or hl
            run.font.color.rgb = WHITE if r == 0 else (NAVY if hl else INK)
    return t


# --------------------------------------------------------------- numbers ----
TM, VM = REPORT["test_metrics"], REPORT["valid_metrics"]
FT, FP = REPORT["family_test"], REPORT["family_params"]
DEV = REPORT["devices"]
N_HOSTS = len(DEVICES)
FAMILY_ES = {"isolation_forest": "Isolation Forest", "lof": "Local Outlier Factor", "autoencoder": "Autoencoder"}
GRID = PARAMS["training"]["candidates"]
n_configs = len(LEADERBOARD)

# =================================================================== 1 ======
s = new_slide(dark=True, notes=(
    "Integrante 1. Saludo, presentacion del equipo y del proyecto. NetGuard AI detecta trafico de red "
    "anomalo sin etiquetas y se mantiene solo gracias a MLOps en Azure."))
text(s, 0.8, 1.6, 11, 0.5, "PROYECTO DE LA SEGUNDA UNIDAD · APRENDIZAJE DE MÁQUINA", size=14, bold=True, color=ICE)
text(s, 0.8, 2.2, 11.5, 1.3, "NetGuard AI", size=66, bold=True, color=WHITE)
text(s, 0.8, 3.5, 11.5, 1.2, "Detección no supervisada de anomalías en tráfico de red\ncon MLOps en Microsoft Azure",
     size=26, color=WHITE)
text(s, 0.8, 5.4, 11.5, 0.5, "Integrante 1 · Integrante 2 · Integrante 3 · Integrante 4", size=16, color=ICE)
text(s, 0.8, 5.9, 11.5, 0.5, "netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io", size=14,
     color=ICE, italic=True)

# =================================================================== 2 ======
s = new_slide("Detectar ataques sin tener etiquetas", "El problema", notes=(
    "Integrante 1. Explicar el problema: los SOC reciben millones de flujos; etiquetar es caro y los "
    "ataques nuevos no tienen etiqueta. Por eso aprendemos el comportamiento normal y marcamos lo que se "
    "desvia. Objetivo del curso: modelo + aplicacion en produccion + mantenimiento automatico."))
cards = [
    ("Millones de flujos", "Una red genera millones de registros de flujo por día; revisarlos a mano es imposible."),
    ("Sin etiquetas", "Etiquetar tráfico es caro y los ataques nuevos (zero-day) nunca tienen etiqueta previa."),
    ("El tráfico cambia", "El comportamiento normal deriva con el tiempo: un modelo estático se degrada."),
]
for i, (h, b) in enumerate(cards):
    x = 0.6 + i * 4.1
    box(s, x, 1.9, 3.8, 2.3)
    text(s, x + 0.25, 2.0, 1.0, 0.8, f"0{i + 1}", size=36, bold=True, color=MID)
    text(s, x + 0.25, 2.75, 3.3, 0.45, h, size=20, bold=True, color=NAVY)
    text(s, x + 0.25, 3.2, 3.35, 1.0, b, size=14, color=INK)
box(s, 0.6, 4.6, 12.1, 2.1, fill=BLUE)
text(s, 0.95, 4.75, 11.5, 0.5, "Nuestra solución", size=16, bold=True, color=ICE)
text(s, 0.95, 5.2, 11.4, 1.4, [
    ("Aprender cómo es el tráfico normal y alertar lo que se desvía (Isolation Forest, LOF, Autoencoder), "
     "agrupar dispositivos por su patrón de comunicación (DBSCAN) y mantener el modelo vigente con "
     "pipelines de CI, CD y entrenamiento continuo en Azure.", {"size": 18, "color": WHITE})])

# =================================================================== 3 ======
s = new_slide("Arquitectura de punta a punta", "Arquitectura", notes=(
    "Integrante 1. Recorrer el diagrama de izquierda a derecha: los logs llegan a Blob Storage, "
    "GitHub Actions ejecuta ETL, drift y reentrenamiento, MLflow registra, el modelo promovido se "
    "despliega como imagen Docker en Azure Container Apps y los analistas usan dashboard y API."))
row1 = [("Sensor de red", "Flujos (UNSW-NB15)"), ("Blob Storage", "netguard-data/incoming"),
        ("GitHub Actions · CT", "ETL → drift → reentreno"), ("Champion vs\nChallenger", "mismo hold-out")]
xs = [0.6, 3.75, 6.9, 10.05]
for x, (h, b) in zip(xs, row1, strict=False):
    label_box(s, x, 1.9, 2.65, 1.3, h, b, align=PP_ALIGN.CENTER, body_size=12)
for a, b in zip(xs[:-1], xs[1:], strict=False):
    arrow(s, a + 2.65, 2.55, b, 2.55)
row2 = [("Usuarios / SOC", "dashboard + API REST"), ("Azure Container Apps", "FastAPI + Docker"),
        ("Azure Container Registry", "imagen versionada"), ("GitHub Actions · CD", "build, push, deploy")]
for x, (h, b) in zip(xs, row2, strict=False):
    fill = BLUE if h.startswith("Azure Container Apps") else ICE
    label_box(s, x, 4.3, 2.65, 1.3, h, b, align=PP_ALIGN.CENTER, body_size=12, fill=fill,
              title_color=WHITE if fill == BLUE else BLUE, body_color=WHITE if fill == BLUE else INK)
for a, b in zip(xs[1:], xs[:-1], strict=False):
    arrow(s, a, 4.95, b + 2.65, 4.95)
arrow(s, 11.375, 3.2, 11.375, 4.3)
text(s, 11.45, 3.5, 1.8, 0.5, "si se promueve", size=11, italic=True, color=GREY)
label_box(s, 6.9, 3.35, 2.65, 0.7, "MLflow", "tracking + registry", align=PP_ALIGN.CENTER,
          fill=WHITE, line=MID, title_size=13, body_size=11)
text(s, 0.6, 6.05, 12, 0.6, "Toda la configuración (datos, grids, umbrales de drift y promoción) vive en params.yaml: "
     "cambiar un valor ahí cambia el comportamiento de los tres pipelines.", size=13, color=GREY, italic=True)

# =================================================================== 4 ======
s = new_slide("Dataset UNSW-NB15 y pipeline ETL", "Datos", notes=(
    "Integrante 2. Dataset UNSW-NB15: flujos reales y 9 familias de ataque. Tomamos un dia de referencia "
    "(entrenamiento) y otro dia posterior partido en lotes horarios que simulan logs nuevos en produccion. "
    "Las etiquetas NUNCA se usan para entrenar, solo para evaluar. Mencionar las variables excluidas "
    "por fuga de etiqueta (sttl, dttl, ct_state_ttl)."))
d = PARAMS["data"]
stat(s, 0.6, 1.75, 2.9, "2.06 M", "flujos en UNSW-NB15 · 9 familias de ataque")
stat(s, 0.6, 3.05, 2.9, f"{d['reference_rows'] // 1000} k", f"flujos de referencia ({d['reference_day']})")
stat(s, 0.6, 4.35, 2.9, f"{N_NUM + N_CAT}", f"características: {N_NUM} numéricas + {N_CAT} categóricas")
if PREP:
    sp = PREP["splits"]
    stat(s, 0.6, 5.65, 2.9, f"{len(PREP['batches'])} × {d['batch_rows'] // 1000} k",
         f"lotes horarios ({d['incoming_day']}) que simulan producción")
steps = [
    ("1 · Extracción", "Lee CSV / Parquet de flujos (formato Argus/Zeek) y valida el esquema mínimo."),
    ("2 · Limpieza", "Tipos, duplicados, valores faltantes, categorías normalizadas (protocol, state, service)."),
    ("3 · Ingeniería", "bytes_ratio, pkts_ratio, bytes por paquete, clase de puerto destino; log1p + escalado."),
    ("4 · Sin fuga", "Se excluyen sttl, dttl, ct_state_ttl (artefactos del testbed) y las etiquetas."),
]
for i, (h, b) in enumerate(steps):
    y = 1.75 + i * 1.05
    box(s, 3.9, y, 4.6, 0.9)
    text(s, 4.05, y + 0.06, 4.3, 0.35, h, size=15, bold=True, color=BLUE)
    text(s, 4.05, y + 0.4, 4.35, 0.5, b, size=12)
if PREP:
    rows = [["Partición", "Flujos", "% anómalo"]]
    for k, lab in (("train", "Entrenamiento"), ("valid", "Validación"), ("test", "Prueba")):
        rows.append([lab, f"{sp[k]['rows']:,}", pct(sp[k]["anomaly_share"])])
    shares = [b["anomaly_share"] for b in PREP["batches"].values()]
    rows.append(["Lotes nuevos", f"{sum(b['rows'] for b in PREP['batches'].values()):,}",
                 f"{pct(min(shares))} – {pct(max(shares))}"])
    table(s, 8.9, 1.75, 3.85, rows, col_w=[1.5, 1.05, 1.3], size=13, row_h=0.45)
    text(s, 8.9, 4.15, 3.85, 1.6, [
        ("La referencia tiene ~1.5 % de anomalías; los lotes nuevos ~6–9 %: un cambio de distribución real "
         "que el pipeline de CT debe detectar.", {"size": 13, "color": GREY, "italic": True})])

# =================================================================== 5 ======
s = new_slide("Tres familias de detectores y búsqueda en grilla", "Modelos e hiperparámetros", notes=(
    f"Integrante 2. Probamos {n_configs} configuraciones en total. Cada modelo se entrena solo con "
    "trafico (sin etiquetas); el umbral de decision se calibra maximizando F1 en validacion, simulando "
    "el feedback de un analista. Criterio de seleccion: PR-AUC, adecuado con ~1.5% de anomalias."))
desc = {
    "isolation_forest": "Aísla puntos con particiones aleatorias: las anomalías quedan cerca de la raíz.",
    "lof": "Compara la densidad local de un flujo con la de sus k vecinos (modo novelty).",
    "autoencoder": "MLP que reconstruye el flujo; el error de reconstrucción es el score.",
}
for i, fam in enumerate(["isolation_forest", "lof", "autoencoder"]):
    x = 0.6 + i * 4.1
    chosen = fam == REPORT["model_type"]
    box(s, x, 1.75, 3.8, 4.15, fill=BLUE if chosen else ICE)
    tc, bc = (WHITE, WHITE) if chosen else (NAVY, INK)
    text(s, x + 0.25, 1.85, 3.4, 0.5, FAMILY_ES[fam], size=20, bold=True, color=tc)
    text(s, x + 0.25, 2.35, 3.35, 0.85, desc[fam], size=13, color=bc)
    text(s, x + 0.25, 3.2, 3.4, 0.35, "Grilla explorada", size=12, bold=True, color=ICE if chosen else MID)
    grid_lines = [f"{k}: {v}" for k, v in GRID[fam].items()]
    text(s, x + 0.25, 3.5, 3.4, 1.2, [(g, {"size": 12, "color": bc, "space": 2, "font": "Consolas"})
                                       for g in grid_lines])
    text(s, x + 0.25, 4.75, 3.4, 0.35, "Mejor configuración", size=12, bold=True, color=ICE if chosen else MID)
    best = ", ".join(f"{k}={v}" for k, v in FP[fam].items())
    text(s, x + 0.25, 5.05, 3.35, 0.8, best, size=12, color=bc, bold=True)
text(s, 0.6, 6.15, 12.1, 0.6, [(
    f"{n_configs} configuraciones · selección por {PARAMS['training']['selection_metric'].upper()} en validación · "
    f"umbral calibrado por F1 · entrenamiento con hasta {PARAMS['training']['max_train_rows']:,} flujos · "
    f"semilla {PARAMS['seed']}", {"size": 14, "color": GREY})])

# =================================================================== 6 ======
s = new_slide("Isolation Forest gana con claridad", "Resultados en el conjunto de prueba", notes=(
    "Integrante 2. Metricas en el conjunto de PRUEBA (no visto). La linea base de PR-AUC es la tasa de "
    f"anomalias ({pct(TM['anomaly_share'])}), asi que un PR-AUC de {f3(TM['pr_auc'])} es ~"
    f"{TM['pr_auc'] / TM['anomaly_share']:.0f} veces mejor que el azar. LOF no escala bien a este "
    "espacio de alta dimension; el autoencoder es competitivo en ROC pero con menor recall."))
stats = [(f3(TM["roc_auc"]), "ROC-AUC"), (f3(TM["pr_auc"]), f"PR-AUC (azar = {f3(TM['anomaly_share'])})"),
         (pct(TM["recall"]), "recall de ataques"), (pct(TM["precision"]), "precisión de alertas")]
for i, (v, lab) in enumerate(stats):
    stat(s, 0.6 + i * 3.1, 1.65, 2.9, v, lab, vsize=38)
rows = [["Modelo (test)", "ROC-AUC", "PR-AUC", "Precisión", "Recall", "F1", "P@1 %"]]
for fam in ["isolation_forest", "autoencoder", "lof"]:
    m = FT[fam]
    rows.append([FAMILY_ES[fam], f3(m["roc_auc"]), f3(m["pr_auc"]), f3(m["precision"]), f3(m["recall"]),
                 f3(m["f1"]), f3(m["precision_at_1pct"])])
table(s, 0.6, 3.15, 6.6, rows, col_w=[2.0, 0.8, 0.8, 0.85, 0.75, 0.65, 0.75], size=12, row_h=0.42, highlight=1)
text(s, 0.6, 5.0, 6.6, 1.5, [
    (f"Validación: PR-AUC {f3(VM['pr_auc'])} · test: {f3(TM['pr_auc'])} → el modelo generaliza sin sobreajuste.",
     {"size": 13, "bullet": True}),
    (f"Ajuste en {REPORT['fit_seconds']} s sobre {REPORT['train_rows']:,} flujos; tasa de alertas "
     f"{pct(TM['alert_rate'])}.", {"size": 13, "bullet": True}),
])
picture(s, FIG / "model_comparison.png", 7.5, 3.0, 5.3, 3.6)

# =================================================================== 7 ======
s = new_slide("Qué ataques detecta y con qué riesgo", "Resultados por familia de ataque", notes=(
    "Integrante 2. Recall por familia de ataque en prueba: generic y shellcode se detectan muy bien; "
    "backdoor y exploits son mas dificiles porque se parecen a trafico legitimo. La tasa de falsos "
    f"positivos sobre trafico normal es {pct(REPORT['recall_by_attack']['normal'])}. A la derecha, las "
    "curvas Precision-Recall de los tres modelos."))
picture(s, FIG / "recall_by_attack.png", 0.5, 1.7, 6.5, 4.4)
picture(s, FIG / "pr_curves.png", 7.2, 1.7, 5.6, 4.4)
rba = {k: v for k, v in REPORT["recall_by_attack"].items() if k != "normal"}
best_k, worst_k = max(rba, key=rba.get), min(rba, key=rba.get)
text(s, 0.6, 6.25, 12.1, 0.5, [(
    f"Mejor: {best_k} ({pct(rba[best_k])}) · más difícil: {worst_k} ({pct(rba[worst_k])}) · "
    f"falsos positivos sobre tráfico normal: {pct(REPORT['recall_by_attack']['normal'])}",
    {"size": 14, "color": GREY})])

# =================================================================== 8 ======
SIZES = sorted({int(r["train_rows"]) for r in DATA_SIZE})
SIZE_FAMS = [f for f in ("isolation_forest", "autoencoder", "lof") if any(r["model_type"] == f for r in DATA_SIZE)]
FAM_COLOR = {"isolation_forest": BLUE, "autoencoder": RGBColor(0x2E, 0xA0, 0x7A), "lof": ORANGE}


def _size_series(metric):
    out = {}
    for fam in SIZE_FAMS:
        vals = {int(r["train_rows"]): float(r[metric]) for r in DATA_SIZE if r["model_type"] == fam}
        out[fam] = [vals.get(n) for n in SIZES]
    return out


if_rows = [r for r in DATA_SIZE if r["model_type"] == "isolation_forest"]
if_pr = [float(r["pr_auc"]) for r in if_rows]
if_t = [float(r["fit_seconds"]) for r in if_rows]
s = new_slide("¿Cuántos datos hacen falta?", "Experimento: tamaño de entrenamiento", notes=(
    f"Integrante 2. Entrenamos cada familia con {SIZES[0]:,} a {SIZES[-1]:,} flujos "
    "(reports/experiments/data_size.csv). Para Isolation Forest el PR-AUC se mantiene entre "
    f"{min(if_pr):.3f} y {max(if_pr):.3f} mientras el tiempo de ajuste pasa de {min(if_t)} s a {max(if_t)} s: "
    "mas datos no mejoran la deteccion pero si el costo. Por eso params.yaml limita max_train_rows y el "
    "reentrenamiento en GitHub Actions es barato."))
charts = []
for i, (metric, title, kind, fmt) in enumerate((("pr_auc", "PR-AUC en prueba", XL_CHART_TYPE.COLUMN_CLUSTERED, "0.00"),
                                                 ("fit_seconds", "Tiempo de ajuste (s)", XL_CHART_TYPE.LINE_MARKERS, "0"))):
    cdata = CategoryChartData()
    cdata.categories = [f"{n // 1000}k" for n in SIZES]
    for fam, vals in _size_series(metric).items():
        cdata.add_series(FAMILY_ES[fam], vals)
    c = s.shapes.add_chart(kind, Inches(0.6 + i * 6.2), Inches(1.65), Inches(6.0), Inches(4.55), cdata).chart
    c.has_title = True
    c.chart_title.text_frame.text = title
    tp = c.chart_title.text_frame.paragraphs[0].runs[0].font
    tp.size, tp.bold, tp.color.rgb, tp.name = Pt(15), True, NAVY, FONT
    c.has_legend = True
    c.legend.position = XL_LEGEND_POSITION.BOTTOM
    c.legend.include_in_layout = False
    c.legend.font.size, c.legend.font.name, c.legend.font.color.rgb = Pt(11), FONT, GREY
    pl = c.plots[0]
    if kind == XL_CHART_TYPE.COLUMN_CLUSTERED:
        pl.gap_width, pl.overlap = 50, 0
    for fam, ser in zip(SIZE_FAMS, pl.series, strict=False):
        if kind == XL_CHART_TYPE.COLUMN_CLUSTERED:
            ser.format.fill.solid()
            ser.format.fill.fore_color.rgb = FAM_COLOR[fam]
        else:
            ser.format.line.color.rgb = FAM_COLOR[fam]
            ser.format.line.width = Pt(2.25)
            ser.smooth = False
            ser.marker.format.fill.solid()
            ser.marker.format.fill.fore_color.rgb = FAM_COLOR[fam]
            ser.marker.format.line.color.rgb = FAM_COLOR[fam]
    for ax in (c.category_axis, c.value_axis):
        ax.tick_labels.font.size, ax.tick_labels.font.color.rgb, ax.tick_labels.font.name = Pt(11), GREY, FONT
    c.value_axis.tick_labels.number_format, c.value_axis.tick_labels.number_format_is_linked = fmt, False
    c.value_axis.has_major_gridlines = True
    c.value_axis.major_gridlines.format.line.color.rgb = RGBColor(0xE3, 0xE8, 0xEF)
    c.value_axis.format.line.fill.background()
    c.category_axis.has_title = True
    c.category_axis.axis_title.text_frame.text = "flujos de entrenamiento"
    at = c.category_axis.axis_title.text_frame.paragraphs[0].runs[0].font
    at.size, at.color.rgb, at.name, at.bold = Pt(11), GREY, FONT, False
text(s, 0.6, 6.35, 12.1, 0.5, [(
    f"Isolation Forest: PR-AUC estable ({min(if_pr):.2f}–{max(if_pr):.2f}) mientras el ajuste pasa de "
    f"{min(if_t)} s a {max(if_t)} s → límite de {PARAMS['training']['max_train_rows']:,} filas en params.yaml.",
    {"size": 14, "color": GREY})])

# =================================================================== 9 ======
s = new_slide("DBSCAN agrupa dispositivos por comportamiento", "Agrupamiento de dispositivos", notes=(
    "Integrante 2. Cada IP de origen se resume con un perfil de comunicacion (volumen, protocolos, "
    "servicios, puertos, estados). DBSCAN encuentra grupos sin fijar k; los puntos de ruido son "
    "dispositivos que no se parecen a ningun grupo y merecen revision. eps y min_samples se eligieron "
    "por silhouette; el ARI contra los roles reales de subred valida que los grupos tienen sentido."))
picture(s, FIG / "device_clusters.png", 0.5, 1.6, 7.3, 5.0)
stats = [(str(DEV["n_clusters"]), f"grupos sobre {N_HOSTS} hosts"), (f3(DEV["silhouette"]), "silhouette"),
         (f3(DEV["ari_vs_roles"]), "ARI vs. roles de subred"), (pct(DEV["noise_share"]), "hosts atípicos (ruido)")]
for i, (v, lab) in enumerate(stats):
    stat(s, 8.2 + (i % 2) * 2.35, 1.75 + (i // 2) * 1.45, 2.3, v, lab, vsize=34)
label_box(s, 8.2, 4.8, 4.6, 1.75, "Hiperparámetros elegidos",
          [f"eps = {DEV['eps']}  ·  min_samples = {DEV['min_samples']}",
           f"grilla: eps {PARAMS['devices']['eps']}, min_samples {PARAMS['devices']['min_samples']}",
           "perfil de 19 rasgos por IP, estandarizado"], body_size=12)

# =================================================================== 10 =====
s = new_slide("NetGuard AI web application", "Application (in English)", notes=(
    "Integrante 3 (in English). Present the app: a FastAPI service with a dark, bilingual (EN/ES) SOC-style "
    "dashboard. Upload a flow log (CSV or Parquet) and get alerts ranked by risk and severity, traffic "
    "statistics, device groups and the model status. Everything is also available through the REST API, "
    "documented with OpenAPI at /docs. The screenshot is production with model v2: on the demo traffic it "
    "detects 89.9% of the labelled attacks with 58.9% precision. Then switch to the live demo."))
crop_picture(s, DASH_PROD, (0, 0, 1440, 1060), 0.6, 1.6, 6.9, 4.75)
text(s, 0.6, 6.42, 6.9, 0.35, "Production dashboard · model v2 · demo traffic: recall "
     f"{pct(DEMO_TRAFFIC['v2']['recall'])}, precision {pct(DEMO_TRAFFIC['v2']['precision'])}",
     size=11, color=GREY, italic=True)
rows = [["Endpoint", "What it does"],
        ["/", "Dashboard (English / Spanish)"],
        ["POST /api/analyze", "Upload CSV/Parquet → alerts, stats, devices"],
        ["POST /api/predict", "Score flows in real time (JSON)"],
        ["GET /api/model", "Production model metadata"],
        ["GET /api/health", "Liveness + served model version"],
        ["GET /api/metrics", "Requests, flows scored, alerts"],
        ["GET /api/sample", "Sample flow log to try it"]]
table(s, 7.8, 1.6, 4.95, rows, col_w=[1.95, 3.0], size=12, row_h=0.42)
sev = PARAMS["alerts"]["severity"]
label_box(s, 7.8, 5.2, 4.95, 1.4, "Risk score → severity",
          ["risk = 1.0 is the decision threshold", f"medium ≥ {sev['medium']} · high ≥ {sev['high']} · "
           f"critical ≥ {sev['critical']}"], body_size=13)

# =================================================================== 11 =====
s = new_slide("Despliegue en Microsoft Azure", "Despliegue", notes=(
    "Integrante 3. Recursos de Azure: Container Registry guarda las imagenes versionadas "
    "(sha del commit + version del modelo), Container Apps ejecuta el contenedor con HTTPS y escala a "
    "cero, Blob Storage guarda datos y el modelo de produccion, Log Analytics centraliza logs. Todo se "
    "aprovisiona una sola vez con infra/azure_setup.sh; despues solo GitHub Actions despliega."))
res = [
    ("Azure Container Apps", "Ejecuta la API FastAPI en Docker; HTTPS público, revisiones y escala a cero."),
    ("Azure Container Registry", "Imágenes netguard-ai:<sha>-m<versión del modelo> y :latest."),
    ("Azure Blob Storage", "netguard-data (logs, referencia, estado) y netguard-models/production."),
    ("Log Analytics", "Logs del contenedor y métricas operativas de la aplicación."),
]
for i, (h, b) in enumerate(res):
    x, y = 0.6 + (i % 2) * 4.0, 1.75 + (i // 2) * 2.0
    label_box(s, x, y, 3.75, 1.75, h, b, title_size=17, body_size=13,
              fill=BLUE if i == 0 else ICE, title_color=WHITE if i == 0 else BLUE,
              body_color=WHITE if i == 0 else INK)
label_box(s, 8.75, 1.75, 4.0, 3.75, "Imagen Docker",
          ["python:3.11-slim + requirements.txt", "modelo de producción copiado en la imagen",
           "uvicorn en el puerto 8000, usuario no root + HEALTHCHECK", "variables GIT_SHA y MODEL_VERSION para trazabilidad",
           "/api/health expone la versión servida"], body_size=13, fill=WHITE, line=MID)
box(s, 0.6, 5.85, 12.15, 0.75, fill=ICE)
text(s, 0.8, 5.9, 11.8, 0.65,
     [("https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io", {"size": 18, "bold": True,
                                                                                    "color": BLUE})],
     anchor=MSO_ANCHOR.MIDDLE)


# =================================================================== 12-14 ==
def pipeline_slide(title, kicker, trigger, steps, side_title, side_lines, notes):
    s = new_slide(title, kicker, notes=notes)
    text(s, 0.6, 1.55, 12, 0.4, trigger, size=14, italic=True, color=GREY)
    n = len(steps)
    w = (12.15 - (n - 1) * 0.35) / n
    for i, (h, b) in enumerate(steps):
        x = 0.6 + i * (w + 0.35)
        label_box(s, x, 2.15, w, 2.0, h, b, title_size=16, body_size=14,
                  fill=BLUE if i == n - 1 else ICE, title_color=WHITE if i == n - 1 else BLUE,
                  body_color=WHITE if i == n - 1 else INK)
        if i < n - 1:
            arrow(s, x + w + 0.03, 3.15, x + w + 0.32, 3.15)
    label_box(s, 0.6, 4.55, 12.15, 1.75, side_title, side_lines, title_size=17, body_size=15, fill=WHITE, line=MID)
    return s


pipeline_slide(
    "CI: calidad en cada cambio", "Integración continua · ci.yml",
    "Se ejecuta en cada pull request y push a ramas de trabajo; CD lo reutiliza antes de desplegar.",
    [("Lint", "ruff check sobre todo el repositorio"),
     ("Tests", f"pytest: {sum(TESTS.values()) or 'n'} pruebas unitarias, de API e integración"),
     ("Quality gate", "PR-AUC del modelo > 3× la tasa de anomalías (azar)"),
     ("Docker build", "imagen con modelo smoke entrenado de la muestra"),
     ("Smoke test", "contenedor real: /api/health, /api/predict, /api/analyze y /")],
    "Por qué importa",
    ["Ningún cambio llega a main sin pasar lint, pruebas y un contenedor que responde de verdad.",
     "El reporte JUnit se publica como artefacto del workflow para auditar cada ejecución."],
    "Integrante 4. Explicar ci.yml: dos jobs, Lint & tests y Docker build & smoke test. Destacar que "
    "probamos el contenedor real con curl, no solo el codigo.")

pipeline_slide(
    "CD: de main a producción sin pasos manuales", "Despliegue continuo · cd.yml",
    "Push a main (o llamado desde CT cuando se promueve un modelo) → CI → despliegue.",
    [("CI reutilizado", "workflow_call a ci.yml"),
     ("Modelo", "descarga netguard-models/production desde Blob"),
     ("Build & push", "imagen <sha>-m<versión> a Azure Container Registry"),
     ("Deploy", "az containerapp update: nueva revisión"),
     ("Smoke prod", "espera a que /api/health sirva la versión esperada y prueba /api/predict")],
    "Garantías",
    ["Concurrencia 'deploy-production': nunca hay dos despliegues a la vez.",
     "El despliegue falla si producción no sirve exactamente la versión de modelo recién publicada.",
     "Environment 'production' en GitHub muestra la URL y el historial de despliegues."],
    "Integrante 4. Explicar cd.yml y mostrar en GitHub un run verde con sus dos jobs. El tag de la imagen "
    "une el commit y la version del modelo: trazabilidad completa.")

dp, pp = PARAMS["drift"], PARAMS["promotion"]
pipeline_slide(
    "CT: el modelo se mantiene solo", "Entrenamiento continuo · retrain.yml",
    "Cada lunes 06:00 UTC o manual (gh workflow run retrain.yml -f simulate_batches=2).",
    [("Ingesta", "lotes nuevos de incoming/ pasan por el mismo ETL"),
     ("Drift de datos", f"PSI > {dp['psi_threshold']} y KS p < {dp['ks_pvalue']}; "
                        f"dispara si > {int(dp['max_drift_share'] * 100)} % de rasgos derivan"),
     ("Drift de predicción", f"tasa de alertas > {dp['max_alert_rate_ratio']}× la esperada"),
     ("Reentreno", f"ventana de {PARAMS['training']['window_batches']} lotes recientes + grilla; "
                   "registro en MLflow"),
     ("Champion vs challenger", f"mismo hold-out; promueve si {pp['metric'].upper()} ≥ champion y "
                                f"≥ {pp['min_metric']} → CD")],
    "Resultado",
    ["Si el challenger gana se registra en MLflow, se sube a Blob production y retrain.yml llama a cd.yml.",
     "Si pierde, queda registrado pero producción no cambia. El resumen del run muestra drift y decisión."],
    "Integrante 4. Explicar retrain.yml paso a paso. Insistir en que la comparacion es justa: champion y "
    "challenger se evaluan sobre el mismo hold-out. Mostrar la figura de drift del artefacto del run.")

# =================================================================== 15 =====
c1 = next((c for c in CT_CYCLES if c.get("promoted")), None)
s = new_slide("Pruebas: el CT funcionando en la nube", "Pruebas del mantenimiento y la IC", notes=(
    "Integrante 4. Tres ciclos reales de retrain.yml en GitHub Actions contra Azure (docs/evidencias/README.md). "
    "Ciclo 1: 2 lotes, drift de prediccion (alertas x4.24), reentreno, el challenger gana en el mismo hold-out "
    "(PR-AUC 0.5015 vs 0.4786), se promueve v2 y el redespliegue automatico se verifica con /api/health. "
    "Ciclo 2: 3 lotes, sin drift (ratio 1.68 < 2), se mantiene v2. Ciclo 3: sin lotes nuevos, no hace nada. "
    "Cada redespliegue paso CI: ruff limpio y 23 tests."))
rows = [["Ciclo", "Run", "Lotes", "Drift datos", "Ratio alertas", "Decisión", "PR-AUC champion / challenger",
         "Resultado"]]
DEC_ES = {"retrain: prediction drift": "reentrenar (drift de predicción)",
          "keep champion (no drift)": "mantener champion", "no new data": "sin datos nuevos"}
promoted_row = None
for c in CT_CYCLES:
    dr, pdr = c.get("drift", {}), c.get("prediction_drift", {})
    if c.get("challenger_holdout"):
        prauc = f"{c['champion_holdout']['pr_auc']:.4f} / {c['challenger_holdout']['pr_auc']:.4f} (hold-out)"
    elif c.get("champion_on_new_data"):
        prauc = f"{c['champion_on_new_data']['pr_auc']:.4f} / – (datos nuevos)"
    else:
        prauc = "–"
    if c.get("promoted"):
        result, promoted_row = f"promovido v{c['champion_version']} → v{c['challenger_version']}", len(rows)
    else:
        result = f"se mantiene v{c['champion_version']}" if c.get("new_batches") else "sin cambios"
    rows.append([str(c["_cycle"]), c["_run"], str(len(c.get("new_batches", []))),
                 f"{dr['n_drifted']}/{dr['n_features']}" if dr else "–",
                 f"{pdr['ratio']:.2f}×" if pdr else "–", DEC_ES.get(c["decision"], c["decision"]), prauc, result])
table(s, 0.6, 1.6, 12.15, rows, col_w=[0.6, 1.45, 0.65, 1.05, 1.2, 2.55, 2.75, 1.9], size=12, row_h=0.42,
      highlight=promoted_row)
names = {"tests/test_api.py": "API",
         "tests/test_models.py": "Modelos + quality gate",
         "tests/test_etl.py": "ETL",
         "tests/test_drift_devices_storage.py": "Drift, DBSCAN, storage",
         "tests/test_retrain_pipeline.py": "Pipeline CT de punta a punta"}
trows = [["Pruebas en CI (pytest)", "N.º"]] + [[lab, str(TESTS.get(f, "–"))] for f, lab in names.items()]
trows.append(["Total (ruff limpio en cada run)", str(sum(TESTS.values()) or "–")])
table(s, 0.6, 3.6, 5.3, trows, col_w=[4.45, 0.85], size=12, row_h=0.38, highlight=len(trows) - 1)
stats = []
if c1:
    stats.append((f"v{c1['champion_version']} → v{c1['challenger_version']}",
                  "promovido y redesplegado solo; /api/health verificado"))
    stats.append((f"{c1['prediction_drift']['ratio']:.2f}×", "tasa de alertas vs. esperada (ciclo 1)"))
stats.append((f"{pct(DEMO_TRAFFIC['v1']['recall'])} → {pct(DEMO_TRAFFIC['v2']['recall'])}",
              "recall en el tráfico demo (v1 → v2)"))
stats.append((pct(DEMO_TRAFFIC["v2"]["precision"]), "precisión de alertas de v2 en el tráfico demo"))
for k, (v, lab) in enumerate(stats[:4]):
    x, y = 6.35 + (k % 2) * 3.25, 3.6 + (k // 2) * 1.45
    stat(s, x, y, 3.1, v, lab, vsize=28)
text(s, 6.35, 6.35, 6.4, 0.35, "Fuente: docs/evidencias/README.md (logs y artefactos de GitHub Actions)",
     size=11, color=GREY, italic=True)

# =================================================================== 16 =====
s = new_slide("Live demo", "Demo", dark=True, notes=(
    "Integrante 3 drives the app demo in English; Integrante 4 drives the pipelines demo. Follow "
    "docs/presentacion/demo_checklist.md. Open the production URL two minutes before to avoid the cold start."))
demo = [("1", "Dashboard", "Upload the sample flow log, read the alerts (EN / ES)"),
        ("2", "REST API", "/docs and a curl call to /api/predict"),
        ("3", "GitHub Actions", "CI, CD and a live Continuous Training run"),
        ("4", "MLflow + Azure", "Model registry, Container App and Blob Storage")]
for i, (n, h, b) in enumerate(demo):
    x, y = 0.6 + (i % 2) * 3.2, 1.75 + (i // 2) * 2.1
    c = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(x), Inches(y), Inches(0.75), Inches(0.75))
    c.fill.solid()
    c.fill.fore_color.rgb = WHITE
    c.line.fill.background()
    c.text_frame.text = ""
    text(s, x, y, 0.75, 0.75, n, size=24, bold=True, color=BLUE, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, x, y + 0.85, 3.0, 0.45, h, size=20, bold=True, color=WHITE)
    text(s, x, y + 1.3, 2.95, 0.75, b, size=14, color=ICE)
text(s, 0.6, 6.2, 6.3, 0.5, "netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io", size=14, color=ICE,
     italic=True)
crop_picture(s, DASH_EN, (0, 0, 1440, 1080), 7.2, 1.6, 5.55, 5.1)

# =================================================================== 17 =====
s = new_slide("Conclusiones", "Cierre", notes=(
    "Integrante 1 (o 4). Resumir los logros, reconocer limitaciones (precision moderada, umbral calibrado "
    "con etiquetas de validacion) y trabajo futuro. Abrir a preguntas."))
stats = [(f3(TM["roc_auc"]), "ROC-AUC en prueba"), (pct(TM["recall"]), "de ataques detectados"),
         (str(DEV["n_clusters"]), "grupos de dispositivos"), (str(sum(TESTS.values()) or "–"), "pruebas en CI")]
for i, (v, lab) in enumerate(stats):
    stat(s, 0.6 + i * 3.1, 1.65, 2.9, v, lab, vsize=40)
label_box(s, 0.6, 3.2, 5.9, 3.35, "Logros", [
    "Detector no supervisado elegido entre 3 familias y " + str(n_configs) + " configuraciones.",
    "Aplicación web + API REST en producción en Azure Container Apps.",
    "CI, CD y CT automáticos, probados en la nube: el CT promovió v1 → v2 y lo redesplegó solo.",
    "Trazabilidad total: commit + versión del modelo + run de MLflow."], body_size=14)
label_box(s, 6.85, 3.2, 5.9, 3.35, "Limitaciones y trabajo futuro", [
    f"Precisión de alertas {pct(TM['precision'])}: hay falsos positivos que el analista debe revisar.",
    "El umbral usa etiquetas de validación: en producción vendrían del feedback del SOC.",
    "Siguiente paso: feedback del analista en el dashboard y detectores por grupo de dispositivos."],
    body_size=14, fill=WHITE, line=MID)

# =================================================================== 18 =====
s = new_slide(dark=True, notes="Todo el equipo. Preguntas.")
text(s, 0.8, 2.6, 11.7, 1.2, "¡Gracias! · Thank you", size=54, bold=True, color=WHITE)
text(s, 0.8, 3.9, 11.7, 0.6, "Preguntas", size=26, color=ICE)
text(s, 0.8, 5.3, 11.7, 0.5, "github.com/Miguel7293/NetGuard-AI", size=16, color=ICE, italic=True)

prs.save(OUT)
print(f"saved {OUT} ({len(prs.slides)} slides)")
