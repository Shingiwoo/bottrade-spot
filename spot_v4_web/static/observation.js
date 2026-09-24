"use strict";

let payload = null;
let currentPage = 1;
let refreshInFlight = false;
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
  return `${n > 0 ? "+" : ""}${n.toFixed(digits)}%`;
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
  const lane = String(row?.lane || "").toUpperCase();
  return ["FAST","MEDIUM","SWING"].includes(lane) ? lane : "—";
}

function laneClass(row) {
  const lane = canonicalLane(row);
  return lane === "—" ? "unknown" : lane.toLowerCase();
}

function sourceNowMs() {
  const raw = payload?.ui?.source_evaluated_at || payload?.ui?.served_at_utc;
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
  if (hours < 1) return `${Math.floor(hours * 60)}m`;
  if (hours < 24) {
    const whole = Math.floor(hours);
    const mins = Math.floor((hours - whole) * 60);
    return `${whole}j ${String(mins).padStart(2,"0")}m`;
  }
  const days = Math.floor(hours / 24);
  const remain = Math.floor(hours % 24);
  return `${days}h ${remain}j`;
}

function tpAtClose(row) {
  return String(row.position_state || "") === "CLOSED_TP1" ? 1 : 0;
}

function counterfactualLabel(row) {
  const highest = Number(row.highest_tp_hit || 0);
  const baseline = tpAtClose(row);
  if (highest <= baseline) return "NO_EXTENSION";
  if (baseline === 0) return `TP${highest}+ AFTER EARLY CLOSE`;
  return `TP${highest} AFTER TP1 CLOSE`;
}

function closeReason(row) {
  if (row.pre_tp1_failure_exit_reason) return row.pre_tp1_failure_exit_reason;
  if (row.duplicate_owner_reconciliation_reason) return row.duplicate_owner_reconciliation_reason;
  if (row.position_state === "CLOSED_TP1") return "FULL_TP1_V1";
  return "—";
}

function ageMatches(row, filter) {
  if (filter === "all") return true;
  const hours = observationAgeHours(row);
  if (hours == null) return false;
  if (filter === "lt1") return hours < 1;
  if (filter === "1to6") return hours >= 1 && hours < 6;
  if (filter === "6to12") return hours >= 6 && hours < 12;
  if (filter === "12to24") return hours >= 12 && hours < 24;
  if (filter === "gt24") return hours >= 24;
  return true;
}

function counterfactualMatches(row, filter) {
  if (filter === "all") return true;
  const highest = Number(row.highest_tp_hit || 0);
  const baseline = tpAtClose(row);
  if (filter === "no_extension") return highest <= baseline;
  if (filter === "tp1_after_early_close") return baseline === 0 && highest >= 1;
  if (filter === "tp2plus") return highest >= 2;
  if (filter === "tp3plus") return highest >= 3;
  if (filter === "tp4plus") return highest >= 4;
  return true;
}

function filteredRows() {
  if (!payload) return [];
  const stateFilter = $("stateFilter").value;
  const laneFilter = $("laneFilter").value;
  const ageFilter = $("ageFilter").value;
  const cfFilter = $("cfFilter").value;

  return [...(payload.observation_monitoring || [])]
    .filter(row => stateFilter === "all" || String(row.position_state || "") === stateFilter)
    .filter(row => {
      if (laneFilter === "all") return true;
      if (laneFilter === "legacy") return canonicalLane(row) === "—";
      return canonicalLane(row) === laneFilter;
    })
    .filter(row => ageMatches(row, ageFilter))
    .filter(row => counterfactualMatches(row, cfFilter))
    .sort((a,b) => String(b.position_closed_at || "").localeCompare(String(a.position_closed_at || "")));
}

function renderMetrics() {
  if (!payload) {
    ["obsActive","obsMonitoring","closedTp1","closedPreTp1","reconciled","tp2Plus"].forEach(id => $(id).textContent = "—");
    return;
  }
  const rows = payload.observation_monitoring || [];
  $("obsActive").textContent = payload.ui?.observation_active_count ?? (payload.observation_active_signals || []).length;
  $("obsMonitoring").textContent = rows.length;
  $("closedTp1").textContent = rows.filter(r => r.position_state === "CLOSED_TP1").length;
  $("closedPreTp1").textContent = rows.filter(r => r.position_state === "CLOSED_PRE_TP1_FAILURE").length;
  $("reconciled").textContent = rows.filter(r => r.position_state === "CLOSED_DUPLICATE_OWNER_RECONCILIATION").length;
  $("tp2Plus").textContent = rows.filter(r => Number(r.highest_tp_hit || 0) >= 2).length;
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
  const rows = filteredRows();
  const pageSize = Number($("pageSize").value || 25);
  const pageCount = Math.max(1, Math.ceil(rows.length / pageSize));
  currentPage = Math.min(Math.max(1, currentPage), pageCount);
  const start = (currentPage - 1) * pageSize;
  const pageRows = rows.slice(start, start + pageSize);

  tbody.innerHTML = "";
  pageRows.forEach((row, idx) => {
    const tr = document.createElement("tr");
    const nowClass = Number(row.current_move_pct || 0) > 0 ? "pos" : Number(row.current_move_pct || 0) < 0 ? "neg" : "";
    tr.innerHTML = `
      <td>${start + idx + 1}</td>
      <td class="coin">${esc(row.symbol || "—")}</td>
      <td><span class="lane-badge ${laneClass(row)}">${canonicalLane(row)}</span></td>
      <td><strong>${esc(row.position_state || "—")}</strong></td>
      <td>${esc(row.lifecycle_state || "—")}</td>
      <td title="${esc(closeReason(row))}">${esc(closeReason(row))}</td>
      <td>${localTime(row.position_closed_at)}</td>
      <td><strong>${ageText(row)}</strong></td>
      <td>TP${tpAtClose(row)}</td>
      <td>TP${Number(row.highest_tp_hit || 0)}</td>
      <td>${esc(counterfactualLabel(row))}</td>
      <td class="${nowClass}">${fmtPct(row.current_move_pct,1)}</td>
      <td>${fmtPct(row.mfe_pct,1)} / ${fmtPct(row.mae_pct,1)}</td>
      <td class="mono">${esc(row.public_signal_id || row.signal_id || "—")}</td>
    `;
    tbody.appendChild(tr);
  });

  if (!pageRows.length) {
    tbody.innerHTML = '<tr><td colspan="14" class="loading">Tidak ada observation yang cocok dengan filter.</td></tr>';
  }

  const from = rows.length ? start + 1 : 0;
  const to = Math.min(start + pageRows.length, rows.length);
  $("shown").textContent = `${rows.length} observation cocok filter`;
  $("pageLabel").textContent = `Page ${currentPage} / ${pageCount}`;
  $("rangeLabel").textContent = `Menampilkan ${from}–${to} dari ${rows.length}`;

  const prevDisabled = currentPage <= 1;
  const nextDisabled = currentPage >= pageCount;
  ["prevPage","prevPageBottom"].forEach(id => $(id).disabled = prevDisabled);
  ["nextPage","nextPageBottom"].forEach(id => $(id).disabled = nextDisabled);
  $("watermark").textContent = `Source: ${localTime(payload.ui?.source_evaluated_at)}`;
}

function resetPageAndRender() {
  currentPage = 1;
  render();
}

function changePage(delta) {
  currentPage += delta;
  render();
  window.scrollTo({top: 0, behavior: "smooth"});
}

async function load() {
  if (refreshInFlight) return;
  refreshInFlight = true;
  try {
    const response = await fetch("/api/latest", {cache:"no-store"});
    if (!response.ok) throw new Error("unavailable");
    payload = await response.json();
    $("obsStatus").textContent =
      `${payload.ui?.status || "UNKNOWN"} · ${localTime(payload.ui?.source_evaluated_at)} · ` +
      `Open ${payload.ui?.open_position_count ?? "—"} · Observation ${payload.ui?.observation_active_count ?? "—"}`;
    render();
  } catch (_) {
    payload = null;
    $("obsStatus").textContent = "Data canonical tidak tersedia atau kedaluwarsa. Tidak memakai snapshot legacy.";
    render();
  } finally {
    refreshInFlight = false;
  }
}

["stateFilter","laneFilter","ageFilter","cfFilter","pageSize"].forEach(id => {
  $(id).addEventListener("change", resetPageAndRender);
});
$("prevPage").addEventListener("click", () => changePage(-1));
$("prevPageBottom").addEventListener("click", () => changePage(-1));
$("nextPage").addEventListener("click", () => changePage(1));
$("nextPageBottom").addEventListener("click", () => changePage(1));
$("refresh").addEventListener("click", load);

load();
setInterval(load, 30000);
