"use strict";

let payload = null;
let refreshInFlight = false;
const $ = id => document.getElementById(id);

function esc(value) {
  return String(value == null ? "" : value)
    .replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;")
    .replaceAll('"',"&quot;").replaceAll("'","&#039;");
}

function fmtPct(value, digits=1) {
  if (value === null || value === undefined || value === "") return "—";
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return `${n > 0 ? "+" : ""}${n.toFixed(digits)}%`;
}

function fmtNumber(value, digits=0) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return n.toFixed(digits);
}

function localTime(value) {
  if (!value) return "—";
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("id-ID", {
    timeZone: "Asia/Jakarta",
    day: "2-digit", month: "2-digit", year: "numeric",
    hour: "2-digit", minute: "2-digit", second: "2-digit"
  }) + " WIB";
}

function ageText(seconds) {
  const s = Number(seconds);
  if (!Number.isFinite(s)) return "—";
  const min = Math.max(0, Math.floor(s / 60));
  if (min < 60) return `${min}m`;
  const hours = Math.floor(min / 60);
  const mins = min % 60;
  return `${hours}j ${String(mins).padStart(2,"0")}m`;
}

function laneClass(lane) {
  const v = String(lane || "").toLowerCase();
  return ["fast","medium","swing"].includes(v) ? v : "unknown";
}

function statusPill(status) {
  const s = String(status || "UNKNOWN");
  let cls = "low";
  if (s === "MATURE_COMPLETE" || s === "PASS" || s === "FRESH") cls = "early";
  else if (s === "PARTIAL") cls = "discovery";
  else if (s.includes("ERROR") || s.includes("INCOMPLETE")) cls = "hot";
  return `<span class="pill ${cls}">${esc(s)}</span>`;
}

function renderA1() {
  const root = $("a1Cards");
  const lanes = payload?.a1?.lanes || [];
  root.innerHTML = lanes.map(item => `
    <article class="research-lane-card">
      <span class="lane-badge ${laneClass(item.lane)}">${esc(item.lane)}</span>
      <strong>${esc(item.capture_horizon || "—")}</strong>
      <div>Objective ~${esc(item.research_objective_pct || "—")}%</div>
      <small>Research objective · not fixed TP</small>
    </article>
  `).join("") || '<div class="loading">A1 contract tidak tersedia.</div>';
}

function horizonOrder() {
  return ["1h","3h","6h","12h","24h","48h","72h","5d","7d"];
}

function renderA2() {
  const a2 = payload?.a2 || {};
  const horizons = a2.horizons || {};
  $("a2HorizonRows").innerHTML = horizonOrder().map(key => {
    const h = horizons[key] || {};
    return `<tr>
      <td><strong>${esc(key.toUpperCase())}</strong></td>
      <td>${fmtNumber(h.mature_complete)}</td>
      <td>${fmtNumber(h.partial)}</td>
      <td>${fmtNumber(h.mature_incomplete)}</td>
      <td class="pos">${fmtPct(h.median_mfe_pct,2)}</td>
      <td class="neg">${fmtPct(h.median_mae_pct,2)}</td>
    </tr>`;
  }).join("");

  const thresholds = a2.thresholds || {};
  const keys = ["plus_4pct","plus_10pct","plus_20pct","plus_30pct","plus_50pct","plus_80pct","plus_100pct","plus_150pct","plus_300pct","plus_500pct"];
  $("a2Thresholds").innerHTML = keys.map(key => {
    const t = thresholds[key] || {};
    const label = key.replace("plus_","+").replace("pct","%");
    return `<span class="research-stat-chip"><b>${esc(label)}</b> hit ${fmtNumber(t.hit)} · pending ${fmtNumber(t.pending_7d)}</span>`;
  }).join("");

  const attempt = a2.refresh_attempt || {};
  const badge = $("a2RefreshBadge");
  badge.className = "pill " + (attempt.status === "PASS" ? "early" : "hot");
  badge.textContent = attempt.status || "UNKNOWN";
}

function counterChips(target, values) {
  const entries = Object.entries(values || {}).sort((a,b) => String(a[0]).localeCompare(String(b[0])));
  $(target).innerHTML = entries.map(([key,value]) =>
    `<span class="research-stat-chip"><b>${esc(key)}</b> ${fmtNumber(value)}</span>`
  ).join("") || '<span class="muted">Belum ada evidence.</span>';
}

function renderA3() {
  const a3 = payload?.a3 || {};
  const s = a3.summary || {};
  $("medianBase").textContent = fmtPct(s.median_base_case_pct,2);
  $("medianPrimary").textContent = fmtPct(s.median_primary_case_pct,2);
  $("medianStretch").textContent = fmtPct(s.median_stretch_case_pct,2);
  const quality = s.evidence_quality_counts || {};
  $("evidenceQuality").textContent = Object.entries(quality).map(([k,v]) => `${k} ${v}`).join(" · ") || "—";
  $("calibrationStatus").textContent = a3.historically_calibrated ? "CALIBRATED" : "NOT CALIBRATED";
  counterChips("continuationStates", s.continuation_state_counts);
  counterChips("magnitudeCandidates", s.magnitude_candidate_occurrences);
}

function filteredComparisons() {
  const rows = payload?.predicted_vs_actual?.rows || [];
  const lane = $("laneFilter").value;
  const maturity = $("maturityFilter").value;
  const limit = Number($("rowLimit").value || 50);
  return rows.filter(row => lane === "all" || row.lane === lane)
    .filter(row => {
      const actual = row.actual || {};
      if (maturity === "all") return true;
      if (maturity === "mature") return actual.mature_complete === true;
      if (maturity === "no_overlap") return actual.available === false;
      if (maturity === "partial") return actual.available === true && actual.mature_complete !== true;
      return true;
    })
    .slice(0, limit);
}

function casesHit(actual) {
  if (!actual?.mature_complete) return "—";
  const labels = [];
  if (actual.base_hit) labels.push("BASE");
  if (actual.primary_hit) labels.push("PRIMARY");
  if (actual.stretch_hit) labels.push("STRETCH");
  return labels.length ? labels.join(" + ") : "NONE";
}

function renderComparisonSummary() {
  const s = payload?.predicted_vs_actual?.summary || {};
  const hits = s.hit_counts || {};
  const lanes = ["FAST","MEDIUM","SWING"];
  $("comparisonSummary").innerHTML = lanes.map(lane => {
    const mature = Number(hits[`${lane}:mature`] || 0);
    const base = Number(hits[`${lane}:base`] || 0);
    const primary = Number(hits[`${lane}:primary`] || 0);
    const stretch = Number(hits[`${lane}:stretch`] || 0);
    return `<div class="research-comparison-card">
      <span class="lane-badge ${laneClass(lane)}">${lane}</span>
      <div><b>Mature ${mature}</b></div>
      <small>Base ${base} · Primary ${primary} · Stretch ${stretch}</small>
    </div>`;
  }).join("") + `
    <div class="research-comparison-card">
      <span class="muted">Median Primary Error</span>
      <div><b>${fmtPct(s.median_primary_error_pp_mature,2)}</b></div>
      <small>Mature rows only</small>
    </div>`;
}

function renderComparisons() {
  const rows = filteredComparisons();
  $("comparisonRows").innerHTML = rows.map(row => {
    const actual = row.actual || {};
    const err = Number(actual.prediction_error_pp);
    const errClass = Number.isFinite(err) ? (err >= 0 ? "pos" : "neg") : "";
    return `<tr>
      <td class="coin">${esc(row.symbol || "—")}</td>
      <td><span class="lane-badge ${laneClass(row.lane)}">${esc(row.lane || "—")}</span></td>
      <td>${localTime(row.decision_at)}</td>
      <td>${esc(row.expected_window || "—")}</td>
      <td>${fmtPct(row.base_case_pct,1)}</td>
      <td><strong>${fmtPct(row.primary_case_pct,1)}</strong></td>
      <td>${fmtPct(row.stretch_case_pct,1)}</td>
      <td>${esc(row.evidence_quality || "—")}</td>
      <td>${esc(row.continuation_state || "—")}</td>
      <td>${esc(actual.endpoint || "—")}</td>
      <td>${statusPill(actual.state)}</td>
      <td class="pos">${fmtPct(actual.mfe_pct,1)}</td>
      <td class="neg">${fmtPct(actual.mae_pct,1)}</td>
      <td class="${errClass}">${fmtPct(actual.prediction_error_pp,1)}</td>
      <td>${esc(casesHit(actual))}</td>
      <td class="mono">${esc(row.signal_id || "—")}</td>
    </tr>`;
  }).join("") || '<tr><td colspan="16" class="loading">Tidak ada row yang cocok dengan filter.</td></tr>';
}

function renderProvenance() {
  $("a2Digest").textContent = payload?.a2?.dataset_sha256 || "—";
  $("a3Digest").textContent = payload?.a3?.dataset_sha256 || "—";
  $("f1Digest").textContent = payload?.a3?.source_f1_dataset_sha256 || "—";
  $("authority").textContent = payload?.ui?.decision_authority || "—";
  $("marketFetch").textContent = payload?.ui?.market_fetch === false ? "NO" : "UNKNOWN";
  $("legacyFallback").textContent = payload?.ui?.legacy_fallback === false ? "NO" : "UNKNOWN";
}

function renderMetrics() {
  const comparison = payload?.predicted_vs_actual?.summary || {};
  const mature = Object.entries(comparison.hit_counts || {})
    .filter(([key]) => key.endsWith(":mature"))
    .reduce((sum,[,value]) => sum + Number(value || 0), 0);
  $("metricStatus").textContent = payload?.ui?.status || "—";
  $("metricA2Rows").textContent = payload?.a2?.dataset_row_count ?? "—";
  $("metricPredictions").textContent = comparison.prediction_rows ?? "—";
  $("metricOverlap").textContent = comparison.overlap_rows ?? "—";
  $("metricMature").textContent = mature;
  $("metricAge").textContent = ageText(payload?.ui?.a2_age_seconds);
}

function render() {
  if (!payload) {
    $("comparisonRows").innerHTML = '<tr><td colspan="16" class="loading">Research API tidak tersedia.</td></tr>';
    return;
  }
  renderMetrics();
  renderA1();
  renderA2();
  renderA3();
  renderComparisonSummary();
  renderComparisons();
  renderProvenance();
  $("researchWatermark").textContent = `A2 evaluated ${localTime(payload.a2?.evaluated_at)} · served ${localTime(payload.ui?.served_at_utc)}`;
}

async function load() {
  if (refreshInFlight) return;
  refreshInFlight = true;
  try {
    const response = await fetch("/api/research/latest", {cache:"no-store"});
    if (!response.ok) {
      const detail = await response.json().catch(() => ({}));
      throw new Error(detail.detail || "research unavailable");
    }
    payload = await response.json();
    const status = payload.ui?.status || "UNKNOWN";
    $("researchStatus").textContent =
      `${status} · A2 ${payload.a2?.dataset_row_count ?? "—"} rows · A3 ${payload.a3?.summary?.row_count ?? "—"} predictions · authority NONE`;
    render();
  } catch (err) {
    payload = null;
    $("researchStatus").textContent = `Research data unavailable · ${err?.message || "unknown error"}`;
    render();
  } finally {
    refreshInFlight = false;
  }
}

["laneFilter","maturityFilter","rowLimit"].forEach(id => $(id).addEventListener("change", renderComparisons));
$("refresh").addEventListener("click", load);

load();
setInterval(load, 60000);
