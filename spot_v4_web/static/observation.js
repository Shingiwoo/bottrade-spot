"use strict";

let payload = null;
let currentPage = 1;
let refreshInFlight = false;
let refreshTimer = null;
const $ = id => document.getElementById(id);

function esc(v) {
  return String(v == null ? "" : v)
    .replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;")
    .replaceAll('"',"&quot;").replaceAll("'","&#039;");
}

function fmtPct(v, digits=1) {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  if (!Number.isFinite(n)) return "—";
  return (n > 0 ? "+" : "") + n.toFixed(digits) + "%";
}

function localTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("id-ID", {
    timeZone: "Asia/Jakarta",
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit"
  }) + " WIB";
}

function canonicalLane(row) {
  const lane = String((row && row.lane) || "").toUpperCase();
  return ["FAST","MEDIUM","SWING"].includes(lane) ? lane : "—";
}

function laneClass(row) {
  const lane = canonicalLane(row);
  return lane === "—" ? "unknown" : lane.toLowerCase();
}

function sourceNowMs() {
  const raw = payload && payload.ui && (payload.ui.source_evaluated_at || payload.ui.served_at_utc);
  const ms = raw ? new Date(raw).getTime() : Date.now();
  return Number.isFinite(ms) ? ms : Date.now();
}

function observationAgeHours(row) {
  if (!row.position_closed_at) return null;
  const closed = new Date(row.position_closed_at).getTime();
  if (!Number.isFinite(closed)) return null;
  return Math.max(0, (sourceNowMs() - closed) / 3600000);
}

function ageText(row) {
  const hours = observationAgeHours(row);
  if (hours == null) return "—";
  if (hours < 1) return Math.floor(hours * 60) + "m";
  if (hours < 24) {
    const whole = Math.floor(hours);
    const mins = Math.floor((hours - whole) * 60);
    return whole + "j " + String(mins).padStart(2,"0") + "m";
  }
  return Math.floor(hours / 24) + "h " + Math.floor(hours % 24) + "j";
}

function tpAtClose(row) {
  return String(row.position_state || "") === "CLOSED_TP1" ? 1 : 0;
}

function counterfactualLabel(row) {
  const highest = Number(row.highest_tp_hit || 0);
  const baseline = tpAtClose(row);
  if (highest <= baseline) return "NO_EXTENSION";
  if (baseline === 0) return "TP" + highest + "+ AFTER EARLY CLOSE";
  return "TP" + highest + " AFTER TP1 CLOSE";
}

function closeReason(row) {
  if (row.pre_tp1_failure_exit_reason) return row.pre_tp1_failure_exit_reason;
  if (row.duplicate_owner_reconciliation_reason) return row.duplicate_owner_reconciliation_reason;
  if (row.position_state === "CLOSED_TP1") return "FULL_TP1_V1";
  return "—";
}

function renderMetrics() {
  const s = payload && payload.summary;
  if (!s) {
    ["obsActive","obsMonitoring","closedTp1","closedPreTp1","reconciled","tp2Plus"].forEach(id => $(id).textContent = "—");
    return;
  }
  $("obsActive").textContent = s.observation_active == null ? "—" : s.observation_active;
  $("obsMonitoring").textContent = s.monitoring_rows == null ? "—" : s.monitoring_rows;
  $("closedTp1").textContent = s.closed_tp1 == null ? "—" : s.closed_tp1;
  $("closedPreTp1").textContent = s.closed_pre_tp1 == null ? "—" : s.closed_pre_tp1;
  $("reconciled").textContent = s.reconciled == null ? "—" : s.reconciled;
  $("tp2Plus").textContent = s.counterfactual_tp2_plus == null ? "—" : s.counterfactual_tp2_plus;
}

function render() {
  const tbody = $("observationHistory");
  if (!payload) {
    tbody.innerHTML = '<tr><td colspan="14" class="loading">Data observation tidak tersedia.</td></tr>';
    renderMetrics();
    $("shown").textContent = "—";
    $("pageLabel").textContent = "Page —";
    $("rangeLabel").textContent = "—";
    return;
  }

  renderMetrics();
  const rows = payload.rows || [];
  const p = payload.pagination || {page:1,pages:1,total:0,from:0,to:0};
  currentPage = Number(p.page || 1);
  tbody.innerHTML = "";

  rows.forEach((row, idx) => {
    const tr = document.createElement("tr");
    const nowClass = Number(row.current_move_pct || 0) > 0 ? "pos" : Number(row.current_move_pct || 0) < 0 ? "neg" : "";
    tr.innerHTML =
      "<td>" + (Number(p.from || 1) + idx) + "</td>" +
      '<td class="coin">' + esc(row.symbol || "—") + "</td>" +
      '<td><span class="lane-badge ' + laneClass(row) + '">' + canonicalLane(row) + "</span></td>" +
      "<td><strong>" + esc(row.position_state || "—") + "</strong></td>" +
      "<td>" + esc(row.lifecycle_state || "—") + "</td>" +
      '<td title="' + esc(closeReason(row)) + '">' + esc(closeReason(row)) + "</td>" +
      "<td>" + localTime(row.position_closed_at) + "</td>" +
      "<td><strong>" + ageText(row) + "</strong></td>" +
      "<td>TP" + tpAtClose(row) + "</td>" +
      "<td>TP" + Number(row.highest_tp_hit || 0) + "</td>" +
      "<td>" + esc(counterfactualLabel(row)) + "</td>" +
      '<td class="' + nowClass + '">' + fmtPct(row.current_move_pct,1) + "</td>" +
      "<td>" + fmtPct(row.mfe_pct,1) + " / " + fmtPct(row.mae_pct,1) + "</td>" +
      '<td class="mono">' + esc(row.public_signal_id || row.signal_id || "—") + "</td>";
    tbody.appendChild(tr);
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="14" class="loading">Tidak ada observation yang cocok dengan filter.</td></tr>';
  }

  $("shown").textContent = (p.total || 0) + " observation cocok filter";
  $("pageLabel").textContent = "Page " + (p.page || 1) + " / " + (p.pages || 1);
  $("rangeLabel").textContent = "Menampilkan " + (p.from || 0) + "–" + (p.to || 0) + " dari " + (p.total || 0);
  ["prevPage","prevPageBottom"].forEach(id => $(id).disabled = Number(p.page || 1) <= 1);
  ["nextPage","nextPageBottom"].forEach(id => $(id).disabled = Number(p.page || 1) >= Number(p.pages || 1));
  $("watermark").textContent = "Source: " + localTime(payload.ui && payload.ui.source_evaluated_at);
}

function query() {
  return new URLSearchParams({
    page: String(currentPage),
    page_size: $("pageSize").value || "25",
    state: $("stateFilter").value || "all",
    lane: $("laneFilter").value || "all",
    age: $("ageFilter").value || "all",
    counterfactual: $("cfFilter").value || "all"
  });
}

async function load() {
  if (refreshInFlight || document.hidden) return;
  refreshInFlight = true;
  try {
    const response = await fetch("/api/v2/observation?" + query().toString(), {cache:"no-store"});
    if (!response.ok) throw new Error("unavailable");
    payload = await response.json();
    const ui = payload.ui || {};
    $("obsStatus").textContent =
      (ui.status || "UNKNOWN") + " · " + localTime(ui.source_evaluated_at) + " · Open " +
      (ui.open_position_count == null ? "—" : ui.open_position_count) + " · Observation " +
      (payload.summary && payload.summary.observation_active != null ? payload.summary.observation_active : "—");
    render();
  } catch (_) {
    payload = null;
    $("obsStatus").textContent = "Data canonical tidak tersedia atau kedaluwarsa. Tidak memakai snapshot legacy.";
    render();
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
  }
}

function resetPageAndLoad() {
  currentPage = 1;
  load();
}

function changePage(delta) {
  currentPage = Math.max(1, currentPage + delta);
  load().then(() => window.scrollTo({top:0, behavior:"smooth"}));
}

["stateFilter","laneFilter","ageFilter","cfFilter","pageSize"].forEach(id => {
  $(id).addEventListener("change", resetPageAndLoad);
});
$("prevPage").addEventListener("click", () => changePage(-1));
$("prevPageBottom").addEventListener("click", () => changePage(-1));
$("nextPage").addEventListener("click", () => changePage(1));
$("nextPageBottom").addEventListener("click", () => changePage(1));
$("refresh").addEventListener("click", load);

document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    if (refreshTimer) clearTimeout(refreshTimer);
    refreshTimer = null;
  } else {
    load();
  }
});

window.addEventListener("pagehide", () => {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = null;
});

load();
