"use strict";

const $ = id => document.getElementById(id);
let payload = null;
let currentPage = 1;
let selectedSymbol = null;
let refreshInFlight = false;
let detailInFlight = false;
let refreshTimer = null;

function esc(v) {
  return String(v == null ? "" : v)
    .replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;")
    .replaceAll('"',"&quot;").replaceAll("'","&#039;");
}

function pct(v, digits=2) {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  if (!Number.isFinite(n)) return "—";
  return (n > 0 ? "+" : "") + n.toFixed(digits) + "%";
}

function num(v, digits=2) {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  return Number.isFinite(n) ? n.toFixed(digits) : "—";
}

function localTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("id-ID", {
    timeZone:"Asia/Jakarta",
    month:"2-digit", day:"2-digit",
    hour:"2-digit", minute:"2-digit", second:"2-digit"
  }) + " WIB";
}

function stateClass(state) {
  return "sonar-state " + String(state || "normal").toLowerCase();
}

function query() {
  return new URLSearchParams({
    page: String(currentPage),
    page_size: $("pageSize").value || "25",
    state: $("stateFilter").value || "all",
    min_score: $("scoreFilter").value || "0",
    pulse_only: $("pulseFilter").value === "pulse" ? "true" : "false"
  });
}

function renderMetrics() {
  const s = payload && payload.summary;
  if (!s) {
    ["mTotal","mWatch","mBuilding","mArmed","mIgnition","mQualified","mPulseRegistrations","mUniqueOpportunities","mDecisionSamples","mResolved180","mCalibration"]
      .forEach(id => $(id).textContent = "—");
    return;
  }
  $("mTotal").textContent = s.total ?? "—";
  $("mWatch").textContent = s.watch ?? "—";
  $("mBuilding").textContent = s.building ?? "—";
  $("mArmed").textContent = s.armed ?? "—";
  $("mIgnition").textContent = s.ignition ?? "—";
  $("mQualified").textContent = s.pulse_qualified ?? "—";
  $("mPulseRegistrations").textContent = s.forward?.pulse_registrations ?? "—";
  $("mUniqueOpportunities").textContent = s.forward?.unique_opportunities ?? "—";
  $("mDecisionSamples").textContent = s.decision_forward?.registered_episodes ?? "—";
  $("mResolved180").textContent = s.decision_forward?.resolved_180m ?? s.forward?.resolved_180m ?? "—";
  const calibration = s.decision_forward?.calibration_cohort || {};
  $("mCalibration").textContent = calibration.actionable_resolved_180m ?? "—";
  $("mCalibration").title = s.decision_calibration_version || "Current calibration cohort";
}

function renderRows() {
  const tbody = $("sonarRows");
  renderMetrics();
  if (!payload) {
    tbody.innerHTML = '<tr><td colspan="15" class="loading">Data Sonar tidak tersedia.</td></tr>';
    return;
  }

  const rows = payload.rows || [];
  const p = payload.pagination || {page:1,pages:1,total:0,from:0,to:0};
  currentPage = Number(p.page || 1);
  const fragment = document.createDocumentFragment();

  rows.forEach((row, idx) => {
    const tr = document.createElement("tr");
    tr.dataset.symbol = row.symbol || "";
    if (selectedSymbol === row.symbol) tr.classList.add("selected");
    const pulse = row.sonar_pulse_label && row.sonar_pulse_label !== "—"
      ? row.sonar_pulse_label : "—";
    tr.innerHTML =
      "<td>" + (Number(p.from || 1) + idx) + "</td>" +
      '<td class="coin">' + esc(row.symbol || "—") + "</td>" +
      '<td class="score">' + esc(row.attention_score ?? "—") + "</td>" +
      '<td><span class="' + stateClass(row.sonar_state) + '">' + esc(row.sonar_state || "—") + "</span></td>" +
      '<td><span class="trigger-badge ' + (pulse !== "—" ? "repeat" : "") + '">' + esc(pulse) + "</span></td>" +
      "<td>" + esc("raw x" + Number(row.raw_evidence_transition_count || 0)) + "</td>" +
      '<td class="' + (Number(row.change_1h_pct || 0) >= 0 ? "pos" : "neg") + '">' + pct(row.change_1h_pct) + "</td>" +
      '<td class="' + (Number(row.change_4h_pct || 0) >= 0 ? "pos" : "neg") + '">' + pct(row.change_4h_pct) + "</td>" +
      '<td class="' + (Number(row.change_24h_pct || 0) >= 0 ? "pos" : "neg") + '">' + pct(row.change_24h_pct) + "</td>" +
      "<td>" + esc(row.gainer_rank_1h ?? "—") + "</td>" +
      "<td>" + esc(row.gainer_rank_delta_1h ?? "—") + "</td>" +
      "<td>" + esc(row.window_alignment || "—") + "</td>" +
      "<td>" + esc(row.source_class || "—") + "</td>" +
      "<td>" + localTime(row.last_seen_at) + "</td>" +
      '<td><button class="btn mini secondary sonar-detail-btn">Detail</button></td>';

    const openDetail = ev => {
      ev?.stopPropagation();
      selectSymbol(row.symbol, tr);
    };
    tr.addEventListener("click", openDetail);
    tr.querySelector(".sonar-detail-btn").addEventListener("click", openDetail);
    fragment.appendChild(tr);
  });

  if (!rows.length) {
    const tr = document.createElement("tr");
    tr.innerHTML = '<td colspan="15" class="loading">Tidak ada coin yang cocok dengan filter.</td>';
    fragment.appendChild(tr);
  }

  tbody.replaceChildren(fragment);
  $("shown").textContent = (p.total || 0) + " coin cocok filter · " +
    (p.from || 0) + "–" + (p.to || 0);
  $("pageLabel").textContent = "Page " + (p.page || 1) + " / " + (p.pages || 1);
  $("prevPage").disabled = Number(p.page || 1) <= 1;
  $("nextPage").disabled = Number(p.page || 1) >= Number(p.pages || 1);
  $("watermark").textContent = "Source: " + localTime(payload.source_evaluated_at);
}

function chips(values, className="reason") {
  const rows = Array.from(values || []);
  if (!rows.length) return '<span class="muted">—</span>';
  return rows.map(v => '<span class="' + className + '">' + esc(v) + "</span>").join("");
}

async function selectSymbol(symbol, tr) {
  if (!symbol || detailInFlight) return;
  selectedSymbol = symbol;
  document.querySelectorAll("#sonarRows tr.selected").forEach(row => row.classList.remove("selected"));
  if (tr) tr.classList.add("selected");
  $("detail").className = "detail-empty";
  $("detail").textContent = "Memuat " + symbol + "…";
  detailInFlight = true;

  try {
    const response = await fetch("/api/v2/sonar/" + encodeURIComponent(symbol), {cache:"no-store"});
    if (!response.ok) throw new Error("detail unavailable");
    const data = await response.json();
    const row = data.row || {};
    const features = row.features || {};
    const forwardRows = data.forward?.rows || [];

    const forwardHtml = forwardRows.length
      ? forwardRows.map(item =>
          '<div class="sonar-forward-row">' +
          "<strong>" + esc(item.pulse_id || "—") + "</strong>" +
          "<span>Anchor " + esc(item.anchor_price ?? "—") + "</span>" +
          "<span>Now " + pct(item.current_return_pct) + "</span>" +
          "<span>MFE " + pct(item.max_return_pct) + "</span>" +
          "<span>MAE " + pct(item.min_return_pct) + "</span>" +
          "<span>+3 " + esc(item.first_3pct_at ? "✓" : "—") + "</span>" +
          "<span>+5 " + esc(item.first_5pct_at ? "✓" : "—") + "</span>" +
          "<span>+8 " + esc(item.first_8pct_at ? "✓" : "—") + "</span>" +
          "<span>+10 " + esc(item.first_10pct_at ? "✓" : "—") + "</span>" +
          "</div>"
        ).join("")
      : '<span class="muted">Belum ada forward registration.</span>';

    $("detail").className = "detail sonar-detail";
    $("detail").innerHTML =
      '<div class="detail-grid sonar-detail-grid">' +
        "<div><span>Coin</span><strong>" + esc(row.symbol || "—") + "</strong></div>" +
        "<div><span>Score</span><strong>" + esc(row.attention_score ?? "—") + "</strong></div>" +
        "<div><span>State</span><strong>" + esc(row.sonar_state || "—") + "</strong></div>" +
        "<div><span>Sonar</span><strong>" + esc(row.sonar_pulse_label || "—") + "</strong></div>" +
        "<div><span>Raw</span><strong>raw x" + Number(row.raw_evidence_transition_count || 0) + "</strong></div>" +
        "<div><span>Price</span><strong>" + esc(row.current_price ?? "—") + "</strong></div>" +
        "<div><span>Source</span><strong>" + esc(row.source_class || "—") + "</strong></div>" +
        "<div><span>1H</span><strong>" + pct(features.change_1h_pct) + "</strong></div>" +
        "<div><span>4H</span><strong>" + pct(features.change_4h_pct) + "</strong></div>" +
        "<div><span>24H</span><strong>" + pct(features.change_24h_pct) + "</strong></div>" +
        "<div><span>Rank 1H</span><strong>" + esc(features.gainer_rank_1h ?? "—") + "</strong></div>" +
        "<div><span>Δ Rank 1H</span><strong>" + esc(features.gainer_rank_delta_1h ?? "—") + "</strong></div>" +
        "<div><span>RS 1H/BTC</span><strong>" + pct(features.rs_1h_vs_btc_pct) + "</strong></div>" +
        "<div><span>Breakout Vol</span><strong>" + num(features.breakout_volume_ratio) + "x</strong></div>" +
      "</div>" +
      '<div class="sonar-detail-section"><strong>Evidence</strong><div class="reasons">' +
        chips(row.evidence_flags) + "</div></div>" +
      '<div class="sonar-detail-section"><strong>Pulse qualification</strong><div class="reasons">' +
        chips(row.pulse_qualification_reasons) + "</div></div>" +
      '<div class="sonar-detail-section"><strong>Forward outcome</strong><div class="sonar-forward-list">' +
        forwardHtml + "</div></div>";
  } catch (_) {
    $("detail").className = "detail-empty";
    $("detail").textContent = "Detail " + symbol + " tidak tersedia.";
  } finally {
    detailInFlight = false;
  }
}

async function load() {
  if (refreshInFlight || document.hidden) return;
  refreshInFlight = true;
  try {
    const response = await fetch("/api/v2/sonar?" + query().toString(), {cache:"no-store"});
    if (!response.ok) throw new Error("unavailable");
    payload = await response.json();
    $("sonarStatus").textContent =
      (payload.ui?.status || "UNKNOWN") + " · " +
      localTime(payload.source_evaluated_at) + " · schema " +
      (payload.source_schema_version || "—");
    renderRows();
  } catch (_) {
    payload = null;
    $("sonarStatus").textContent = "Sonar read model tidak tersedia.";
    renderRows();
  } finally {
    refreshInFlight = false;
    scheduleRefresh();
  }
}

function scheduleRefresh() {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = null;
  if (!document.hidden) {
    refreshTimer = setTimeout(load, 30000);
    $("refreshMode").textContent = "Auto 30s · paused when hidden";
  } else {
    $("refreshMode").textContent = "Paused · tab hidden";
  }
}

function resetFilters() {
  currentPage = 1;
  load();
}

function changePage(delta) {
  currentPage = Math.max(1, currentPage + delta);
  load();
}

["stateFilter","scoreFilter","pulseFilter","pageSize"].forEach(id => {
  $(id).addEventListener("change", resetFilters);
});
$("prevPage").addEventListener("click", () => changePage(-1));
$("nextPage").addEventListener("click", () => changePage(1));
$("refresh").addEventListener("click", load);

document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    if (refreshTimer) clearTimeout(refreshTimer);
    refreshTimer = null;
    $("refreshMode").textContent = "Paused · tab hidden";
  } else {
    load();
  }
});

window.addEventListener("pagehide", () => {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = null;
});

load();
