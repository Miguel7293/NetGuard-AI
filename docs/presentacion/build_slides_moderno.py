"""Genera docs/presentacion/NetGuard_AI_Moderno.pptx a partir de la plantilla del equipo.

Base: docs/presentacion/plantilla_moderno_azul.pptx (10 diapositivas exportadas de Canva, 20 x 11.25 in).
Cada diapositiva nueva CLONA una diapositiva de la plantilla (XML + relaciones de imagenes, fondo
incluido), conserva sus formas decorativas (rombos, marco azul, fotos) y reemplaza los textos de
ejemplo; luego agrega tablas, diagramas y figuras con los mismos colores y tipografias. Al final se
eliminan las 10 diapositivas originales de la plantilla.

Numeros: reports/training_report.json, reports/experiments/data_size.csv, docs/evidencias/ (artefactos
de los runs de CT) y docs/informe/informe.tex (cifras del dataset).

Uso (desde la raiz del repo):
    .venv/Scripts/python docs/presentacion/build_slides_moderno.py
"""

from __future__ import annotations

import copy
import csv
import io
import json
import subprocess
import sys
from pathlib import Path

import yaml
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATE = HERE / "plantilla_moderno_azul.pptx"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "NetGuard_AI_Moderno.pptx"
FIGDIR = HERE / "figuras"
FIG = ROOT / "reports" / "figures"
INF_FIG = ROOT / "docs" / "informe" / "figuras"

# ------------------------------------------------------------------ data ----
REPORT = json.loads((ROOT / "reports" / "training_report.json").read_text(encoding="utf-8"))
PARAMS = yaml.safe_load((ROOT / "params.yaml").read_text(encoding="utf-8"))
with open(ROOT / "reports" / "experiments" / "data_size.csv", encoding="utf-8") as fh:
    DATA_SIZE = list(csv.DictReader(fh))
with open(ROOT / "reports" / "leaderboard.csv", encoding="utf-8") as fh:
    LEADERBOARD = list(csv.DictReader(fh))

EVID = ROOT / "docs" / "evidencias"
CT_CYCLES = []
for rep in sorted(EVID.glob("run_*/retrain-reports-*/retrain_report.json"),
                  key=lambda q: int(q.parent.name.rsplit("-", 1)[1])):
    d = json.loads(rep.read_text(encoding="utf-8"))
    d["_run"] = rep.parts[-3].removeprefix("run_")
    d["_cycle"] = int(rep.parent.name.rsplit("-", 1)[1])
    CT_CYCLES.append(d)

# Cifras del dataset completo: docs/informe/informe.tex (seccion Dataset), verificadas contra
# data/raw/UNSW_Flow.parquet: 2 059 415 flujos, 4.84 % ataques; 22-01-2015: 989 267 (1.44 %);
# 18-02-2015: 1 036 218 (8.24 %).
DATASET = {"flows": 2_059_415, "attack_share": 0.0484, "families": 9, "attributes": 49,
           "base_day": ("22-01-2015", 989_267, 0.0144), "prod_day": ("18-02-2015", 1_036_218, 0.0824)}
# Recall / precision en el trafico demo, leidos de las capturas del dashboard (v1: dashboard_en.png,
# v2: docs/informe/figuras/dashboard.png).
DEMO_TRAFFIC = {"v1": {"recall": 0.772}, "v2": {"recall": 0.899, "precision": 0.589}}

TM, VM = REPORT["test_metrics"], REPORT["valid_metrics"]
FT, FP, DEV = REPORT["family_test"], REPORT["family_params"], REPORT["devices"]
N_CONFIGS = len(LEADERBOARD)
N_BY_FAMILY = {f: sum(r["model_type"] == f for r in LEADERBOARD) for f in ("isolation_forest", "lof", "autoencoder")}
APP_URL = "https://netguard-ai.nicesand-c2521188.eastus2.azurecontainerapps.io"
REPO_URL = "github.com/Miguel7293/NetGuard-AI"


def n_tests() -> int:
    try:
        out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=ROOT,
                             capture_output=True, text=True, timeout=120).stdout
        return sum(1 for line in out.splitlines() if "::" in line)
    except Exception:
        return 23


N_TESTS = n_tests()


def es(x: float, nd: int = 3) -> str:
    """Numero con coma decimal (estilo de la presentacion en espanol)."""
    return f"{x:.{nd}f}".replace(".", ",")


def pct(x: float, nd: int = 1) -> str:
    return f"{100 * x:.{nd}f}".replace(".", ",") + " %"


def size_row(model: str, rows: int) -> dict:
    return next(r for r in DATA_SIZE if r["model_type"] == model and int(r["train_rows"]) == rows)


# ---------------------------------------------------------------- style ----
NAVY = RGBColor(0x00, 0x00, 0x66)
LIGHT = RGBColor(0x66, 0x99, 0xFF)
MID = RGBColor(0x33, 0x66, 0x99)
PALE = RGBColor(0xE6, 0xEE, 0xFF)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREY = RGBColor(0x4A, 0x4A, 0x6A)
F_REG, F_BOLD = "Garet", "Garet Bold"
A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"


# ------------------------------------------------------------ template ops ----
prs = Presentation(TEMPLATE)
TPL = list(prs.slides)
N_TPL = len(TPL)


def clone(tidx: int):
    """Duplica la diapositiva tidx (1-based) de la plantilla al final de la presentacion."""
    src = TPL[tidx - 1]
    dst = prs.slides.add_slide(src.slide_layout)
    for sh in list(dst.shapes):
        sh._element.getparent().remove(sh._element)
    bg = src._element.cSld.find(qn("p:bg"))
    if bg is not None:
        dst._element.cSld.insert(0, copy.deepcopy(bg))
    rid_map = {}
    for rid, rel in src.part.rels.items():
        if rel.reltype.endswith(("/slideLayout", "/notesSlide")):
            continue
        if rel.is_external:
            rid_map[rid] = dst.part.relate_to(rel.target_ref, rel.reltype, is_external=True)
        else:
            rid_map[rid] = dst.part.relate_to(rel.target_part, rel.reltype)
    tree = dst.shapes._spTree
    for el in src.shapes._spTree.iterchildren():
        if el.tag in (qn("p:nvGrpSpPr"), qn("p:grpSpPr")):
            continue
        new = copy.deepcopy(el)
        for node in new.iter():
            for attr in list(node.attrib):
                if attr.startswith(f"{{{R_NS}}}") and node.attrib[attr] in rid_map:
                    node.attrib[attr] = rid_map[node.attrib[attr]]
        tree.append(new)
    return dst


def shape(slide, name):
    for sh in slide.shapes:
        if sh.name == name:
            return sh
    raise KeyError(name)


def delete(slide, *names):
    for n in names:
        el = shape(slide, n)._element
        el.getparent().remove(el)


def set_text(sh, paras, size=None, color=None, bold=None, align=None, line=None, bullet=False, space=None):
    """Reemplaza el texto de un cuadro de la plantilla conservando el formato de su primera linea.

    paras: str (lineas separadas por \\n) o lista de str / (str, dict) con overrides por parrafo.
    """
    tf = sh.text_frame
    txBody = tf._txBody
    ps = txBody.findall(qn("a:p"))
    p0 = next((p for p in ps if p.find(qn("a:r")) is not None), ps[0])
    r0 = p0.find(qn("a:r"))
    for p in ps:
        txBody.remove(p)
    if isinstance(paras, str):
        paras = paras.split("\n")
    for item in paras:
        txt, o = (item, {}) if isinstance(item, str) else item
        p = copy.deepcopy(p0)
        for r in p.findall(qn("a:r")) + p.findall(qn("a:br")):
            p.remove(r)
        end = p.find(qn("a:endParaRPr"))
        r = copy.deepcopy(r0)
        r.find(qn("a:t")).text = txt
        if end is not None:
            end.addprevious(r)
        else:
            p.append(r)
        txBody.append(p)
        para = tf.paragraphs[-1]
        run = para.runs[0]
        sz = o.get("size", size)
        if sz:
            run.font.size = Pt(sz)
        c = o.get("color", color)
        if c is not None:
            run.font.color.rgb = c
        b = o.get("bold", bold)
        if b is not None:
            run.font.bold = b
            face = F_BOLD if b else F_REG
            rpr = run._r.get_or_add_rPr()
            for tag in ("a:latin", "a:ea", "a:cs", "a:sym"):
                el = rpr.find(qn(tag))
                if el is not None:
                    el.set("typeface", face)
        a = o.get("align", align)
        if a is not None:
            para.alignment = a
        pPr = p.find(qn("a:pPr"))
        lnSpc = pPr.find(qn("a:lnSpc")) if pPr is not None else None
        if lnSpc is not None and (sz or line):
            lnSpc.clear()
            pct_el = lnSpc.makeelement(qn("a:spcPct"), {"val": str(int((line or 1.0) * 100000))})
            lnSpc.append(pct_el)
        if o.get("bullet", bullet):
            _bullet(para)
        sp = o.get("space", space)
        if sp is not None:
            para.space_after = Pt(sp)
    return sh


def _bullet(para, char="•"):
    pPr = para._p.get_or_add_pPr()
    pPr.set("marL", str(Emu(Inches(0.35))))
    pPr.set("indent", str(-Emu(Inches(0.35))))
    for tag in ("a:buNone", "a:buAutoNum", "a:buChar"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    bu = pPr.makeelement(qn("a:buChar"), {"char": char})
    pPr.append(bu)


def geom(sh, x=None, y=None, w=None, h=None):
    if x is not None:
        sh.left = Inches(x)
    if y is not None:
        sh.top = Inches(y)
    if w is not None:
        sh.width = Inches(w)
    if h is not None:
        sh.height = Inches(h)
    return sh


def no_autofit(sh):
    bp = sh.text_frame._txBody.find(qn("a:bodyPr"))
    for tag in ("a:spAutoFit", "a:normAutofit", "a:noAutofit"):
        for el in bp.findall(qn(tag)):
            bp.remove(el)


# ------------------------------------------------------------- new shapes ----
def text(slide, x, y, w, h, paras, size=20, color=NAVY, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, bullet=False, space=6, line=1.0):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, Inches(0.04))
    if isinstance(paras, str):
        paras = paras.split("\n")
    for i, item in enumerate(paras):
        txt, o = (item, {}) if isinstance(item, str) else item
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = o.get("align", align)
        p.space_after = Pt(o.get("space", space))
        p.line_spacing = o.get("line", line)
        r = p.add_run()
        r.text = txt
        f = r.font
        b = o.get("bold", bold)
        f.bold = b
        f.name = F_BOLD if b else F_REG
        f.size = Pt(o.get("size", size))
        f.italic = o.get("italic", False)
        f.color.rgb = o.get("color", color)
        if o.get("bullet", bullet):
            _bullet(p)
    return tb


def rect(slide, x, y, w, h, fill=NAVY, line=None, shape_type=MSO_SHAPE.RECTANGLE):
    s = slide.shapes.add_shape(shape_type, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(2)
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def card(slide, x, y, w, h, title, body, fill=NAVY, title_size=22, body_size=17, align=PP_ALIGN.CENTER,
         line=None):
    rect(slide, x, y, w, h, fill=fill, line=line)
    fg = WHITE if fill in (NAVY, MID) else NAVY
    paras = [(title, {"bold": True, "size": title_size, "space": 6})]
    for b in body if isinstance(body, list) else [body]:
        paras.append((b, {"size": body_size, "space": 3}))
    text(slide, x + 0.18, y + 0.12, w - 0.36, h - 0.24, paras, color=fg, align=align, anchor=MSO_ANCHOR.MIDDLE)


def arrow(slide, x1, y1, x2, y2, color=LIGHT, width=3.0):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    ln.append(ln.makeelement(qn("a:tailEnd"), {"type": "triangle", "w": "med", "len": "med"}))
    return c


def picture(slide, path, x, y, max_w, max_h, crop=None, border=False, valign="top"):
    im = Image.open(path).convert("RGB")
    if crop:
        im = im.crop(crop)
    buf = io.BytesIO()
    im.save(buf, format="PNG")
    buf.seek(0)
    iw, ih = im.size
    sc = min(max_w / iw, max_h / ih)
    w, h = iw * sc, ih * sc
    top = y if valign == "top" else y + (max_h - h) / 2
    pic = slide.shapes.add_picture(buf, Inches(x + (max_w - w) / 2), Inches(top), Inches(w), Inches(h))
    if border:
        pic.line.color.rgb = NAVY
        pic.line.width = Pt(1.5)
    return pic


def _border(tcPr, tag, w_emu, color="000066"):
    ln = tcPr.makeelement(qn(tag), {"w": str(w_emu), "cap": "flat", "cmpd": "sng", "algn": "ctr"})
    if w_emu:
        sf = ln.makeelement(qn("a:solidFill"), {})
        sf.append(sf.makeelement(qn("a:srgbClr"), {"val": color}))
        ln.append(sf)
    else:
        ln.append(ln.makeelement(qn("a:noFill"), {}))
    tcPr.append(ln)


def table(slide, x, y, col_w, rows, size=17, head_size=18, row_h=0.7, highlight=None, first_bold=True):
    """Tabla con el estilo de la plantilla: sin relleno, lineas horizontales azul marino."""
    nr, nc = len(rows), len(rows[0])
    gf = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(sum(col_w)), Inches(row_h * nr))
    tbl = gf.table
    tblPr = tbl._tbl.tblPr
    for a in ("firstRow", "bandRow"):
        tblPr.set(a, "0")
    style = tblPr.find(qn("a:tableStyleId"))
    if style is not None:
        tblPr.remove(style)
    for i, w in enumerate(col_w):
        tbl.columns[i].width = Inches(w)
    for r, row in enumerate(rows):
        tbl.rows[r].height = Inches(row_h)
        for c, val in enumerate(row):
            cell = tbl.cell(r, c)
            cell.margin_left = cell.margin_right = Inches(0.12)
            cell.margin_top = cell.margin_bottom = Inches(0.06)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            hl = highlight is not None and r == highlight
            if r == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = NAVY
            elif hl:
                cell.fill.solid()
                cell.fill.fore_color.rgb = PALE
            else:
                cell.fill.background()
            tcPr = cell._tc.get_or_add_tcPr()
            for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
                for el in tcPr.findall(qn(tag)):
                    tcPr.remove(el)
            _border(tcPr, "a:lnL", 0)
            _border(tcPr, "a:lnR", 0)
            _border(tcPr, "a:lnT", 0)
            _border(tcPr, "a:lnB", 28575)
            # the fill must come after borders in tcPr
            for fill_tag in ("a:solidFill", "a:noFill"):
                for el in tcPr.findall(qn(fill_tag)):
                    tcPr.remove(el)
                    tcPr.append(el)
            p = cell.text_frame.paragraphs[0]
            p.text = ""
            run = p.add_run()
            run.text = str(val)
            bold = r == 0 or hl or (first_bold and c == 0)
            run.font.bold = bold
            run.font.name = F_BOLD if bold else F_REG
            run.font.size = Pt(head_size if r == 0 else size)
            run.font.color.rgb = WHITE if r == 0 else NAVY
    return tbl


def title(slide, name, txt, size=None, w=None, x=None, y=None, align=None):
    sh = shape(slide, name)
    set_text(sh, txt, size=size, align=align)
    geom(sh, x=x, w=w, y=y)
    return sh


TEAM = ["Miguel Ángel Llusca Surco", "Cristian Junior Cunurana Calderón", "María Vanesa Yucra Mendoza",
        "Cyntia Mariela Huanca Chahuara"]
FIRST = ["Miguel Ángel", "Cristian", "María Vanesa", "Cyntia"]
TEACHER = "Mayenka Fernández Chambi"
COURSE = "Aprendizaje de Máquina"


def notes(slide, txt):
    txt = txt.replace("[nombres]", ", ".join(TEAM[:3]) + " y " + TEAM[3])
    for i in range(4, 0, -1):
        txt = txt.replace(f"[Integrante {i}]", FIRST[i - 1]).replace(f"Integrante {i}", TEAM[i - 1])
    slide.notes_slide.notes_text_frame.text = txt


# ------------------------------------------------------------ figures ----
def make_norm_figure() -> Path:
    """Histograma de sbytes antes y despues de log1p + z-score (solo datos de entrenamiento)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import numpy as np
    import pandas as pd

    src = ROOT / "data" / "processed" / "reference_train.parquet"
    if not src.exists():
        src = ROOT / "storage_local" / "netguard-data" / "reference" / "reference_train.parquet"
    x = pd.read_parquet(src, columns=["sbytes"])["sbytes"].clip(lower=0).to_numpy(float)
    z = np.log1p(x)
    z = (z - z.mean()) / z.std()
    FIGDIR.mkdir(exist_ok=True)
    out = FIGDIR / "sbytes_normalizacion.png"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 13})
    fig, axes = plt.subplots(2, 1, figsize=(6.2, 5.2), dpi=160)
    axes[0].hist(x, bins=80, color="#000066")
    axes[0].set_title("sbytes original: cola muy larga", fontsize=14, color="#000066", fontweight="bold")
    axes[0].set_xlabel("bytes enviados")
    axes[1].hist(z, bins=60, color="#6699FF")
    axes[1].set_title("log1p + z-score: escala comparable", fontsize=14, color="#000066", fontweight="bold")
    axes[1].set_xlabel("valor estandarizado")
    for ax in axes:
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_ylabel("flujos")
        ax.tick_params(colors="#333355")
    fig.tight_layout()
    fig.savefig(out, facecolor="white")
    plt.close(fig)
    return out


NORM_FIG = make_norm_figure()

# =============================================================== slides ====
# 1 · Portada --------------------------------------------------------------
s = clone(1)
geom(shape(s, "Group 7"), w=6.3)
set_text(geom(shape(s, "TextBox 27"), w=6.3), "APRENDIZAJE DE MÁQUINA", size=28)
set_text(geom(shape(s, "TextBox 5"), y=3.75), "NetGuard AI", bold=True)
set_text(geom(shape(s, "TextBox 6"), y=5.55, w=11.2), "Detección inteligente de anomalías\nen redes informáticas",
         size=44, bold=False, line=1.05)
set_text(geom(shape(s, "TextBox 28"), y=7.75, w=11.3),
         [(f"Proyecto de la Segunda Unidad · {COURSE}", {"bold": True}),
          f"Docente: {TEACHER}",
          f"{TEAM[0]} · {TEAM[1]}", f"{TEAM[2]} · {TEAM[3]}"],
         size=20, line=1.15)
notes(s, "Integrante 1. Buenos dias. Somos [nombres] y presentamos NetGuard AI: un sistema que detecta trafico de "
         "red anomalo sin necesitar etiquetas y que se mantiene solo en produccion gracias a MLOps en Microsoft "
         "Azure. Vamos a contar como enfocamos el proyecto, como preparamos los datos, por que elegimos los "
         "modelos, como aplicamos MLOps y DevOps, y al final usaremos la aplicacion en vivo.")

# 2 · Enfoque del proyecto ----------------------------------------------------
s = clone(2)
title(s, "TextBox 11", "Enfoque del proyecto", size=72)
cards2 = [("TextBox 14", "TextBox 12", "Problema",
           "Detectar tráfico anómalo (posibles ataques) entre millones de flujos de red, sin depender de firmas."),
          ("TextBox 15", "TextBox 13", "Enfoque",
           "Aprendizaje NO supervisado: aprender lo normal y alertar lo raro. Sirve para ataques nuevos sin etiqueta."),
          ("TextBox 20", "TextBox 19", "Producto",
           "Aplicación web + API en producción en Azure, mantenida con MLOps: CI/CD, drift y reentrenamiento.")]
for g in ("Group 5", "Group 8", "Group 16"):
    geom(shape(s, g), y=4.5, h=3.7)
for head, body, t, b in cards2:
    set_text(geom(shape(s, head), y=4.85), t, size=34)
    set_text(geom(shape(s, body), y=5.75, h=2.7), b, size=23, line=1.15)
notes(s, "Integrante 1. Como enfocamos el proyecto. El problema: en una red hay millones de flujos y los ataques "
         "nuevos no tienen firma ni etiqueta. Nuestro enfoque: aprendizaje no supervisado; el modelo aprende como "
         "es el trafico normal y alerta lo que se desvia. Y el producto no es un notebook: es una aplicacion en "
         "produccion en Azure que se mantiene sola con CI/CD, deteccion de drift y reentrenamiento continuo.")

# 3 · Problemas -----------------------------------------------------------------
s = clone(6)
title(s, "TextBox 12", "Problemas", size=80)
delete(s, "Freeform 8", "Freeform 9", "Freeform 10", "Freeform 11")
geom(shape(s, "Group 5"), y=4.0, h=6.0)
cols = [("TextBox 13", 1.83, "01", "Volumen", "Millones de flujos por día: imposible revisarlos a mano."),
        ("TextBox 14", 6.33, "02", "Sin etiquetas", "Los ataques nuevos (zero-day) no tienen etiqueta ni firma."),
        ("TextBox 15", 10.83, "03", "Drift", "La red cambia y un modelo estático se degrada con el tiempo."),
        ("TextBox 16", 15.33, "04", "Operación",
         "El modelo debe versionarse, probarse, desplegarse y mantenerse como software.")]
for name, x, num, head, body in cols:
    fg = WHITE if num == "03" else NAVY
    text(s, x - 0.3, 4.35, 3.45, 1.0, num, size=54, bold=True, color=fg if num == "03" else LIGHT,
         align=PP_ALIGN.CENTER)
    text(s, x - 0.3, 5.45, 3.45, 0.7, head, size=28, bold=True, color=fg, align=PP_ALIGN.CENTER)
    set_text(geom(shape(s, name), x=x - 0.2, y=6.35, w=3.25), body, size=21, line=1.15)
notes(s, "Integrante 1. Cuatro problemas. Uno: el volumen, nadie revisa millones de flujos a mano. Dos: los ataques "
         "nuevos no tienen etiqueta, asi que un clasificador supervisado no los conoce. Tres: drift, el trafico "
         "cambia y un modelo entrenado una vez se degrada. Cuatro: operar el modelo como software, con versiones, "
         "pruebas, despliegue y mantenimiento. Cada problema tiene una respuesta en el proyecto.")

# 4 · Metodologia CRISP-ML(Q) ---------------------------------------------------------
s = clone(8)
title(s, "TextBox 30", "Metodología: CRISP-ML(Q)", size=66)
delete(s, "Table 5", *[f"Group {i}" for i in (6, 9, 12, 15, 18, 21, 24, 27)])
rows = [["Fase", "Qué hicimos", "Artefacto en el repo"],
        ["1 · Negocio y datos", "IDS no supervisado sobre UNSW-NB15; éxito = PR-AUC", "README.md, params.yaml"],
        ["2 · Preparación de datos", "validación, limpieza, rasgos, partición temporal", "etl.py, prepare_data.py"],
        ["3 · Modelado", f"3 familias, grid search ({N_CONFIGS} configs) + DBSCAN", "models.py, training.py, devices.py"],
        ["4 · Evaluación", "PR-AUC en test, recall por ataque, compuerta de calidad", "test_models.py, reports/"],
        ["5 · Despliegue", "FastAPI + Docker en Azure Container Apps", "app/, Dockerfile, cd.yml"],
        ["6 · Monitoreo y mantenimiento", "drift PSI/KS + tasa de alertas, champion/challenger", "drift.py, retrain.yml"]]
table(s, 1.6, 3.45, [4.6, 7.2, 5.0], rows, size=18, head_size=19, row_h=0.72)
text(s, 1.6, 8.75, 16.8, 1.3, [
    ("CRISP-ML(Q) (Studer et al., 2021) extiende CRISP-DM con aseguramiento de calidad en cada fase y una "
     "fase final de monitoreo y mantenimiento.", {"size": 19}),
    ("La automatización (CI/CD + entrenamiento continuo) corresponde al nivel 2 de madurez MLOps de Google.",
     {"size": 19, "bold": True})], space=4)
notes(s, "Integrante 1. No improvisamos el proceso: seguimos CRISP-ML(Q), de Studer y colegas, 2021, que extiende "
         "CRISP-DM con aseguramiento de calidad y agrega la fase de monitoreo y mantenimiento. La tabla muestra, "
         "fase por fase, que hicimos y en que archivo del repositorio esta. La automatizacion que construimos, "
         "CI/CD mas entrenamiento continuo, corresponde al nivel 2 de madurez MLOps descrito por Google. "
         "Le paso la palabra a [Integrante 2] para los datos.")

# 5 · Dataset -------------------------------------------------------------------------
s = clone(5)
title(s, "TextBox 8", "Dataset: UNSW-NB15", size=72)
figs5 = [("TextBox 11", "TextBox 9", f"{DATASET['flows'] / 1e6:.2f}".replace(".", ",") + " M",
          "flujos de red reales (UNSW Canberra, 2015)"),
         ("TextBox 12", "TextBox 10", pct(DATASET["attack_share"]), "son ataques: clases muy desbalanceadas"),
         ("TextBox 14", "TextBox 13", str(DATASET["families"]),
          "familias de ataque: DoS, exploits, reconocimiento, backdoor…")]
for big, small, v, lab in figs5:
    set_text(shape(s, big), v, size=60)
    set_text(geom(shape(s, small), y=6.75, h=1.8), lab, size=22, line=1.15)
text(s, 1.7, 9.3, 16.6, 0.9, [(
    f"{DATASET['attributes']} atributos por flujo extraídos con Argus y Bro/Zeek. Las etiquetas existen, "
    "pero solo las usamos para evaluar.", {"size": 21, "align": PP_ALIGN.CENTER})])
notes(s, "Integrante 2. Usamos UNSW-NB15, del Australian Centre for Cyber Security de UNSW Canberra, 2015: "
         "2,06 millones de flujos reales con 49 atributos extraidos con Argus y Bro/Zeek. Solo el 4,8 % son ataques, "
         "de nueve familias: DoS, exploits, reconocimiento, backdoor, entre otras. Es un problema muy "
         "desbalanceado. El dataset trae etiquetas, pero nosotros solo las usamos para evaluar, nunca para entrenar.")

# 6 · Particion temporal ------------------------------------------------------------------
s = clone(4)
title(s, "TextBox 5", "Partición temporal", size=64, w=10.2)
set_text(geom(shape(s, "TextBox 7"), w=10.2, y=3.35, h=1.2),
         "Entrenamos con el pasado y simulamos el futuro: se evalúa como en producción y se evita la fuga "
         "temporal de información.", size=21, line=1.15)
delete(s, "TextBox 6", "TextBox 8")
bd, pdy = DATASET["base_day"], DATASET["prod_day"]
sp = json.loads((ROOT / "data" / "processed" / "prepare_summary.json").read_text(encoding="utf-8"))["splits"] \
    if (ROOT / "data" / "processed" / "prepare_summary.json").exists() else None
rows6 = [[(f"{bd[0]} · línea base", [f"{bd[1]:,}".replace(",", " ") + " flujos", f"{pct(bd[2])} ataques"]),
          ("Muestra", [f"{PARAMS['data']['reference_rows']:,}".replace(",", " ") + " flujos"]),
          ("Train / valid / test", ["72k / 24k / 24k" if sp is None else
                                    " / ".join(f"{sp[k]['rows'] // 1000}k" for k in ("train", "valid", "test"))])],
         [(f"{pdy[0]} · producción", [f"{pdy[1]:,}".replace(",", " ") + " flujos", f"{pct(pdy[2])} ataques"]),
          ("13 lotes horarios", [f"de {PARAMS['data']['batch_rows']:,}".replace(",", " ") + " flujos"]),
          ("Simulan producción", ["llegan a incoming/ y alimentan el CT"])]]
for ri, row in enumerate(rows6):
    y = 4.75 + ri * 2.05
    for ci, (h, b) in enumerate(row):
        x = 1.12 + ci * 3.5
        card(s, x, y, 3.05, 1.7, h, b, fill=NAVY if ci == 0 else (MID if ri == 1 else LIGHT),
             title_size=19, body_size=17)
        if ci < 2:
            arrow(s, x + 3.08, y + 0.85, x + 3.47, y + 0.85, color=NAVY)
rect(s, 1.12, 8.95, 10.1, 1.25, fill=PALE)
text(s, 1.3, 9.0, 9.8, 1.15, [("Las etiquetas NUNCA se usan para entrenar: solo para evaluar y calibrar el "
                               "umbral, como el feedback de un analista.", {"size": 20, "bold": True})],
     anchor=MSO_ANCHOR.MIDDLE)
notes(s, "Integrante 2. La particion es temporal. Del 22 de enero de 2015, el dia base, con 1,4 % de ataques, "
         "tomamos una muestra de 120 mil flujos: 72 mil para entrenar, 24 mil para validar y 24 mil para la prueba "
         "final. El 18 de febrero, con 8,2 % de ataques, lo partimos en 13 lotes horarios de 15 mil flujos que "
         "simulan los logs que llegan a produccion. Asi evaluamos como en la vida real y evitamos fuga temporal. "
         "Y repito: las etiquetas nunca se usan para entrenar.")

# 7 · Preparacion y normalizacion ------------------------------------------------------------
s = clone(2)
title(s, "TextBox 11", "Preparación y normalización", size=52)
delete(s, "Group 5", "Group 8", "Group 16", "TextBox 12", "TextBox 13", "TextBox 14", "TextBox 15",
       "TextBox 19", "TextBox 20")
steps7 = [("1 · Validación", "esquema mínimo, tipos, inválidos y duplicados"),
          ("2 · Ingeniería", "razones bytes/paquetes, bytes por paquete, clase de puerto"),
          ("3 · Sin fuga", "fuera sttl, dttl, ct_state_ttl, stcpb/dtcpb, IP y puertos crudos"),
          ("4 · log1p", "comprime las colas largas de bytes, paquetes y cargas"),
          ("5 · z-score", "misma escala: LOF, DBSCAN y AE usan distancias"),
          ("6 · One-hot", "categorías fijas: protocolo, estado, servicio, puerto")]
for i, (h, b) in enumerate(steps7):
    r, c = divmod(i, 3)
    x, y = 2.25 + c * 3.65, 3.55 + r * 2.2
    card(s, x, y, 3.3, 1.9, h, b, fill=NAVY if i in (2, 3, 4) else MID, title_size=20, body_size=16)
    if c < 2:
        arrow(s, x + 3.32, y + 0.95, x + 3.63, y + 0.95, color=NAVY)
picture(s, NORM_FIG, 13.35, 3.4, 5.2, 4.45)
rect(s, 2.25, 8.15, 16.3, 2.15, fill=PALE)
text(s, 2.45, 8.22, 15.9, 2.0, [
    ("No es una metodología propia: es la fase de preparación de CRISP-ML(Q) con técnicas estándar justificadas "
     "por la distribución de los datos.", {"size": 19}),
    ("El ColumnTransformer va DENTRO del modelo y se ajusta solo con train: sin fuga y sin training-serving "
     "skew. Total: 37 numéricas + 4 categóricas.", {"size": 19, "bold": True})], anchor=MSO_ANCHOR.MIDDLE, space=6)
notes(s, "Integrante 2. La preparacion tiene seis pasos. Validamos el esquema y quitamos invalidos y duplicados. "
         "Creamos rasgos: razones de bytes y paquetes, bytes por paquete y clase del puerto destino. Excluimos a "
         "proposito sttl, dttl y ct_state_ttl, artefactos del laboratorio que revelan la etiqueta, los numeros de "
         "secuencia TCP aleatorios y las IP y puertos crudos. Luego log1p, porque bytes y paquetes tienen colas "
         "larguisimas, como muestra el grafico de sbytes; despues z-score, porque LOF, DBSCAN y el autoencoder "
         "usan distancias; y one-hot con categorias fijas. No es una metodologia propia: es la fase de preparacion "
         "de CRISP-ML(Q) con tecnicas estandar. Y el ColumnTransformer va dentro del modelo, se ajusta solo con "
         "train, asi no hay fuga ni diferencia entre entrenamiento y servicio. En total 37 variables numericas y "
         "4 categoricas.")

# 8 · Por que estos modelos ---------------------------------------------------------------------
s = clone(8)
title(s, "TextBox 30", "¿Por qué estos modelos?", size=66)
delete(s, "Table 5", *[f"Group {i}" for i in (6, 9, 12, 15, 18, 21, 24, 27)])
rows = [["Modelo", "Idea", "Ventaja", "Riesgo"],
        ["Isolation Forest\n(Liu et al., 2008)", "aísla puntos con cortes aleatorios: lo raro se aísla rápido",
         "lineal en datos, no usa distancias, pocos hiperparámetros", "ataques masivos y repetitivos parecen normales"],
        ["LOF\n(Breunig et al., 2000)", "compara la densidad local con la de sus k vecinos",
         "detecta anomalías locales", "costoso en memoria; los ataques densos no destacan"],
        ["Autoencoder", "reconstruye el flujo: error alto = anomalía", "capta relaciones no lineales",
         "más lento; puede aprender a reconstruir ataques"],
        ["DBSCAN\n(Ester et al., 1996)", "agrupa dispositivos por densidad",
         "no fija k; marca ruido = dispositivos atípicos", "sensible a eps y min_samples"]]
table(s, 1.3, 3.45, [3.9, 4.6, 4.5, 4.4], rows, size=19, head_size=20, row_h=1.3)
notes(s, "Integrante 2. Por que estos modelos. Isolation Forest, de Liu 2008, aisla puntos con cortes aleatorios: "
         "lo raro se aisla en pocos cortes; es lineal en el numero de datos y no depende de distancias. LOF, de "
         "Breunig 2000, compara la densidad local de un flujo con la de sus vecinos. El autoencoder reconstruye el "
         "flujo y usa el error como puntaje; capta relaciones no lineales. Y para los dispositivos, DBSCAN, de "
         "Ester 1996, agrupa sin fijar el numero de grupos y marca como ruido a los dispositivos atipicos. Cada uno "
         "tiene un riesgo, que verificamos en los resultados.")

# 9 · Entrenamiento --------------------------------------------------------------------------------
s = clone(5)
title(s, "TextBox 8", "Entrenamiento", size=72)
prev = TM["anomaly_share"]
fig9 = [("TextBox 11", "TextBox 9", str(N_CONFIGS),
         f"configuraciones en grid search: IF {N_BY_FAMILY['isolation_forest']} · LOF {N_BY_FAMILY['lof']} · "
         f"AE {N_BY_FAMILY['autoencoder']}"),
        ("TextBox 12", "TextBox 10", "PR-AUC", f"métrica de selección: con {pct(prev)} de ataques el ROC-AUC engaña"),
        ("TextBox 14", "TextBox 13", "F1", "umbral calibrado en validación; riesgo normalizado: 1,0 = umbral")]
for big, small, v, lab in fig9:
    set_text(shape(s, big), v, size=56)
    set_text(geom(shape(s, small), y=6.75, h=1.9), lab, size=21, line=1.15)
p = FP["isolation_forest"]
text(s, 1.7, 9.2, 16.6, 1.1, [
    (f"Óptimo: Isolation Forest con n_estimators {p['n_estimators']}, max_samples {p['max_samples']} y "
     f"max_features {str(p['max_features']).replace('.', ',')}", {"size": 21, "bold": True, "align": PP_ALIGN.CENTER}),
    (f"DBSCAN: eps {str(DEV['eps']).replace('.', ',')} y min_samples {DEV['min_samples']}, elegidos por silhouette",
     {"size": 20, "align": PP_ALIGN.CENTER})], space=3)
notes(s, f"Integrante 2. Entrenamos con grid search: {N_CONFIGS} configuraciones, 8 de Isolation Forest, 2 de LOF y 4 "
         "del autoencoder, mas eps y min_samples de DBSCAN elegidos por silhouette. Elegimos con PR-AUC en "
         "validacion porque con 1,6 % de ataques el ROC-AUC y la exactitud enganan. El umbral se calibra "
         "maximizando F1 en validacion, simulando el feedback del analista, y normalizamos el puntaje a un riesgo "
         "donde 1,0 es el umbral. Gano Isolation Forest con 200 arboles, max_samples 256 y max_features 0,6.")

# 10 · Resultados -----------------------------------------------------------------------------------
s = clone(3)
title(s, "TextBox 15", "Resultados en prueba", size=72)
delete(s, "Picture 5", "Picture 6", "Group 7", "Group 10", "Freeform 13", "Freeform 14", "TextBox 16",
       "TextBox 17", "Group 24")
picture(s, FIG / "model_comparison.png", 1.3, 3.55, 9.7, 5.6, border=True)
ratio = TM["pr_auc"] / TM["anomaly_share"]
stats10 = [(es(TM["roc_auc"]), "ROC-AUC"), (es(TM["pr_auc"]), f"PR-AUC: {es(ratio, 1)} × el azar"),
           (pct(TM["recall"]), "recall de ataques"), (pct(TM["precision"]), "precisión de alertas"),
           (pct(REPORT["recall_by_attack"]["normal"]), "falsas alarmas sobre normal"),
           (f"{REPORT['fit_seconds']} s".replace(".", ","), f"ajuste con {REPORT['train_rows'] // 1000}k flujos")]
for i, (v, lab) in enumerate(stats10):
    c, r = i % 2, i // 2
    x, y = 11.55 + c * 3.1, 3.5 + r * 1.95
    text(s, x, y, 3.0, 0.85, v, size=40, bold=True)
    text(s, x, y + 0.85, 3.0, 0.9, lab, size=18, color=GREY)
text(s, 1.3, 9.4, 15.5, 0.8, f"Isolation Forest (test, {TM['rows']:,} flujos no vistos). Autoencoder: PR-AUC "
     f"{es(FT['autoencoder']['pr_auc'])} · LOF: {es(FT['lof']['pr_auc'])}".replace(",000", " 000"),
     size=19, color=GREY)
notes(s, f"Integrante 2. En el conjunto de prueba, que el modelo nunca vio: ROC-AUC {es(TM['roc_auc'])} y PR-AUC "
         f"{es(TM['pr_auc'])}, unas {es(ratio, 1)} veces el azar, que es la tasa de ataques. Detectamos el "
         f"{pct(TM['recall'])} de los ataques y el {pct(TM['precision'])} de las alertas son ataques reales, con "
         f"solo {pct(REPORT['recall_by_attack']['normal'])} de falsas alarmas sobre trafico normal. El autoencoder "
         f"queda segundo con PR-AUC {es(FT['autoencoder']['pr_auc'])} y LOF casi en el azar, "
         f"{es(FT['lof']['pr_auc'])}. Ademas entrena en menos de un segundo.")

# 11 · Analisis del modelo ---------------------------------------------------------------------------
s = clone(2)
title(s, "TextBox 11", "Análisis del modelo", size=66)
delete(s, "Group 5", "Group 8", "Group 16", "TextBox 12", "TextBox 13", "TextBox 14", "TextBox 15",
       "TextBox 19", "TextBox 20")
picture(s, FIG / "pr_curves.png", 2.3, 3.45, 5.9, 4.75, border=True)
picture(s, FIG / "recall_by_attack.png", 8.55, 3.45, 9.0, 4.75, border=True)
rba = {k: v for k, v in REPORT["recall_by_attack"].items() if k != "normal"}
best, worst = max(rba, key=rba.get), min(rba, key=rba.get)
card(s, 2.3, 8.45, 7.6, 1.95, "¿Por qué falla LOF?",
     f"Muchos ataques son flujos masivos y repetitivos: forman regiones densas y LOF los ve normales "
     f"(PR-AUC {es(FT['lof']['pr_auc'])}).", fill=NAVY, title_size=20, body_size=17, align=PP_ALIGN.LEFT)
card(s, 10.15, 8.45, 7.4, 1.95, "Autoencoder y familias",
     f"El AE ordena bien (ROC-AUC {es(FT['autoencoder']['roc_auc'])}) pero detecta menos (recall "
     f"{pct(FT['autoencoder']['recall'])}). IF: {best} {pct(rba[best], 0)}, {worst} {pct(rba[worst], 0)}.",
     fill=MID, title_size=20, body_size=17, align=PP_ALIGN.LEFT)
notes(s, "Integrante 2. A la izquierda, las curvas precision-recall: Isolation Forest domina en casi todo el rango. A "
         f"la derecha, el recall por familia: {best} se detecta al {pct(rba[best], 0)} y lo mas dificil es "
         f"{worst}, {pct(rba[worst], 0)}, porque se parece a trafico legitimo. Por que falla LOF: muchos ataques de "
         "UNSW-NB15 son flujos masivos y repetitivos que forman regiones densas; para un metodo de densidad local "
         "no son raros. El autoencoder ordena bien, ROC-AUC 0,930, pero con su umbral detecta menos: aprende a "
         "reconstruir parte de esos ataques repetitivos.")

# 12 · Tamano de datos ----------------------------------------------------------------------------------
s = clone(7)
delete(s, "Group 20", "Group 17")
title(s, "TextBox 5", "¿Más datos, mejor modelo?", size=58, w=7.0, y=2.2)
if60, ifmax = size_row("isolation_forest", 60000), max((r for r in DATA_SIZE if r["model_type"] == "isolation_forest"),
                                                        key=lambda r: int(r["train_rows"]))
lof = [r for r in DATA_SIZE if r["model_type"] == "lof"]
ae = [float(r["pr_auc"]) for r in DATA_SIZE if r["model_type"] == "autoencoder"]
slow = float(ifmax["fit_seconds"]) / float(if60["fit_seconds"])
set_text(geom(shape(s, "TextBox 6"), y=4.6, w=6.6, h=1.2),
         "Entrenamos cada familia con 10k a 839k flujos (reports/experiments/data_size.csv).", size=20, line=1.15)
set_text(geom(shape(s, "TextBox 7"), y=5.95, w=6.6, h=4.0), [
    (f"IF con {int(ifmax['train_rows']) // 1000}k: PR-AUC {es(float(ifmax['pr_auc']))} vs {es(float(if60['pr_auc']))} "
     f"con 60k, pero {es(slow, 1)} × más lento", {}),
    (f"LOF empeora: {es(float(lof[0]['pr_auc']))} → {es(float(lof[-1]['pr_auc']))}", {}),
    (f"Autoencoder no mejora: {es(min(ae), 2)} a {es(max(ae), 2)}", {}),
    (f"Decisión: max_train_rows = {PARAMS['training']['max_train_rows']:,}".replace(",", " "),
     {"color": LIGHT})], size=21, bullet=True, line=1.1, space=8)
picture(s, INF_FIG / "data_size.png", 8.0, 3.6, 10.3, 4.5, border=True)
notes(s, "Integrante 2. Medimos si mas datos mejoran el modelo. Con Isolation Forest, pasar de 60 mil a 839 mil flujos "
         f"deja el PR-AUC practicamente igual, {es(float(if60['pr_auc']))} contra {es(float(ifmax['pr_auc']))}, pero "
         f"el ajuste es {es(slow, 1)} veces mas lento. LOF empeora con mas datos y el autoencoder no mejora. Por eso "
         "limitamos el entrenamiento a 60 mil filas: misma calidad y reentrenamiento barato en GitHub Actions.")

# 13 · DBSCAN ------------------------------------------------------------------------------------------------
s = clone(4)
delete(s, "Group 18")
title(s, "TextBox 5", "Dispositivos con DBSCAN", size=50, w=10.0, y=2.1)
set_text(geom(shape(s, "TextBox 7"), y=3.25, w=6.6, h=1.7),
         "Cada IP se resume con un perfil de 19 rasgos (volumen, protocolos, servicios, puertos, estados).",
         size=20, line=1.15)
set_text(geom(shape(s, "TextBox 8"), y=5.15), "Resultados", size=28)
set_text(geom(shape(s, "TextBox 6"), y=5.85, w=6.6, h=3.8), [
    f"{DEV['n_clusters']} grupos de comportamiento, silhouette {es(DEV['silhouette'])}",
    f"ARI {es(DEV['ari_vs_roles'], 2)} frente a los roles reales de subred",
    "los 4 hosts atacantes, aislados como atípicos sin ver etiquetas",
    f"{pct(DEV['noise_share'])} de hosts marcados como ruido"], size=20, bullet=True, line=1.1, space=8)
picture(s, FIG / "device_clusters.png", 8.2, 3.3, 7.7, 5.6, border=True)
notes(s, "Integrante 2. Segundo objetivo: entender los dispositivos. Cada IP se resume con un perfil de 19 rasgos. "
         f"DBSCAN encuentra {DEV['n_clusters']} grupos con silhouette {es(DEV['silhouette'])} y un ARI de "
         f"{es(DEV['ari_vs_roles'], 2)} frente a los roles reales de subred: servidores, clientes e infraestructura. "
         "Lo mas interesante: los 4 hosts atacantes quedan aislados como dispositivos atipicos sin haber visto "
         "ninguna etiqueta. Ahora [Integrante 3] presenta la aplicacion, en ingles.")

# 14 · THE APPLICATION (English) ----------------------------------------------------------------------------
s = clone(7)
delete(s, "Group 20", "Group 17")
title(s, "TextBox 5", "The application", size=60, w=7.0, y=2.2)
set_text(geom(shape(s, "TextBox 6"), y=3.45, w=6.4, h=1.3),
         "A FastAPI web service with a SOC-style dashboard, live on Azure Container Apps.", size=20, line=1.15)
sev = PARAMS["alerts"]["severity"]
set_text(geom(shape(s, "TextBox 7"), y=4.95, w=6.4, h=5.4), [
    "Upload flow logs (CSV / Parquet)",
    f"Risk score & severity: medium ≥ {sev['medium']}, high ≥ {sev['high']}, critical ≥ {sev['critical']}",
    "Alerts, traffic overview, device groups",
    "Model & system status",
    "REST API: /api/predict, /api/analyze, /docs",
    "Bilingual: English / Spanish"], size=19, bullet=True, line=1.1, space=7)
picture(s, INF_FIG / "dashboard.png", 7.75, 2.5, 10.9, 7.3, crop=(0, 0, 1440, 1050), border=True)
text(s, 1.12, 9.2, 6.4, 0.9, f"Production dashboard, model v2 · demo traffic: recall {100 * DEMO_TRAFFIC['v2']['recall']:.1f}%,"
     f" precision {100 * DEMO_TRAFFIC['v2']['precision']:.1f}%", size=16, color=GREY,
     align=PP_ALIGN.LEFT)
notes(s, "Integrante 3 (IN ENGLISH). NetGuard AI is a FastAPI web service with a SOC-style dashboard, running on Azure "
         "Container Apps. An analyst uploads a flow log, as CSV or Parquet, and gets alerts ranked by a risk score: "
         "1.0 is the decision threshold, medium from 1.0, high from 1.4 and critical from 1.7. The dashboard shows "
         "the traffic overview, alerts by service, device groups and the model and system status. Everything is "
         "also available through a REST API, documented at /docs. It is bilingual, English and Spanish. This "
         "screenshot is production today, serving model version 2: on the demo traffic it catches 89.9 percent of "
         "the labelled attacks with 58.9 percent precision. Let's see it live. [LIVE DEMO: see demo_checklist.md "
         "section C]")

# 15 · Arquitectura --------------------------------------------------------------------------------------------
s = clone(2)
title(s, "TextBox 11", "Arquitectura en Azure", size=66)
delete(s, "Group 5", "Group 8", "Group 16", "TextBox 12", "TextBox 13", "TextBox 14", "TextBox 15",
       "TextBox 19", "TextBox 20")
W, G = 2.95, 0.5
xs = [2.3 + i * (W + G) for i in range(5)]
row1 = [("Sensor de red", "flujos (UNSW-NB15)"), ("Blob Storage", "netguard-data/incoming"),
        ("GitHub Actions", "CT: ETL, drift, reentreno"), ("MLflow", "tracking + registry"),
        ("Blob Storage", "netguard-models/production")]
for i, (x, (h, b)) in enumerate(zip(xs, row1, strict=True)):
    card(s, x, 3.6, W, 1.6, h, b, fill=MID if i in (1, 4) else NAVY, title_size=19, body_size=15)
    if i < 4:
        arrow(s, x + W + 0.03, 4.4, x + W + G - 0.03, 4.4, color=NAVY)
row2 = [("Usuarios / SOC", "dashboard + API REST"), ("Azure Container Apps", "FastAPI + Docker"),
        ("Azure Container Registry", "imagen <sha>-m<versión>"), ("GitHub Actions", "CI / CD")]
xs2 = xs[1:]
for i, (x, (h, b)) in enumerate(zip(xs2, row2, strict=True)):
    card(s, x, 6.3, W, 1.6, h, b, fill=LIGHT if i == 0 else NAVY, title_size=19, body_size=15)
    if i < 3:
        arrow(s, xs2[i + 1] - 0.03, 7.1, x + W + 0.03, 7.1, color=NAVY)
arrow(s, xs[4] + W / 2, 5.23, xs[4] + W / 2, 6.27, color=NAVY)
card(s, xs[2], 8.6, W, 1.3, "Log Analytics", "logs del contenedor", fill=PALE, title_size=19, body_size=15)
arrow(s, xs[2] + W / 2, 7.93, xs[2] + W / 2, 8.57, color=NAVY)
text(s, xs[3] + 0.1, 8.7, 6.2, 1.2, [("Toda la configuración vive en params.yaml: un valor cambia el comportamiento "
                                      "de los tres pipelines.", {"size": 18, "color": GREY})])
notes(s, "Integrante 3. Volvemos al espanol. La arquitectura: los logs del sensor llegan a Blob Storage; GitHub Actions "
         "ejecuta el entrenamiento continuo, con ETL, drift y reentrenamiento; MLflow registra experimentos y "
         "versiones; el modelo de produccion queda en Blob. El pipeline de CI/CD construye una imagen Docker con ese "
         "modelo, la sube a Azure Container Registry y despliega una nueva revision en Azure Container Apps, que es "
         "lo que usan los analistas. Los logs del contenedor van a Log Analytics. [Mostrar Azure Portal: checklist "
         "seccion G]. [Integrante 4] explica DevOps y MLOps.")

# 16 · DevOps ------------------------------------------------------------------------------------------------------
s = clone(6)
title(s, "TextBox 12", "DevOps: CI/CD", size=72)
delete(s, "Freeform 8", "Freeform 9", "Freeform 10", "Freeform 11")
geom(shape(s, "Group 5"), y=3.9, h=6.3)
cols16 = [("TextBox 13", 1.83, "CI", "ci.yml",
           f"ruff + {N_TESTS} pruebas (ETL, modelos, drift, API, pipeline CT), compuerta de calidad y smoke test "
           "del contenedor Docker"),
          ("TextBox 14", 6.33, "CD", "cd.yml",
           "imagen con el modelo de producción, push a ACR, nueva revisión en Container Apps y smoke test en "
           "producción"),
          ("TextBox 15", 10.83, "IaC", "infra/azure_setup.sh",
           "crea grupo, Storage, ACR, Log Analytics, entorno y Container App de forma reproducible"),
          ("TextBox 16", 15.33, "Secretos", "GitHub Secrets",
           "Service Principal y cadena de Storage fuera del código; entorno 'production' con URL")]
for name, x, head, sub, body in cols16:
    fg = WHITE if head == "IaC" else NAVY
    text(s, x - 0.35, 4.2, 3.55, 0.85, head, size=40, bold=True, color=fg if head == "IaC" else LIGHT,
         align=PP_ALIGN.CENTER)
    text(s, x - 0.35, 5.05, 3.55, 0.6, sub, size=18, bold=True, color=fg, align=PP_ALIGN.CENTER)
    set_text(geom(shape(s, name), x=x - 0.25, y=5.85, w=3.35), body, size=19, line=1.15)
notes(s, f"Integrante 4. DevOps. Integracion continua: en cada cambio, ruff, {N_TESTS} pruebas que cubren ETL, modelos, "
         "drift, API y el pipeline de reentrenamiento completo, una compuerta de calidad que exige que el modelo "
         "supere al azar por amplio margen, y un smoke test del contenedor Docker real. Despliegue continuo: cada push "
         "a main construye la imagen con el modelo de produccion, la sube a ACR, crea una revision nueva en Container "
         "Apps y verifica en produccion que se sirve la version esperada. La infraestructura es codigo: "
         "infra/azure_setup.sh crea todo de forma reproducible. Y los secretos viven en GitHub Secrets, nunca en el "
         "repositorio.")

# 17 · MLOps: entrenamiento continuo --------------------------------------------------------------------------------
s = clone(2)
title(s, "TextBox 11", "MLOps: entrenamiento continuo", size=50)
delete(s, "Group 5", "Group 8", "Group 16", "TextBox 12", "TextBox 13", "TextBox 14", "TextBox 15",
       "TextBox 19", "TextBox 20")
dp, pp = PARAMS["drift"], PARAMS["promotion"]
steps17 = [("1 · Ingesta + ETL", "lotes nuevos de incoming/ con el mismo etl.py"),
           ("2 · Drift de datos", f"PSI > {str(dp['psi_threshold']).replace('.', ',')} y KS; dispara si > "
                                  f"{int(dp['max_drift_share'] * 100)} % de variables"),
           ("3 · Drift de predicción", f"tasa de alertas > {str(dp['max_alert_rate_ratio']).replace('.', ',')}× "
                                       "la esperada"),
           ("4 · Reentrenar", "ventana autolimpiada (sin flujos ya alertados) + grid search"),
           ("5 · Champion vs challenger", f"mismo hold-out; promueve si PR-AUC ≥ champion y ≥ "
                                          f"{str(pp['min_metric']).replace('.', ',')}"),
           ("6 · Registro y despliegue", "MLflow (alias champion) y redespliegue automático con cd.yml")]
for i, (h, b) in enumerate(steps17):
    r, c = divmod(i, 3)
    cc = c if r == 0 else 2 - c
    x, y = 2.3 + cc * 5.45, 3.55 + r * 2.75
    card(s, x, y, 4.9, 2.05, h, b, fill=NAVY if i != 4 else MID, title_size=21, body_size=18)
    if r == 0 and c < 2:
        arrow(s, x + 4.92, y + 1.02, x + 5.43, y + 1.02, color=NAVY)
    if r == 1 and c < 2:
        arrow(s, x - 0.03, y + 1.02, x - 0.52, y + 1.02, color=NAVY)
arrow(s, 2.3 + 2 * 5.45 + 2.45, 5.63, 2.3 + 2 * 5.45 + 2.45, 6.27, color=NAVY)
text(s, 2.3, 9.0, 15.8, 1.2, [("retrain.yml: cada lunes 06:00 UTC o manual con "
                               "gh workflow run retrain.yml -f simulate_batches=2", {"size": 19, "color": GREY})])
notes(s, "Integrante 4. MLOps: el entrenamiento continuo. Toma los lotes nuevos y los pasa por el mismo ETL. Mide drift "
         "de datos con PSI y Kolmogorov-Smirnov, y drift de prediccion: si la tasa de alertas supera el doble de la "
         "esperada. Si hay drift, reentrena con una ventana autolimpiada, que excluye los flujos que el campeon ya "
         "marco como alerta para no aprender ataques como normales. Champion y challenger se comparan en el mismo "
         "hold-out; el challenger solo se promueve si iguala o supera el PR-AUC y pasa un minimo de 0,30. Si gana, "
         "recibe el alias champion en MLflow y se redespliega automaticamente.")

# 18 · Pruebas en la nube ----------------------------------------------------------------------------------------
s = clone(8)
title(s, "TextBox 30", "Pruebas del CT en la nube", size=64)
delete(s, "Table 5", *[f"Group {i}" for i in (6, 9, 12, 15, 18, 21, 24, 27)])
DEC_ES = {"retrain: prediction drift": "reentrenar (drift de predicción)",
          "keep champion (no drift)": "mantener champion", "no new data": "sin datos nuevos"}
rows = [["Ciclo", "Lotes", "Drift datos", "Ratio alertas", "Decisión", "PR-AUC champion / challenger", "Resultado"]]
hl = None
for c in CT_CYCLES:
    dr, pdr = c.get("drift", {}), c.get("prediction_drift", {})
    if c.get("challenger_holdout"):
        prauc = f"{es(c['champion_holdout']['pr_auc'], 4)} / {es(c['challenger_holdout']['pr_auc'], 4)}"
    elif c.get("champion_on_new_data"):
        prauc = f"{es(c['champion_on_new_data']['pr_auc'], 4)} / –"
    else:
        prauc = "–"
    if c.get("promoted"):
        res, hl = f"promovido: v{c['champion_version']} a v{c['challenger_version']}", len(rows)
    else:
        res = f"se mantiene v{c['champion_version']}" if c.get("new_batches") else "sin cambios"
    rows.append([str(c["_cycle"]), str(len(c.get("new_batches", []))),
                 f"{dr['n_drifted']}/{dr['n_features']}" if dr else "–",
                 f"{es(pdr['ratio'], 2)} x" if pdr else "–", DEC_ES.get(c["decision"], c["decision"]), prauc, res])
table(s, 1.3, 3.4, [1.3, 1.25, 2.0, 2.2, 3.9, 3.85, 2.9], rows, size=17, head_size=17, row_h=0.8, highlight=hl)
stats18 = [(f"{pct(DEMO_TRAFFIC['v1']['recall'])} → {pct(DEMO_TRAFFIC['v2']['recall'])}",
            "recall en el tráfico demo (v1 → v2)"),
           (f"{N_TESTS}/{N_TESTS}", "pruebas en CI en cada redespliegue"),
           ("3", "incidencias de despliegue resueltas")]
for i, (v, lab) in enumerate(stats18):
    x = 1.3 + i * 5.9
    text(s, x, 7.0, 5.6, 0.9, v, size=40, bold=True)
    text(s, x, 7.9, 5.6, 0.6, lab, size=19, color=GREY)
text(s, 1.3, 8.8, 17.4, 1.3, [("Incidencias: sufijo de revisión no soportado y entorno express sin acceso al ACR "
                               "privado; se resolvieron con un entorno estándar. Fuente: docs/evidencias/README.md",
                               {"size": 18, "color": GREY})])
notes(s, "Integrante 4. Asi probamos el mantenimiento, en la nube, con tres ciclos reales de GitHub Actions contra Azure. "
         "Ciclo 1, dos lotes: solo 4 de 41 variables derivaron, pero la tasa de alertas fue 4,24 veces la esperada; "
         "reentreno y el challenger gano en el mismo hold-out, 0,5015 contra 0,4786. Se promovio la version 2 y se "
         "redesplego sola. Ciclo 2, tres lotes: sin drift y ratio 1,68, se mantuvo la version 2. Ciclo 3, sin datos: "
         "no hizo nada. El efecto se ve en la app: el recall en el trafico demo paso de 77,2 a 89,9 %. Cada "
         "redespliegue paso las 23 pruebas, y resolvimos 3 incidencias de despliegue: el sufijo de revision y el "
         "entorno express que no podia descargar del ACR privado. [Demo en vivo: checklist secciones D, E y F]")

# 19 · Conclusiones -----------------------------------------------------------------------------------------------
s = clone(4)
title(s, "TextBox 5", "Conclusiones", size=72, w=9.0)
set_text(geom(shape(s, "TextBox 7"), y=3.4, w=10.0, h=2.2),
         f"Un IDS no supervisado en producción que se mantiene solo: Isolation Forest (ROC-AUC {es(TM['roc_auc'])}, "
         f"PR-AUC {es(TM['pr_auc'])}), aplicación en Azure y un CT que ya promovió v1 → v2 en la nube.",
         size=21, line=1.15)
set_text(geom(shape(s, "TextBox 8"), y=5.8, w=9.0), "Limitaciones y trabajo futuro", size=28)
set_text(geom(shape(s, "TextBox 6"), y=6.5, w=10.0, h=3.8), [
    "Es un IDS, no un IPS: alerta, pero no bloquea tráfico.",
    "No identifica el tipo de ataque: solo normal vs. anómalo.",
    "La ingesta es simulada con lotes del dataset, no un sensor real.",
    "Futuro: feedback del analista en el dashboard, clasificador de familias e ingesta en streaming."],
    size=20, bullet=True, line=1.1, space=8)
notes(s, "Integrante 1. En resumen: construimos un sistema de deteccion de intrusiones no supervisado que esta en "
         "produccion y se mantiene solo; ya promovio y desplego la version 2 sin intervencion. Limitaciones: es un "
         "IDS, no un IPS, porque alerta pero no bloquea; no identifica el tipo de ataque; y la ingesta es simulada "
         "con lotes del dataset. Como trabajo futuro: capturar el feedback del analista, un clasificador de familias "
         "de ataque e ingesta en streaming.")

# 20 · Cita ----------------------------------------------------------------------------------------------------
s = clone(9)
set_text(geom(shape(s, "TextBox 5"), y=3.0), "“Más datos no siempre significan un mejor modelo: medir antes de escalar.”",
         size=52, line=1.05)
set_text(geom(shape(s, "TextBox 6"), y=7.9), "Hallazgo del equipo NetGuard AI", size=26)
notes(s, "Integrante 1. Nos quedamos con un hallazgo: mas datos no siempre significan un mejor modelo. Medimos antes de "
         "escalar, y eso nos permitio un reentrenamiento rapido y barato.")

# 21 · Gracias ---------------------------------------------------------------------------------------------------
s = clone(10)
geom(shape(s, "Group 7"), w=4.6)
set_text(geom(shape(s, "TextBox 27"), w=4.6), "NETGUARD AI", size=28)
set_text(geom(shape(s, "TextBox 28"), y=8.3, w=11.3),
         [(f"{TEAM[0]} · {TEAM[1]}", {"bold": True}), (f"{TEAM[2]} · {TEAM[3]}", {"bold": True}),
          APP_URL.removeprefix("https://"), REPO_URL], size=19, line=1.15)
notes(s, "Todo el equipo. Muchas gracias. La aplicacion esta en la URL de la diapositiva y el codigo en GitHub. "
         "Preguntas.")

# ------------------------------------------------- remove the template slides ----
sld_ids = prs.slides._sldIdLst
for sld in list(sld_ids)[:N_TPL]:
    prs.part.drop_rel(sld.rId)
    sld_ids.remove(sld)

prs.save(OUT)
print(f"saved {OUT} ({len(prs.slides)} slides)")
