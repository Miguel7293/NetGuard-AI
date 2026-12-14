// NetGuard AI dashboard. Every number shown comes from the REST API
// (/api/dashboard, /api/model, /api/metrics, /api/health); nothing is simulated.

// ------------------------------------------------------------------ i18n ---
const I18N = {
  en: {
    "nav.dashboard": "Dashboard", "nav.alerts": "Alerts", "nav.traffic": "Traffic", "nav.devices": "Devices",
    "nav.model": "Model", "nav.api": "API docs", "side.status": "System status",
    "search.ph": "Search IP in alerts and devices...", "act.sample": "Sample file", "act.choose": "Upload CSV / Parquet",
    "act.analyze": "Analyze", "act.export": "Export report",
    title: "Network Anomaly Detection", src: "Data source",
    "k.flows": "Flows analyzed", "k.flows.sub": "flows / 5 min", "k.alerts": "Alerts raised",
    "k.alerts.sub": "alerts / 5 min", "k.critical": "Critical alerts", "k.outliers": "Outlier devices",
    "k.bytes": "Traffic volume", "k.bytes.sub": "alert rate / 5 min",
    "truth.title": "Labels found in this file", "truth.note": "Used only to evaluate the alerts; the model never sees them.",
    "truth.recall": "Recall (attacks detected)", "truth.precision": "Precision (alerts that were attacks)",
    "traffic.title": "Traffic overview", "traffic.hint": "Flows per 5-minute window: normal vs anomalous",
    "donut.title.service": "Alerts by service", "donut.title.protocol": "Alerts by protocol",
    "donut.hint": "Share of all alerts (10 most frequent values)", "dim.service": "Service", "dim.protocol": "Protocol",
    "donut.total": "alerts",
    "alerts.title": "Recent alerts", "alerts.viewall": "View all", "alerts.less": "Show less",
    "col.time": "Time", "col.severity": "Severity", "col.risk": "Risk", "col.source": "Source", "col.dest": "Destination",
    "col.proto": "Protocol / service", "col.status": "Status", "col.flows": "Flows", "col.anom": "Anomalies",
    "col.rate": "Anomaly rate", "col.host": "Source IP", "col.group": "Group", "col.dips": "Dest. IPs", "col.dports": "Dest. ports",
    "model.title": "Model & system status", "sys.title": "Service counters",
    "bd.title": "Traffic breakdown", "bd.hint": "Flows and share flagged as anomalous, by protocol and service",
    "dev.title": "Device groups (DBSCAN)", "devt.title": "Devices", "devt.hint": "Source hosts with at least 3 flows; outlier devices first",
    footer: "Unsupervised detector (IDS): it raises alerts, it does not block traffic. Isolation Forest / LOF / Autoencoder + DBSCAN · MLOps on Azure",
    // dynamic
    ofFlows: "of flows", ofAlerts: (n) => `of ${n} alerts`, ofDevices: (n) => `of ${n} devices`,
    groups: (n, s) => `${n} behaviour groups · silhouette ${s}`, hosts: (a, b) => `${a} sources → ${b} destinations`,
    sev: { medium: "Medium", high: "High", critical: "Critical" },
    alertsHint: (n, tot) => `Highest-risk ${n} of ${tot} alerts in this analysis (risk 1.0 = decision threshold)`,
    raised: "Alert raised", outlierSrc: "⚠ outlier source", outlier: "⚠ outlier", group: "group",
    none: "(none)", others: "others", noAlerts: "No alerts in this analysis.", noMatch: "No results for this search.",
    matches: (n) => `${n} matches`, normal: "Normal flows", anomalous: "Anomalous flows", flowsAxis: "flows per 5 min",
    devHint: (eps, ms, sil, noise) => `Hosts grouped by communication pattern, PCA projection · eps=${eps}, min_samples=${ms}, silhouette ${sil}, noise ${noise}`,
    outlierDevices: "Outlier devices", anomRate: "anomaly rate", flowsN: (n) => `${n} flows`,
    recallSub: (d, a) => `${d} of ${a} labelled attacks were alerted`, precSub: (d, a) => `${d} of ${a} alerts were real attacks`,
    m: { version: "Model version", type: "Model type", trained: "Trained on", saved: "Promoted", threshold: "Decision threshold (score)",
      rows: "Training flows", roc: "ROC-AUC (test)", pr: "PR-AUC (test)", rec: "Recall (test)", prec: "Precision (test)" },
    modelSub: (n) => `Production model · test set of ${n} labelled flows`,
    c: { requests: "Requests", flows: "Flows scored", alerts: "Alerts", uptime: "Uptime" },
    countersNote: "Counters since the last restart (uploads and /api/predict).",
    healthOk: (v) => `API healthy · model v${v} loaded`, healthLoading: "API up · model loading", healthDown: "API unreachable",
    online: "Online", offline: "Offline", loading: "Loading…", allOk: "All services operational",
    uploading: (f, p) => `Uploading ${f}… ${p}%`, scoring: (f) => `Scoring ${f} with the model…`,
    done: (f, n, a) => `${f}: ${n} flows analyzed, ${a} alerts raised.`, chooseFirst: "Choose a CSV or Parquet file first.",
    selected: (f) => `Selected: ${f}`, error: "Error", noData: "No analysis yet: upload a flow log file.",
    exportNone: "There are no alerts to export.",
    modelTypes: { isolation_forest: "Isolation Forest", lof: "Local Outlier Factor", autoencoder: "Autoencoder" },
  },
  es: {
    "nav.dashboard": "Panel", "nav.alerts": "Alertas", "nav.traffic": "Tráfico", "nav.devices": "Dispositivos",
    "nav.model": "Modelo", "nav.api": "Docs de la API", "side.status": "Estado del sistema",
    "search.ph": "Buscar IP en alertas y dispositivos...", "act.sample": "Archivo de ejemplo", "act.choose": "Subir CSV / Parquet",
    "act.analyze": "Analizar", "act.export": "Exportar reporte",
    title: "Detección de anomalías de red", src: "Fuente de datos",
    "k.flows": "Flujos analizados", "k.flows.sub": "flujos / 5 min", "k.alerts": "Alertas generadas",
    "k.alerts.sub": "alertas / 5 min", "k.critical": "Alertas críticas", "k.outliers": "Dispositivos atípicos",
    "k.bytes": "Volumen de tráfico", "k.bytes.sub": "tasa de alerta / 5 min",
    "truth.title": "El archivo trae etiquetas", "truth.note": "Solo se usan para evaluar las alertas; el modelo nunca las ve.",
    "truth.recall": "Recall (ataques detectados)", "truth.precision": "Precisión (alertas que eran ataques)",
    "traffic.title": "Resumen de tráfico", "traffic.hint": "Flujos por ventana de 5 minutos: normales vs anómalos",
    "donut.title.service": "Alertas por servicio", "donut.title.protocol": "Alertas por protocolo",
    "donut.hint": "Proporción del total de alertas (10 valores más frecuentes)", "dim.service": "Servicio", "dim.protocol": "Protocolo",
    "donut.total": "alertas",
    "alerts.title": "Alertas recientes", "alerts.viewall": "Ver todas", "alerts.less": "Ver menos",
    "col.time": "Hora", "col.severity": "Severidad", "col.risk": "Riesgo", "col.source": "Origen", "col.dest": "Destino",
    "col.proto": "Protocolo / servicio", "col.status": "Estado", "col.flows": "Flujos", "col.anom": "Anomalías",
    "col.rate": "Tasa de anomalía", "col.host": "IP origen", "col.group": "Grupo", "col.dips": "IPs destino", "col.dports": "Puertos destino",
    "model.title": "Estado del modelo y del sistema", "sys.title": "Contadores del servicio",
    "bd.title": "Desglose del tráfico", "bd.hint": "Flujos y proporción marcada como anómala, por protocolo y servicio",
    "dev.title": "Grupos de dispositivos (DBSCAN)", "devt.title": "Dispositivos", "devt.hint": "Hosts origen con al menos 3 flujos; primero los atípicos",
    footer: "Detector no supervisado (IDS): genera alertas, no bloquea tráfico. Isolation Forest / LOF / Autoencoder + DBSCAN · MLOps en Azure",
    ofFlows: "de los flujos", ofAlerts: (n) => `de ${n} alertas`, ofDevices: (n) => `de ${n} dispositivos`,
    groups: (n, s) => `${n} grupos de comportamiento · silueta ${s}`, hosts: (a, b) => `${a} orígenes → ${b} destinos`,
    sev: { medium: "Media", high: "Alta", critical: "Crítica" },
    alertsHint: (n, tot) => `Las ${n} de mayor riesgo de ${tot} alertas del análisis (riesgo 1,0 = umbral de decisión)`,
    raised: "Alerta generada", outlierSrc: "⚠ origen atípico", outlier: "⚠ atípico", group: "grupo",
    none: "(ninguno)", others: "otros", noAlerts: "No hay alertas en este análisis.", noMatch: "Sin resultados para esta búsqueda.",
    matches: (n) => `${n} coincidencias`, normal: "Flujos normales", anomalous: "Flujos anómalos", flowsAxis: "flujos por 5 min",
    devHint: (eps, ms, sil, noise) => `Hosts agrupados por patrón de comunicación, proyección PCA · eps=${eps}, min_samples=${ms}, silueta ${sil}, ruido ${noise}`,
    outlierDevices: "Dispositivos atípicos", anomRate: "tasa de anomalía", flowsN: (n) => `${n} flujos`,
    recallSub: (d, a) => `${d} de ${a} ataques etiquetados generaron alerta`, precSub: (d, a) => `${d} de ${a} alertas eran ataques reales`,
    m: { version: "Versión del modelo", type: "Tipo de modelo", trained: "Entrenado con", saved: "Promovido", threshold: "Umbral de decisión (score)",
      rows: "Flujos de entrenamiento", roc: "ROC-AUC (test)", pr: "PR-AUC (test)", rec: "Recall (test)", prec: "Precisión (test)" },
    modelSub: (n) => `Modelo en producción · conjunto de test de ${n} flujos etiquetados`,
    c: { requests: "Peticiones", flows: "Flujos puntuados", alerts: "Alertas", uptime: "Tiempo activo" },
    countersNote: "Contadores desde el último reinicio (cargas y /api/predict).",
    healthOk: (v) => `API operativa · modelo v${v} cargado`, healthLoading: "API activa · cargando modelo", healthDown: "API no disponible",
    online: "En línea", offline: "Sin conexión", loading: "Cargando…", allOk: "Todos los servicios operativos",
    uploading: (f, p) => `Subiendo ${f}… ${p}%`, scoring: (f) => `Puntuando ${f} con el modelo…`,
    done: (f, n, a) => `${f}: ${n} flujos analizados, ${a} alertas generadas.`, chooseFirst: "Primero elige un archivo CSV o Parquet.",
    selected: (f) => `Seleccionado: ${f}`, error: "Error", noData: "Aún no hay análisis: sube un archivo de flujos.",
    exportNone: "No hay alertas para exportar.",
    modelTypes: { isolation_forest: "Isolation Forest", lof: "Local Outlier Factor", autoencoder: "Autoencoder" },
  },
};

const params = new URLSearchParams(location.search);
let LANG = params.get("lang") || localStorage.getItem("netguard.lang") || "en";
if (!I18N[LANG]) LANG = "en";
localStorage.setItem("netguard.lang", LANG);
const t = (k, ...a) => { const v = I18N[LANG][k] ?? I18N.en[k] ?? k; return typeof v === "function" ? v(...a) : v; };
const L = () => I18N[LANG];

// ---------------------------------------------------------------- helpers ---
const C = { normal: "#338ced", anom: "#e76624", medium: "#fbb315", high: "#f18a59", critical: "#dc3c3d",
  ink: "#efefef", ink2: "#9c9c9c", grid: "#1f2839", border: "#2a3344", surface: "#111a2c" };
const CAT = ["#338ced", "#8b6cf0", "#2fbf71", "#f2c14e", "#3fc1c9", "#ee7fac", "#c0ca33", "#ff9f6b", "#5e81f4", "#8d99ae", "#56606f"];
const MARKERS = ["circle", "rect", "triangle", "rectRot", "rectRounded", "star"];
Chart.defaults.font.family = "Segoe UI, system-ui, sans-serif";
Chart.defaults.font.size = 11.5;
Chart.defaults.color = C.ink2;
Chart.defaults.borderColor = C.grid;
Object.assign(Chart.defaults.plugins.tooltip, { backgroundColor: "#0b1220", borderColor: C.border, borderWidth: 1,
  titleColor: C.ink, bodyColor: C.ink, padding: 10, cornerRadius: 8, boxPadding: 4 });

const $ = (id) => document.getElementById(id);
const loc = () => (LANG === "es" ? "es-ES" : "en-US");
const fmt = (n) => (n == null ? "-" : Number(n).toLocaleString(loc()));
const pct = (x, d = 1) => (x == null ? "-" : (100 * x).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d }) + "%");
const dec = (x, d = 3) => (x == null ? "-" : Number(x).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d }));
const bytes = (b) => { const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++; } return dec(b, 1) + " " + u[i]; };
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const svcName = (n) => (n === "-" ? L().none : n);
const uptime = (s) => { const d = Math.floor(s / 86400), h = Math.floor(s % 86400 / 3600), m = Math.floor(s % 3600 / 60);
  return d ? `${d}d ${h}h` : h ? `${h}h ${m}m` : `${m}m ${s % 60}s`; };

const charts = {};
function draw(id, config) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), config);
}

const S = { data: null, model: null, metrics: null, health: null, dim: "service", expanded: false, query: "" };

// ------------------------------------------------------------- language ---
function applyLang() {
  document.documentElement.lang = LANG;
  document.querySelectorAll("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
  document.querySelectorAll("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
  document.querySelectorAll(".lang button").forEach((b) => b.classList.toggle("on", b.dataset.lang === LANG));
  $("donut-title").textContent = t(`donut.title.${S.dim}`);
  $("viewall-btn").textContent = t(S.expanded ? "alerts.less" : "alerts.viewall");
  if (S.data) render();
  renderModel(); renderOps();
}
document.querySelectorAll(".lang button").forEach((b) => b.addEventListener("click", () => {
  LANG = b.dataset.lang; localStorage.setItem("netguard.lang", LANG);
  const u = new URL(location.href); u.searchParams.delete("lang"); history.replaceState(null, "", u);
  applyLang();
}));

// ---------------------------------------------------------------- render ---
function spark(id, values, color, isPct = false) {
  draw(id, {
    type: "line",
    data: { labels: (S.data.timeline || []).map((x) => x.time.slice(11)),
      datasets: [{ data: values, borderColor: color, borderWidth: 1.6, pointRadius: 0, pointHoverRadius: 3, tension: .35,
        fill: true, backgroundColor: color + "22" }] },
    options: { maintainAspectRatio: false, animation: false, layout: { padding: 2 },
      interaction: { mode: "index", intersect: false },
      plugins: { legend: { display: false }, tooltip: { displayColors: false,
        callbacks: { label: (c) => (isPct ? pct(c.raw) : fmt(c.raw)) } } },
      scales: { x: { display: false }, y: { display: false, beginAtZero: true } } },
  });
}

function outlierSet() {
  return new Set((S.data.devices.items || []).filter((x) => x.cluster === -1).map((x) => x.source_ip));
}

function render() {
  const d = S.data, s = d.summary, tl = d.timeline || [], lang = L();
  $("source").textContent = d.source || "-";
  $("period").textContent = tl.length ? `· ${tl[0].time} – ${tl[tl.length - 1].time.slice(11)} (UTC)` : "";

  // KPIs
  $("k-flows").textContent = fmt(s.flows);
  $("k-alerts").textContent = fmt(s.alerts);
  $("k-rate").textContent = `${pct(s.alert_rate)} ${lang.ofFlows}`;
  const sv = s.severity, sevTot = sv.medium + sv.high + sv.critical;
  $("k-critical").textContent = fmt(sv.critical);
  $("k-sevtotal").textContent = lang.ofAlerts(fmt(sevTot));
  $("k-sevbar").innerHTML = ["medium", "high", "critical"].map((k) =>
    `<div style="width:${sevTot ? 100 * sv[k] / sevTot : 0}%;background:${C[k]}" title="${lang.sev[k]}: ${fmt(sv[k])}"></div>`).join("");
  $("k-sevlegend").innerHTML = ["medium", "high", "critical"].map((k) => `<span><i style="background:${C[k]}"></i>${lang.sev[k]} ${fmt(sv[k])}</span>`).join("");
  const nDev = (d.devices.items || []).length;
  $("k-outliers").textContent = fmt(s.outlier_devices);
  $("k-outof").textContent = lang.ofDevices(fmt(nDev));
  $("k-outbar").style.width = `${nDev ? 100 * s.outlier_devices / nDev : 0}%`;
  $("k-groups").textContent = lang.groups(d.devices.n_clusters, d.devices.silhouette == null ? "-" : dec(d.devices.silhouette, 2));
  $("k-bytes").textContent = bytes(s.bytes_total);
  $("k-hosts").textContent = lang.hosts(fmt(s.devices), fmt(s.destinations));
  spark("sp-flows", tl.map((x) => x.flows), C.normal);
  spark("sp-alerts", tl.map((x) => x.anomalies), C.anom);
  spark("sp-rate", tl.map((x) => (x.flows ? x.anomalies / x.flows : 0)), C.high, true);

  // ground truth (only when the file has labels)
  const lb = s.labelled;
  $("truth").hidden = !lb;
  if (lb) {
    $("t-recall").textContent = pct(lb.recall); $("t-recall-bar").style.width = `${100 * lb.recall}%`;
    $("t-recall-sub").textContent = lang.recallSub(fmt(lb.detected), fmt(lb.attacks));
    $("t-prec").textContent = pct(lb.precision); $("t-prec-bar").style.width = `${100 * lb.precision}%`;
    $("t-prec-sub").textContent = lang.precSub(fmt(lb.detected), fmt(s.alerts));
  }

  // traffic overview
  draw("timeline", {
    type: "line",
    data: { labels: tl.map((x) => x.time.slice(11)), datasets: [
      { label: lang.normal, data: tl.map((x) => x.flows - x.anomalies), borderColor: C.normal, backgroundColor: C.normal + "1f",
        fill: true, tension: .3, pointRadius: 3, pointBackgroundColor: C.normal, borderWidth: 2 },
      { label: lang.anomalous, data: tl.map((x) => x.anomalies), borderColor: C.anom, backgroundColor: C.anom + "1f",
        fill: true, tension: .3, pointRadius: 3, pointBackgroundColor: C.anom, borderWidth: 2 },
    ] },
    options: { maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
      plugins: { legend: { position: "top", align: "start", labels: { usePointStyle: true, pointStyle: "circle", boxWidth: 8, boxHeight: 8, color: C.ink } },
        tooltip: { callbacks: { label: (c) => `${c.dataset.label}: ${fmt(c.raw)}`,
          footer: (items) => { const x = tl[items[0].dataIndex]; return x ? `${pct(x.anomalies / x.flows)} ${lang.ofFlows}` : ""; } } } },
      scales: { x: { grid: { display: false } },
        y: { beginAtZero: true, title: { display: true, text: lang.flowsAxis }, ticks: { callback: (v) => fmt(v) } } } },
  });

  renderDonut();
  renderAlerts();
  renderBreakdown();
  renderDevices();
}

function renderDonut() {
  const d = S.data, lang = L(), total = d.summary.alerts;
  const rows = (S.dim === "service" ? d.by_service : d.by_protocol).filter((x) => x.anomalies > 0)
    .sort((a, b) => b.anomalies - a.anomalies).map((x) => ({ name: svcName(x.name), v: x.anomalies, flows: x.flows }));
  const rest = total - rows.reduce((a, x) => a + x.v, 0);
  if (rest > 0) rows.push({ name: lang.others, v: rest, flows: null });
  const colors = rows.map((_, i) => CAT[i % CAT.length]);
  $("donut-total").textContent = fmt(total);
  draw("donut", {
    type: "doughnut",
    data: { labels: rows.map((x) => x.name), datasets: [{ data: rows.map((x) => x.v), backgroundColor: colors,
      borderColor: C.surface, borderWidth: 2, hoverOffset: 6 }] },
    options: { maintainAspectRatio: false, cutout: "68%", plugins: { legend: { display: false },
      tooltip: { callbacks: { label: (c) => { const r = rows[c.dataIndex];
        return `${fmt(r.v)} ${t("donut.total")} (${pct(r.v / total)})` + (r.flows ? ` · ${pct(r.v / r.flows)} ${lang.anomRate}` : ""); } } } } },
  });
  $("donut-legend").innerHTML = rows.map((x, i) => `<li><i style="background:${colors[i]}"></i><span class="nm">${esc(x.name)}</span>
    <span class="vl">${pct(total ? x.v / total : 0)} (${fmt(x.v)})</span></li>`).join("") || `<li class="muted">${lang.noAlerts}</li>`;
}

function matches(...ips) { return !S.query || ips.some((ip) => String(ip ?? "").toLowerCase().includes(S.query)); }

function renderAlerts() {
  const d = S.data, lang = L(), out = outlierSet();
  const list = d.alerts.filter((a) => matches(a.source_ip, a.destination_ip));
  const shown = S.query || S.expanded ? list : list.slice(0, 8);
  $("alerts-hint").textContent = lang.alertsHint(fmt(d.alerts.length), fmt(d.summary.alerts));
  $("alerts-wrap").classList.toggle("expanded", S.expanded || !!S.query);
  $("viewall-btn").hidden = list.length <= 8 || !!S.query;
  $("alerts-table").querySelector("tbody").innerHTML = shown.map((a) => `<tr class="${S.query ? "hit" : ""}">
    <td class="mono">${esc(a.time ?? "-")}</td>
    <td><span class="badge ${esc(a.severity)}">${esc(lang.sev[a.severity] ?? a.severity)}</span></td>
    <td class="num">${dec(a.risk, 2)}</td>
    <td class="mono">${esc(a.source_ip)}${a.source_port != null ? ":" + esc(a.source_port) : ""}</td>
    <td class="mono">${esc(a.destination_ip)}${a.destination_port != null ? ":" + esc(a.destination_port) : ""}</td>
    <td>${esc(a.protocol)} / ${esc(svcName(a.service))}</td>
    <td><span class="state"><span class="raised">${lang.raised}</span>${out.has(a.source_ip) ? `<span class="outl">${lang.outlierSrc}</span>` : ""}</span></td>
  </tr>`).join("") || `<tr><td colspan="7" class="empty">${S.query ? lang.noMatch : lang.noAlerts}</td></tr>`;
  return list.length;
}

function rateCell(r, cls = "anom") {
  return `<div class="ratecell"><div class="meter"><div class="${cls}" style="width:${100 * r}%"></div></div><span>${pct(r)}</span></div>`;
}

function renderBreakdown() {
  const d = S.data;
  const rows = (arr) => arr.map((x) => `<tr><td>${esc(svcName(x.name))}</td><td class="num">${fmt(x.flows)}</td>
    <td class="num">${fmt(x.anomalies)}</td><td>${rateCell(x.flows ? x.anomalies / x.flows : 0)}</td></tr>`).join("");
  $("proto-table").querySelector("tbody").innerHTML = rows(d.by_protocol);
  $("svc-table").querySelector("tbody").innerHTML = rows(d.by_service);
}

function renderDevices() {
  const dv = S.data.devices, lang = L(), items = dv.items || [];
  $("dev-hint").textContent = lang.devHint(dv.eps ?? "-", dv.min_samples ?? "-",
    dv.silhouette == null ? "-" : dec(dv.silhouette, 2), dv.noise_share == null ? "-" : pct(dv.noise_share));
  const groups = [...new Set(items.map((x) => x.cluster))].sort((a, b) => a - b);
  const gColor = {}; let k = 0;
  groups.forEach((g) => { if (g !== -1) gColor[g] = k++; });
  const datasets = groups.map((g) => {
    const pts = items.filter((x) => x.cluster === g).map((x) => ({ x: x.pc1, y: x.pc2, ip: x.source_ip, ar: x.anomaly_rate, f: x.flows }));
    const hit = (p) => S.query && p.ip.toLowerCase().includes(S.query);
    if (g === -1) return { label: lang.outlierDevices, data: pts, pointStyle: "crossRot", pointRadius: (c) => (hit(c.raw ?? {}) ? 12 : 8),
      borderColor: C.critical, borderWidth: 2.5, backgroundColor: C.critical };
    const i = gColor[g];
    return { label: `${lang.group} ${g}`, data: pts, pointStyle: MARKERS[i % MARKERS.length], pointRadius: (c) => (hit(c.raw ?? {}) ? 11 : 7),
      backgroundColor: CAT[i % CAT.length] + "cc", borderColor: (c) => (hit(c.raw ?? {}) ? "#fff" : CAT[i % CAT.length]), borderWidth: 1.5 };
  });
  draw("scatter", {
    type: "scatter", data: { datasets },
    options: { maintainAspectRatio: false,
      plugins: { legend: { position: "top", align: "start", labels: { usePointStyle: true, color: C.ink, boxWidth: 8, boxHeight: 8 } },
        tooltip: { callbacks: { label: (c) => `${c.raw.ip} · ${lang.flowsN(fmt(c.raw.f))} · ${lang.anomRate} ${pct(c.raw.ar)}` } } },
      scales: { x: { title: { display: true, text: "PC1" } }, y: { title: { display: true, text: "PC2" } } } },
  });

  const rows = [...items].filter((x) => matches(x.source_ip))
    .sort((a, b) => (b.cluster === -1) - (a.cluster === -1) || b.anomaly_rate - a.anomaly_rate);
  $("devices-table").querySelector("tbody").innerHTML = rows.map((x) => `<tr class="${S.query ? "hit" : ""}">
    <td class="mono">${esc(x.source_ip)}</td>
    <td>${x.cluster === -1 ? `<span class="tag-out">${lang.outlier}</span>`
      : `<span class="tag-grp"><i style="background:${CAT[gColor[x.cluster] % CAT.length]}"></i>${lang.group} ${x.cluster}</span>`}</td>
    <td class="num">${fmt(x.flows)}</td><td class="num">${fmt(x.uniq_dst_ips)}</td><td class="num">${fmt(x.uniq_dst_ports)}</td>
    <td>${rateCell(x.anomaly_rate, x.cluster === -1 ? "" : "anom")}</td></tr>`).join("")
    || `<tr><td colspan="6" class="empty">${lang.noMatch}</td></tr>`;
  return rows.length;
}

function renderModel() {
  const m = S.model, lang = L();
  if (!m) return;
  const tm = m.test_metrics || {};
  $("model-sub").textContent = lang.modelSub(fmt(tm.rows));
  const saved = m.saved_at ? new Date(m.saved_at).toLocaleString(loc(), { dateStyle: "medium", timeStyle: "short" }) : "-";
  const kv = [[lang.m.version, `v${m.model_version}`], [lang.m.type, lang.modelTypes[m.model_type] ?? m.model_type],
    [lang.m.trained, m.trained_on ?? "-"], [lang.m.rows, fmt(m.train_rows)], [lang.m.threshold, dec(m.threshold, 4)], [lang.m.saved, saved]];
  $("model-kv").innerHTML = kv.map(([a, b]) => `<dt>${esc(a)}</dt><dd title="${esc(b)}">${esc(b)}</dd>`).join("");
  const bars = [[lang.m.roc, tm.roc_auc, "blue"], [lang.m.pr, tm.pr_auc, "anom"], [lang.m.rec, tm.recall, "ok"], [lang.m.prec, tm.precision, "blue"]];
  $("model-bars").innerHTML = bars.filter(([, v]) => v != null).map(([n, v, c]) => `<div><div class="lbl"><span>${esc(n)}</span><b>${dec(v, 3)}</b></div>
    <div class="meter"><div class="${c}" style="width:${100 * v}%"></div></div></div>`).join("");
}

function renderOps() {
  const lang = L(), m = S.metrics, h = S.health;
  if (m) {
    $("counters").innerHTML = [[lang.c.requests, fmt(m.requests)], [lang.c.flows, fmt(m.flows_scored)], [lang.c.alerts, fmt(m.alerts)],
      [lang.c.uptime, uptime(m.uptime_seconds)]].map(([a, b]) => `<div title="${esc(lang.countersNote)}"><span>${esc(a)}</span><b>${b}</b></div>`).join("");
  }
  const ok = h && h.status === "ok";
  const cls = h ? (ok ? "ok" : "") : "bad";
  const txt = h ? (ok ? lang.healthOk(h.model_version) : lang.healthLoading) : lang.healthDown;
  for (const id of ["side-dot", "top-dot", "m-dot"]) $(id).className = `dot ${S.healthKnown ? cls : ""}`;
  $("m-health").textContent = S.healthKnown ? `${txt}${h ? ` · app v${h.app_version}` : ""}` : lang.loading;
  $("side-health").textContent = S.healthKnown ? (ok ? lang.allOk : txt) : lang.loading;
  $("top-health-txt").textContent = S.healthKnown ? (ok ? lang.online : h ? lang.loading : lang.offline) : lang.loading;
}

// ------------------------------------------------------------------ data ---
async function getJSON(url) { const r = await fetch(url); if (!r.ok) throw new Error(r.status); return r.json(); }

async function loadDashboard() {
  try { S.data = await getJSON("/api/dashboard"); render(); }
  catch { showStatus(L().noData, "error"); }
}
async function loadModel() { try { S.model = await getJSON("/api/model"); renderModel(); } catch { /* shown as "-" */ } }
async function loadOps() {
  const [m, h] = await Promise.allSettled([getJSON("/api/metrics"), getJSON("/api/health")]);
  S.metrics = m.status === "fulfilled" ? m.value : S.metrics;
  S.health = h.status === "fulfilled" ? h.value : null;
  S.healthKnown = true;
  renderOps();
}

// ---------------------------------------------------------------- upload ---
function showStatus(text, kind = "", progress = null) {
  $("status").hidden = false;
  $("status").className = `status-line ${kind}`;
  $("status-txt").textContent = text;
  const bar = $("progress-bar");
  bar.classList.toggle("indet", progress === "indet");
  bar.style.width = progress === "indet" ? "" : `${progress ?? 100}%`;
  bar.style.background = kind === "error" ? C.critical : kind === "done" ? "#2fbf71" : "";
}

$("file").addEventListener("change", () => {
  const f = $("file").files[0];
  $("file-label").textContent = f ? f.name : t("act.choose");
  if (f) showStatus(L().selected(f.name), "", 0);
});

$("upload-form").addEventListener("submit", (e) => {
  e.preventDefault();
  const f = $("file").files[0], lang = L();
  if (!f) { showStatus(lang.chooseFirst, "error", 0); return; }
  const body = new FormData(); body.append("file", f);
  const xhr = new XMLHttpRequest();
  $("analyze-btn").disabled = true;
  xhr.upload.onprogress = (ev) => { if (ev.lengthComputable) {
    const p = Math.round(100 * ev.loaded / ev.total);
    if (p < 100) showStatus(L().uploading(f.name, p), "", p); else showStatus(L().scoring(f.name), "", "indet"); } };
  xhr.upload.onload = () => showStatus(L().scoring(f.name), "", "indet");
  xhr.onload = () => {
    $("analyze-btn").disabled = false;
    let d = null; try { d = JSON.parse(xhr.responseText); } catch { /* non-JSON error */ }
    if (xhr.status >= 200 && xhr.status < 300 && d) {
      S.data = d; render(); loadOps();
      showStatus(L().done(f.name, fmt(d.summary.flows), fmt(d.summary.alerts)), "done", 100);
      loadDashboard();
    } else {
      const msg = d && d.detail ? (typeof d.detail === "string" ? d.detail : JSON.stringify(d.detail)) : `HTTP ${xhr.status}`;
      showStatus(`${L().error}: ${msg}`, "error", 100);
    }
  };
  xhr.onerror = () => { $("analyze-btn").disabled = false; showStatus(`${L().error}: ${L().healthDown}`, "error", 100); };
  xhr.open("POST", "/api/analyze");
  showStatus(lang.uploading(f.name, 0), "", 0);
  xhr.send(body);
});

// ---------------------------------------------------------------- export ---
$("export-btn").addEventListener("click", () => {
  const d = S.data;
  if (!d || !d.alerts.length) { showStatus(L().exportNone, "error", 0); return; }
  const out = outlierSet();
  const cols = ["time", "severity", "risk", "source_ip", "source_port", "destination_ip", "destination_port", "protocol", "service",
    "state", "sbytes", "dbytes", "dur", "flow_id"];
  const q = (v) => { const s = v == null ? "" : String(v); return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s; };
  const lines = [[...cols, "status", "source_is_outlier_device"].join(",")];
  for (const a of d.alerts) lines.push([...cols.map((c) => q(c === "risk" ? Number(a.risk).toFixed(4) : a[c])), "alert_raised", out.has(a.source_ip)].join(","));
  const meta = `# NetGuard AI alert report; source=${(d.source || "").replace(/[\r\n]/g, " ")}; flows=${d.summary.flows}; alerts=${d.summary.alerts}; exported=${new Date().toISOString()}`;
  const blob = new Blob([meta + "\n" + lines.join("\n") + "\n"], { type: "text/csv" });
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = `netguard_alerts_${(d.source || "analysis").replace(/^demo: /, "").replace(/[^\w.-]+/g, "_").replace(/\.(csv|parquet)$/i, "")}.csv`;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
});

// -------------------------------------------------------- search & views ---
$("search").addEventListener("input", (e) => {
  S.query = e.target.value.trim().toLowerCase();
  if (!S.data) return;
  const na = renderAlerts(), nd = renderDevices();
  $("search-count").textContent = S.query ? L().matches(na + nd) : "";
});
$("viewall-btn").addEventListener("click", () => {
  S.expanded = !S.expanded;
  $("viewall-btn").textContent = t(S.expanded ? "alerts.less" : "alerts.viewall");
  renderAlerts();
});
$("donut-seg").addEventListener("click", (e) => {
  const b = e.target.closest("button"); if (!b) return;
  S.dim = b.dataset.dim;
  document.querySelectorAll("#donut-seg button").forEach((x) => x.classList.toggle("on", x === b));
  $("donut-title").textContent = t(`donut.title.${S.dim}`);
  if (S.data) renderDonut();
});

// sidebar navigation: smooth scroll + highlight of the visible section
const navTargets = { dashboard: "dashboard", alerts: "alerts", traffic: "traffic", devices: "devices", model: "model" };
document.querySelectorAll(".nav[data-section]").forEach((a) => a.addEventListener("click", (e) => {
  e.preventDefault();
  const id = navTargets[a.dataset.section];
  if (id === "alerts" && !S.expanded && S.data) $("viewall-btn").click();
  const el = $(id);
  window.scrollTo({ top: id === "dashboard" ? 0 : el.getBoundingClientRect().top + window.scrollY - 78, behavior: "smooth" });
  setActive(a.dataset.section);
  $("sidebar").classList.remove("open");
}));
function setActive(sec) { document.querySelectorAll(".nav[data-section]").forEach((x) => x.classList.toggle("active", x.dataset.section === sec)); }
window.addEventListener("scroll", () => {
  let cur = "dashboard";
  for (const sec of ["traffic", "alerts", "model", "devices"]) {
    const el = $(navTargets[sec]);
    if (el.getBoundingClientRect().top < window.innerHeight * 0.35) cur = sec;
  }
  if (window.scrollY < 40) cur = "dashboard";
  setActive(cur);
}, { passive: true });
$("menu-btn").addEventListener("click", () => $("sidebar").classList.toggle("open"));

// ------------------------------------------------------------------ boot ---
applyLang();
loadDashboard();
loadModel();
loadOps();
setInterval(loadOps, 15000);
