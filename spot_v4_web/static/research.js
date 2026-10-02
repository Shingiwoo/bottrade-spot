"use strict";

let payload = null;
let evidencePayload = null;
let refreshInFlight = false;
let refreshTimer = null;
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

function evidencePill(value, kind="health") {
  const s = String(value || "UNKNOWN");
  let cls = "low";
  if (kind === "health") {
    if (s === "FRESH") cls = "early";
    else if (s === "BROKEN") cls = "hot";
    else if (s === "STALE") cls = "discovery";
  } else if (kind === "maturity") {
    if (s === "READY_FOR_EVALUATION") cls = "early";
    else if (s === "NEAR_REVIEW") cls = "discovery";
    else if (s === "REVIEWED_WAIT_MORE") cls = "low";
  } else if (kind === "governance") {
    if (s === "READY_FOR_REVIEW") cls = "early";
    else if (s === "WAIT_DEPENDENCY") cls = "hot";
  }
  return `<span class="pill ${cls}">${esc(s)}</span>`;
}

function projectStatusPill(status) {
  const s = String(status || "UNKNOWN");
  const labels = {
    DONE: "DONE",
    ACTIVE_COLLECTING: "ACTIVE / COLLECTING",
    WAIT_SAMPLE: "WAIT SAMPLE",
    WAIT_MORE: "WAIT MORE",
    PRECALIBRATION: "PRECALIBRATION",
    PENDING: "PENDING",
    RETIRED: "RETIRED",
    FINAL_UI: "FINAL UI"
  };
  return '<span class="project-state ' + s.toLowerCase().replaceAll("_","-") + '">' + esc(labels[s] || s) + '</span>';
}

function renderProjectProgress() {
  const progress = evidencePayload?.project_progress;
  if (!progress) {
    $("projectProgressRows").innerHTML =
      '<tr><td colspan="5" class="loading">Project progress belum tersedia.</td></tr>';
    $("consumedPlanFocus").innerHTML =
      '<div class="loading">Runtime focus belum tersedia.</div>';
    return;
  }
  const counts = progress.counts || {};
  $("progressDone").textContent = counts.DONE ?? 0;
  $("progressActive").textContent = counts.ACTIVE_COLLECTING ?? 0;
  $("progressWaitSample").textContent = counts.WAIT_SAMPLE ?? 0;
  $("progressPrecalibration").textContent = counts.PRECALIBRATION ?? 0;
  $("progressPending").textContent = counts.PENDING ?? 0;
  $("progressFinalUi").textContent = counts.FINAL_UI ?? 0;

  const focus = progress.runtime_focus || {};
  $("consumedPlanFocus").innerHTML =
    '<div><span class="project-focus-label">FAST Consumed Plan Requalification</span>' +
    projectStatusPill("ACTIVE_COLLECTING") + '</div>' +
    '<div class="project-focus-stats">' +
      '<span>Deploy <b class="mono">' + esc(String(focus.deploy_sha || "—").slice(0,10)) + '</b></span>' +
      '<span>Registered <b>' + fmtNumber(focus.registered) + '</b></span>' +
      '<span>Frozen <b>' + fmtNumber(focus.frozen) + '</b></span>' +
      '<span>Open <b>' + fmtNumber(focus.open) + '</b></span>' +
      '<span>TP1_FIRST <b>' + fmtNumber(focus.tp1_first) + '</b></span>' +
      '<span>STOP_FIRST <b>' + fmtNumber(focus.stop_first) + '</b></span>' +
      '<span>Decisive <b>' + fmtNumber(focus.decisive) + '</b></span>' +
    '</div>' +
    '<div class="project-focus-gates">' +
      '<span>Validation ' + projectStatusPill(focus.validation_status || "WAIT_SAMPLE") + '</span>' +
      '<span>Promotion <b>' + esc(focus.promotion_status || "NOT_ELIGIBLE_YET") + '</b></span>' +
    '</div>';

  $("projectProgressRows").innerHTML = (progress.items || []).map(row =>
    '<tr>' +
      '<td class="project-progress-name"><strong>' + esc(row.label || row.key) +
      '</strong><small>' + esc(row.key || "") + '</small></td>' +
      '<td>' + projectStatusPill(row.status) + '</td>' +
      '<td>' + esc(row.current || "—") + '</td>' +
      '<td><strong>' + esc(row.next_action || "—") + '</strong></td>' +
      '<td class="mono project-progress-source">' + esc(row.source || "—") + '</td>' +
    '</tr>'
  ).join("") || '<tr><td colspan="5" class="loading">Roadmap belum tersedia.</td></tr>';
}

function filteredEvidence() {
  const rows = evidencePayload?.items || [];
  const health = $("evidenceHealthFilter").value;
  const maturity = $("evidenceMaturityFilter").value;
  const scope = $("evidenceScopeFilter").value;
  return rows.filter(row => health === "all" || row.technical_health === health)
    .filter(row => maturity === "all" || row.maturity === maturity)
    .filter(row => scope === "all" || row.scope === scope);
}

function renderEvidenceOverview() {
  const counts = evidencePayload?.counts || {};
  $("evidenceTotal").textContent = counts.total ?? "—";
  $("evidenceFresh").textContent = counts.fresh ?? "—";
  $("evidenceBroken").textContent = counts.broken ?? "—";
  $("evidenceReady").textContent = counts.ready_for_review ?? "—";
  $("evidenceWait").textContent = counts.wait_dependency ?? "—";
  $("evidenceAutoPromotion").textContent =
    evidencePayload?.automatic_promotion === false ? "OFF" : "UNKNOWN";
}

function attentionEvidence() {
  return (evidencePayload?.items || []).filter(row =>
    row.technical_health === "BROKEN"
    || row.technical_health === "STALE"
    || row.governance_state === "WAIT_DEPENDENCY"
    || row.governance_state === "READY_FOR_REVIEW"
  );
}

function renderEvidenceAttention() {
  const rows = attentionEvidence();
  const badge = $("evidenceAttentionBadge");
  badge.className = "pill " + (rows.some(r => r.technical_health === "BROKEN") ? "hot" : rows.length ? "discovery" : "early");
  badge.textContent = rows.length ? `${rows.length} NEED ATTENTION` : "CLEAR";
  $("evidenceAttention").innerHTML = rows.map(row => `
    <article class="evidence-attention-card">
      <div class="evidence-attention-top">
        <strong>${esc(row.label || row.evidence_id)}</strong>
        ${evidencePill(row.technical_health, "health")}
      </div>
      <div class="evidence-attention-meta">
        ${evidencePill(row.maturity, "maturity")}
        ${evidencePill(row.governance_state, "governance")}
      </div>
      <p>${esc(row.purpose || "—")}</p>
      <div class="evidence-next"><span>Next</span><b>${esc(row.next_action || "WAIT")}</b></div>
      ${row.health_reason ? `<small>${esc(row.health_reason)}</small>` : ""}
    </article>
  `).join("") || '<div class="muted evidence-empty">Tidak ada evidence yang membutuhkan perhatian.</div>';
}

function renderEvidenceQueue() {
  const rows = filteredEvidence();
  $("evidenceRows").innerHTML = rows.map(row => {
    const ready = row.review_ready === true ? "YES · REVIEW" : "NO";
    return `<tr>
      <td class="evidence-name"><strong>${esc(row.label || row.evidence_id)}</strong><small>${esc(row.purpose || "—")}</small></td>
      <td>${esc(row.scope || "—")}</td>
      <td>${evidencePill(row.technical_health, "health")}</td>
      <td>${evidencePill(row.maturity, "maturity")}</td>
      <td>${evidencePill(row.governance_state, "governance")}</td>
      <td>${fmtNumber(row.sample_count)}</td>
      <td>${row.required_decisive != null ? `${fmtNumber(row.decisive_count)} / ${fmtNumber(row.required_decisive)}` : fmtNumber(row.decisive_count)}</td>
      <td>${esc(row.maturity_horizon || "—")}${row.mature_count != null ? ` · n=${fmtNumber(row.mature_count)}` : ""}</td>
      <td>${localTime(row.last_sample_at || row.last_evaluation_at)}</td>
      <td><span class="pill ${row.review_ready ? "early" : "low"}">${ready}</span></td>
      <td class="evidence-next-cell"><strong>${esc(row.next_action || "WAIT")}</strong>${row.promotion_ready ? '<small class="neg">promotion_ready=true</small>' : '<small>promotion_ready=false</small>'}</td>
    </tr>`;
  }).join("") || '<tr><td colspan="11" class="loading">Tidak ada evidence yang cocok dengan filter.</td></tr>';
}

function renderEvidence() {
  if (!evidencePayload) {
    $("evidenceRows").innerHTML = '<tr><td colspan="11" class="loading">Evidence API tidak tersedia.</td></tr>';
    $("evidenceAttention").innerHTML = '<div class="loading">Evidence API tidak tersedia.</div>';
    return;
  }
  renderEvidenceOverview();
  renderEvidenceAttention();
  renderEvidenceQueue();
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

function filteredComparisonCohort() {
  const rows = payload?.predicted_vs_actual?.rows || [];
  const lane = $("laneFilter").value;
  const maturity = $("maturityFilter").value;
  return rows.filter(row => lane === "all" || row.lane === lane)
    .filter(row => {
      const actual = row.actual || {};
      if (maturity === "all") return true;
      if (maturity === "mature") return actual.mature_complete === true;
      if (maturity === "no_overlap") return actual.available === false;
      if (maturity === "partial") return actual.available === true && actual.mature_complete !== true;
      return true;
    });
}

function filteredComparisons() {
  const limit = Number($("rowLimit").value || 50);
  return filteredComparisonCohort().slice(0, limit);
}

function casesHit(actual) {
  if (!actual?.mature_complete) return "—";
  const labels = [];
  if (actual.base_hit) labels.push("BASE");
  if (actual.primary_hit) labels.push("PRIMARY");
  if (actual.stretch_hit) labels.push("STRETCH");
  return labels.length ? labels.join(" + ") : "NONE";
}

function median(values) {
  const xs = values.filter(Number.isFinite).sort((a,b) => a-b);
  if (!xs.length) return null;
  const mid = Math.floor(xs.length / 2);
  return xs.length % 2 ? xs[mid] : (xs[mid - 1] + xs[mid]) / 2;
}

function renderComparisonSummary() {
  const cohort = filteredComparisonCohort();
  const selectedLane = $("laneFilter").value;
  const lanes = selectedLane === "all" ? ["FAST","MEDIUM","SWING"] : [selectedLane];
  const cards = lanes.map(lane => {
    const laneRows = cohort.filter(row => row.lane === lane);
    const matureRows = laneRows.filter(row => row.actual?.mature_complete === true);
    const base = matureRows.filter(row => row.actual?.base_hit === true).length;
    const primary = matureRows.filter(row => row.actual?.primary_hit === true).length;
    const stretch = matureRows.filter(row => row.actual?.stretch_hit === true).length;
    return `<div class="research-comparison-card">
      <span class="lane-badge ${laneClass(lane)}">${lane}</span>
      <div><b>Mature ${matureRows.length}</b></div>
      <small>Base ${base} · Primary ${primary} · Stretch ${stretch}</small>
    </div>`;
  }).join("");
  const errors = cohort
    .filter(row => row.actual?.mature_complete === true)
    .map(row => Number(row.actual?.prediction_error_pp));
  $("comparisonSummary").innerHTML = cards + `
    <div class="research-comparison-card">
      <span class="muted">Median Primary Error</span>
      <div><b>${fmtPct(median(errors),2)}</b></div>
      <small>Filtered mature cohort · sebelum row limit</small>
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
  renderEvidence();
  renderProjectProgress();
  renderMetrics();
  renderA1();
  renderA2();
  renderA3();
  renderComparisonSummary();
  renderComparisons();
  renderProvenance();
  $("researchWatermark").textContent = `A2 evaluated ${localTime(payload.a2?.evaluated_at)} · served ${localTime(payload.ui?.served_at_utc)}`;
}

function scheduleRefresh() {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = setTimeout(() => {
    if (!document.hidden) void load();
  }, 60000);
}

async function load() {
  if (refreshInFlight) return;
  refreshInFlight = true;
  try {
    const [researchResponse, evidenceResponse] = await Promise.all([
      fetch("/api/research/latest", {cache:"no-store"}),
      fetch("/api/v2/research/evidence", {cache:"no-store"}),
    ]);
    if (!researchResponse.ok) {
      const detail = await researchResponse.json().catch(() => ({}));
      throw new Error(detail.detail || "research unavailable");
    }
    if (!evidenceResponse.ok) {
      const detail = await evidenceResponse.json().catch(() => ({}));
      throw new Error(detail.detail || "evidence registry unavailable");
    }
    payload = await researchResponse.json();
    evidencePayload = await evidenceResponse.json();
    const status = payload.ui?.status || "UNKNOWN";
    const counts = evidencePayload.counts || {};
    $("researchStatus").textContent =
      `${status} · Evidence ${counts.total ?? "—"} · broken ${counts.broken ?? "—"} · review ${counts.ready_for_review ?? "—"} · authority NONE`;
    render();
  } catch (err) {
    payload = null;
    evidencePayload = null;
    $("researchStatus").textContent = `Research/Evidence data unavailable · ${err?.message || "unknown error"}`;
    render();
  } finally {
    refreshInFlight = false;
    scheduleRefresh();
  }
}

["laneFilter","maturityFilter","rowLimit"].forEach(id => $(id).addEventListener("change", renderComparisons));
["evidenceHealthFilter","evidenceMaturityFilter","evidenceScopeFilter"].forEach(
  id => $(id).addEventListener("change", renderEvidenceQueue)
);
$("refresh").addEventListener("click", () => void load());
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    if (refreshTimer) clearTimeout(refreshTimer);
    refreshTimer = null;
  } else {
    void load();
  }
});
window.addEventListener("pagehide", () => {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = null;
});

void load();
