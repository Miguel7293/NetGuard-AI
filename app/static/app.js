// NetGuard AI dashboard
const C = { s1: "#257de0", s2: "#f47230", s3: "#00b894", ink2: "#666666", grid: "#e7e7e7",
  warning: "#fbb315", serious: "#f18a59", critical: "#dc3c3d" };
const SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"];
const MARKERS = ["circle", "rect", "triangle", "rectRot", "star", "crossRot", "rectRounded", "line"];
Chart.defaults.font.family = "Segoe UI, system-ui, sans-serif";
Chart.defaults.font.size = 11;
Chart.defaults.color = C.ink2;
Chart.defaults.borderColor = C.grid;

const charts = {};
const $ = (id) => document.getElementById(id);
const fmt = (n) => Number(n).toLocaleString("en-US");
const pct = (x) => (x == null ? "-" : (100 * x).toFixed(1) + "%");
const bytes = (b) => { const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0; while (b >= 1024 && i < 4) { b /= 1024; i++; } return b.toFixed(1) + " " + u[i]; };
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

function draw(id, config) {
  if (charts[id]) charts[id].destroy();
  charts[id] = new Chart($(id), config);
}

function render(d) {
  const s = d.summary;
  $("source").textContent = d.source || "-";
  $("k-flows").textContent = fmt(s.flows);
  $("k-alerts").textContent = fmt(s.alerts);
  $("k-rate").textContent = pct(s.alert_rate) + " of flows";
  $("k-devices").textContent = fmt(s.devices);
  $("k-groups").textContent = d.devices.n_clusters + " behaviour groups";
  $("k-outliers").textContent = fmt(s.outlier_devices);
  $("k-bytes").textContent = bytes(s.bytes_total);
  if (s.labelled) {
    $("k-label-box").hidden = false;
    $("k-recall").textContent = pct(s.labelled.recall);
    $("k-precision").textContent = `recall · precision ${pct(s.labelled.precision)} (${fmt(s.labelled.detected)}/${fmt(s.labelled.attacks)} attacks)`;
  } else { $("k-label-box").hidden = true; }
  if (d.model) {
    $("model-badge").textContent = `Model v${d.model.version} · ${d.model.type.replace("_", " ")} · ROC-AUC ${(d.model.test_metrics.roc_auc ?? 0).toFixed(3)}`;
  }

  // timeline: stacked bars (same unit: flows)
  draw("timeline", {
    type: "bar",
    data: {
      labels: d.timeline.map((t) => t.time.slice(11)),
      datasets: [
        { label: "normal flows", data: d.timeline.map((t) => t.flows - t.anomalies), backgroundColor: C.s1, borderRadius: 2, borderSkipped: "start" },
        { label: "anomalous flows", data: d.timeline.map((t) => t.anomalies), backgroundColor: C.s2, borderRadius: 2, borderSkipped: "start" },
      ],
    },
    options: { maintainAspectRatio: false, interaction: { mode: "index", intersect: false },
      scales: { x: { stacked: true, grid: { display: false } }, y: { stacked: true, title: { display: true, text: "flows" } } },
      plugins: { legend: { position: "top", align: "end" } } },
  });

  // severity (status colors + labels)
  const sev = ["medium", "high", "critical"];
  draw("severity", {
    type: "bar",
    data: { labels: sev.map((x) => x[0].toUpperCase() + x.slice(1)),
      datasets: [{ data: sev.map((x) => s.severity[x]), backgroundColor: [C.warning, C.serious, C.critical], borderRadius: 4 }] },
    options: { maintainAspectRatio: false, plugins: { legend: { display: false } },
      scales: { x: { grid: { display: false } }, y: { title: { display: true, text: "alerts" } } } },
  });

  // anomaly share by service
  const svc = d.by_service.filter((x) => x.flows > 0);
  draw("services", {
    type: "bar",
    data: { labels: svc.map((x) => x.name === "-" ? "(none)" : x.name),
      datasets: [{ label: "anomaly share", data: svc.map((x) => x.anomalies / x.flows), backgroundColor: C.s2, borderRadius: 4 }] },
    options: { indexAxis: "y", maintainAspectRatio: false, plugins: { legend: { display: false },
      tooltip: { callbacks: { label: (c) => `${pct(c.raw)} of ${fmt(svc[c.dataIndex].flows)} flows` } } },
      scales: { x: { max: 1, ticks: { callback: (v) => (v * 100) + "%" } }, y: { grid: { display: false } } } },
  });

  // device groups scatter
  const items = d.devices.items || [];
  const groups = [...new Set(items.map((x) => x.cluster))].sort((a, b) => a - b);
  let k = 0;
  const datasets = groups.map((g) => {
    const pts = items.filter((x) => x.cluster === g).map((x) => ({ x: x.pc1, y: x.pc2, ip: x.source_ip, ar: x.anomaly_rate }));
    if (g === -1) return { label: "outlier devices", data: pts, pointStyle: "crossRot", pointRadius: 8, borderColor: C.critical, borderWidth: 2.5, backgroundColor: C.critical };
    const i = k++;
    return { label: `group ${g}`, data: pts, pointStyle: MARKERS[i % 8], pointRadius: 7, backgroundColor: SERIES[i % 8], borderColor: "#fff", borderWidth: 2 };
  });
  $("devices-hint").textContent = `Hosts grouped by communication pattern (PCA projection). DBSCAN eps=${d.devices.eps ?? "-"}, min_samples=${d.devices.min_samples ?? "-"}, silhouette=${d.devices.silhouette ?? "-"}.`;
  draw("devices", {
    type: "scatter", data: { datasets },
    options: { maintainAspectRatio: false, plugins: { legend: { position: "right", labels: { usePointStyle: true } },
      tooltip: { callbacks: { label: (c) => `${c.raw.ip} · anomaly rate ${pct(c.raw.ar)}` } } },
      scales: { x: { title: { display: true, text: "PC1" } }, y: { title: { display: true, text: "PC2" } } } },
  });

  // devices table
  const devRows = [...items].sort((a, b) => (a.cluster === -1 ? -1 : 0) - (b.cluster === -1 ? -1 : 0) || b.anomaly_rate - a.anomaly_rate);
  $("devices-table").querySelector("tbody").innerHTML = devRows.map((x) => `<tr>
    <td>${esc(x.source_ip)}</td><td>${x.cluster === -1 ? '<span class="tag-outlier">&#9888; outlier</span>' : "group " + x.cluster}</td>
    <td class="num">${fmt(x.flows)}</td><td class="num">${fmt(x.uniq_dst_ips)}</td><td class="num">${fmt(x.uniq_dst_ports)}</td>
    <td class="num">${pct(x.anomaly_rate)}</td></tr>`).join("");

  // alerts table
  $("alerts-table").querySelector("tbody").innerHTML = d.alerts.slice(0, 100).map((a) => `<tr>
    <td>${esc(a.time ?? "-")}</td><td><span class="sev ${a.severity}">${a.severity}</span></td><td class="num">${a.risk.toFixed(2)}</td>
    <td>${esc(a.source_ip)}:${esc(a.source_port ?? "")}</td><td>${esc(a.destination_ip)}:${esc(a.destination_port ?? "")}</td>
    <td>${esc(a.protocol)}</td><td>${esc(a.service)}</td><td>${esc(a.state)}</td>
    <td class="num">${fmt(a.sbytes)}</td><td class="num">${fmt(a.dbytes)}</td></tr>`).join("") || '<tr><td colspan="10">No alerts.</td></tr>';
}

async function load() {
  const r = await fetch("/api/dashboard");
  if (r.ok) render(await r.json());
  else $("status").textContent = "No analysis yet - upload a flow log file.";
}

$("upload-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const f = $("file").files[0];
  if (!f) { $("status").textContent = "Choose a CSV or Parquet file first."; return; }
  const body = new FormData(); body.append("file", f);
  $("analyze-btn").disabled = true; $("status").className = "status"; $("status").textContent = `Analyzing ${f.name}...`;
  try {
    const r = await fetch("/api/analyze", { method: "POST", body });
    const d = await r.json();
    if (!r.ok) throw new Error(d.detail || r.statusText);
    await load();
    $("status").textContent = `${f.name}: ${fmt(d.summary.flows)} flows analyzed, ${fmt(d.summary.alerts)} alerts.`;
  } catch (err) {
    $("status").className = "status error"; $("status").textContent = "Error: " + err.message;
  } finally { $("analyze-btn").disabled = false; }
});
$("file").addEventListener("change", () => { const f = $("file").files[0]; if (f) $("status").textContent = `Selected: ${f.name}`; });
load();
