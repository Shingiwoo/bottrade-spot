"use strict";
let payload = null;
let selectedSignalKey = null;
let currentPage = 1;
let refreshInFlight = false;
let refreshTimer = null;
const $ = id => document.getElementById(id);

function signalKey(s) {
  return String(
    s?.signal_id
    || s?.public_signal_id
    || `${s?.symbol || "UNKNOWN"}|${s?.decision_at || "NO_DECISION"}`
  );
}

function selectedSignal() {
  if (!payload || !selectedSignalKey) return null;
  return (payload.rows || []).find(s => signalKey(s) === selectedSignalKey) || null;
}

function resetDetail(message="Pilih sinyal untuk melihat rencana, waktu lifecycle, dan target.") {
  const detail = $("detail");
  detail.className = "trade-detail-panel detail-empty";
  detail.textContent = message;
}

const value = x => x == null ? "—" : String(x);

function fmtPrice(v) {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  if (!Number.isFinite(n)) return "—";
  let text;
  if (Math.abs(n) >= 1000) text = n.toFixed(2);
  else if (Math.abs(n) >= 1) text = n.toFixed(4);
  else if (Math.abs(n) >= 0.01) text = n.toFixed(6);
  else text = n.toFixed(8);
  return text.replace(/0+$/, "").replace(/\.$/, "");
}

function fmtPct(v, digits=1) {
  if (v === null || v === undefined || v === "") return "—";
  const n = Number(v);
  if (!Number.isFinite(n)) return "—";
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toFixed(digits)}%`;
}

function time(x) {
  if (!x) return "—";
  const d = new Date(x);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("id-ID", {
    timeZone: "Asia/Jakarta",
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit"
  }) + " WIB";
}

function durationMs(start, end) {
  if (!start || !end) return null;
  const a = new Date(start).getTime(), b = new Date(end).getTime();
  if (!Number.isFinite(a) || !Number.isFinite(b) || b < a) return null;
  return b - a;
}

function durationText(start, end) {
  const ms = durationMs(start, end);
  if (ms == null) return "—";
  const totalMin = Math.floor(ms / 60000);
  const days = Math.floor(totalMin / 1440);
  const hours = Math.floor((totalMin % 1440) / 60);
  const mins = totalMin % 60;
  if (days) return `${days}h ${hours}j ${String(mins).padStart(2,"0")}m`;
  if (hours) return `${hours}j ${String(mins).padStart(2,"0")}m`;
  return `${mins}m`;
}

function terminalAt(s) {
  if (s.invalid_at) return s.invalid_at;
  if (s.window_completed_at) return s.window_completed_at;
  const highest = Number(s.highest_tp_hit || 0);
  if (s.terminal && highest > 0 && s.first_hit_at) {
    const hit = s.first_hit_at[`TP${highest}`];
    if (hit) return hit;
  }
  return s.observed_at || null;
}

function lifecycleDuration(s) {
  const start = s.fill_at || s.decision_at;
  return durationText(start, terminalAt(s));
}

function hitDuration(s, label) {
  const hit = s.first_hit_at && s.first_hit_at[label];
  return hit ? durationText(s.fill_at || s.decision_at, hit) : "—";
}

function esc(v) {
  return String(v == null ? "" : v)
    .replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;")
    .replaceAll('"',"&quot;").replaceAll("'","&#039;");
}

function canonicalLane(s) {
  const lane = String(s?.lane || "").toUpperCase();
  return ["FAST", "MEDIUM", "SWING"].includes(lane) ? lane : "—";
}

function laneClass(s) {
  const lane = canonicalLane(s);
  return lane === "—" ? "unknown" : lane.toLowerCase();
}

function renderDetail(s, {scroll=false}={}) {
  selectedSignalKey = signalKey(s);
  const detail = $("detail");
  const targets = Array.isArray(s.targets) ? s.targets : [];
  const targetRows = targets.map(t => {
    const label = t.label || `TP${t.level}`;
    const hitAt = s.first_hit_at && s.first_hit_at[label];
    const hit = Boolean(hitAt);
    return `
      <tr>
        <td><strong>${esc(label)}</strong></td>
        <td>${fmtPrice(t.price)}</td>
        <td>${fmtPct(t.return_pct, 1)}</td>
        <td>${t.rr == null ? "—" : Number(t.rr).toFixed(2) + "R"}</td>
        <td><span class="pill ${hit ? "early" : "low"}">${hit ? "HIT" : "PENDING"}</span></td>
        <td>${time(hitAt)}</td>
        <td>${hitDuration(s, label)}</td>
      </tr>`;
  }).join("");

  detail.className = "trade-detail-panel";
  detail.innerHTML = `
    <div class="detail-grid">
      <article><span>Coin</span><strong>${esc(s.symbol)}</strong></article>
      <article><span>ID Publik</span><strong class="mono">${esc(s.public_signal_id || "—")}</strong></article>
      <article><span>Status</span><strong>${esc(s.lifecycle_state || "—")}</strong></article>
      <article><span>Decision</span><strong>${time(s.decision_at)}</strong></article>
      <article><span>Entry / Fill</span><strong>${time(s.fill_at)}</strong></article>
      <article><span>Invalid</span><strong>${time(s.invalid_at)}</strong></article>
      <article><span>Durasi lifecycle</span><strong>${lifecycleDuration(s)}</strong></article>
      <article><span>Entry Ref / Fill</span><strong>${fmtPrice(s.entry_reference)} / ${fmtPrice(s.fill_price)}</strong></article>
      <article><span>Invalidasi</span><strong>${fmtPrice(s.invalid_below)}</strong></article>
      <article><span>Now</span><strong>${fmtPct(s.current_move_pct, 1)}</strong></article>
      <article><span>MFE / MAE</span><strong>${fmtPct(s.mfe_pct, 1)} / ${fmtPct(s.mae_pct, 1)}</strong></article>
      <article><span>TP Hit</span><strong>${Number(s.highest_tp_hit || 0)}/${Number(s.target_count || 0)}</strong></article>
      <article><span>Lane / Strategy / Profile</span><strong>${esc(s.lane || "—")} / ${esc(s.strategy_id || "—")} / ${esc(s.profile_id || "—")}</strong></article>
      <article><span>Exit Profile</span><strong>${esc(s.exit_profile || "—")}</strong></article>
    </div>

    <div class="detail-columns">
      <div class="detail-card">
        <h3>Waktu lifecycle</h3>
        <div class="detail-kv">
          <div><span>Decision</span><strong>${time(s.decision_at)}</strong></div>
          <div><span>Entry / Fill</span><strong>${time(s.fill_at)}</strong></div>
          <div><span>Invalid</span><strong>${time(s.invalid_at)}</strong></div>
          <div><span>Terakhir diamati</span><strong>${time(s.observed_at)}</strong></div>
          <div><span>Durasi</span><strong>${lifecycleDuration(s)}</strong></div>
        </div>
      </div>
      <div class="detail-card">
        <h3>Harga & excursion</h3>
        <div class="detail-kv">
          <div><span>Entry ref</span><strong>${fmtPrice(s.entry_reference)}</strong></div>
          <div><span>Fill</span><strong>${fmtPrice(s.fill_price)}</strong></div>
          <div><span>Invalidasi</span><strong>${fmtPrice(s.invalid_below)}</strong></div>
          <div><span>Current close 1M</span><strong>${fmtPrice(s.current_price)}</strong></div>
          <div><span>Now / MFE / MAE</span><strong>${fmtPct(s.current_move_pct,1)} / ${fmtPct(s.mfe_pct,1)} / ${fmtPct(s.mae_pct,1)}</strong></div>
        </div>
      </div>
      <div class="detail-card">
        <h3>Plan immutable</h3>
        <div class="detail-kv">
          <div><span>Target count</span><strong>${targets.length}</strong></div>
          <div><span>Highest TP</span><strong>TP${Number(s.highest_tp_hit || 0)}</strong></div>
          <div><span>Exit profile</span><strong>${esc(s.exit_profile || "—")}</strong></div>
          <div><span>Lane</span><strong>${esc(s.lane || "—")}</strong></div>
          <div><span>Strategy / Profile</span><strong>${esc(s.strategy_id || "—")} / ${esc(s.profile_id || "—")}</strong></div>
        </div>
      </div>
    </div>

    <div class="detail-targets">
      <div class="panel-head performance-table-head">
        <div><h2>Target timing</h2><p class="muted">Durasi dihitung sejak fill paper sampai first hit tiap target.</p></div>
      </div>
      <div class="table-wrap">
        <table class="detail-target-table">
          <thead><tr><th>Target</th><th>Harga</th><th>Return</th><th>RR</th><th>Status</th><th>Jam Hit WIB</th><th>Durasi dari Entry</th></tr></thead>
          <tbody>${targetRows || '<tr><td colspan="7" class="loading">Target plan tidak tersedia.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
  `;
  if (scroll) detail.scrollIntoView({behavior:"smooth", block:"start"});
}

function render({preserveScroll=true}={}) {
  const scrollX = window.scrollX;
  const scrollY = window.scrollY;
  const history = $("history");
  const fragment = document.createDocumentFragment();
  if (!payload) {
    history.replaceChildren();
    resetDetail("Data canonical tidak tersedia.");
    ["total","filled","active","terminal","tp1","shown","watermark"].forEach(id => $(id).textContent = "—");
    return;
  }

  const summary = payload.summary || {};
  $("total").textContent = summary.total == null ? "—" : summary.total;
  $("filled").textContent = summary.filled == null ? "—" : summary.filled;
  $("active").textContent = summary.active == null ? "—" : summary.active;
  $("terminal").textContent = summary.terminal == null ? "—" : summary.terminal;
  $("tp1").textContent = summary.filled
    ? String(summary.tp1_count || 0) + "/" + summary.filled + " (" + Number(summary.tp1_rate_pct || 0).toFixed(1) + "%)"
    : "— (0 filled)";

  const visible = payload.rows || [];
  const p = payload.pagination || {page:1,pages:1,total:0,from:0,to:0};
  currentPage = Number(p.page || 1);
  $("shown").textContent = String(p.total || 0) + " sinyal cocok filter · " + String(p.from || 0) + "–" + String(p.to || 0);
  $("watermark").textContent = "Aktivasi: " + time(payload.activation_watermark);
  if ($("perfPageLabel")) $("perfPageLabel").textContent = "Page " + String(p.page || 1) + " / " + String(p.pages || 1);
  if ($("perfPrev")) $("perfPrev").disabled = Number(p.page || 1) <= 1;
  if ($("perfNext")) $("perfNext").disabled = Number(p.page || 1) >= Number(p.pages || 1);

  for (const s of visible) {
    const tr = document.createElement("tr");
    tr.className = "clickable-trade";
    if (signalKey(s) === selectedSignalKey) tr.classList.add("selected-trade");
    const cells = [
      s.symbol,
      canonicalLane(s),
      s.public_signal_id,
      s.lifecycle_state,
      time(s.decision_at),
      time(s.fill_at),
      time(s.invalid_at),
      lifecycleDuration(s),
      fmtPrice(s.entry_reference),
      fmtPrice(s.fill_price),
      fmtPrice(s.invalid_below),
      Number(s.highest_tp_hit || 0) + "/" + Number(s.target_count || 0),
      fmtPct(s.mfe_pct,1) + " / " + fmtPct(s.mae_pct,1),
    ];
    cells.forEach(x => {
      const td = document.createElement("td");
      td.textContent = value(x);
      tr.append(td);
    });
    if (tr.children[1]) {
      tr.children[1].innerHTML = '<span class="lane-badge ' + laneClass(s) + '">' + canonicalLane(s) + "</span>";
    }
    const td = document.createElement("td");
    const button = document.createElement("button");
    button.className = "btn mini";
    button.textContent = "Detail";
    button.addEventListener("click", ev => {
      ev.stopPropagation();
      selectedSignalKey = signalKey(s);
      document.querySelectorAll(".clickable-trade.selected-trade").forEach(row => row.classList.remove("selected-trade"));
      tr.classList.add("selected-trade");
      renderDetail(s, {scroll:true});
    });
    tr.addEventListener("click", () => {
      selectedSignalKey = signalKey(s);
      document.querySelectorAll(".clickable-trade.selected-trade").forEach(row => row.classList.remove("selected-trade"));
      tr.classList.add("selected-trade");
      renderDetail(s);
    });
    td.append(button);
    tr.append(td);
    fragment.append(tr);
  }

  if (!visible.length) {
    const tr=document.createElement("tr"), td=document.createElement("td");
    td.colSpan=14;
    td.className="loading";
    td.textContent="Belum ada sinyal canonical pada filter ini.";
    tr.append(td);
    fragment.append(tr);
  }

  history.replaceChildren(fragment);

  const keep = selectedSignal();
  if (keep) {
    renderDetail(keep);
  } else if (selectedSignalKey) {
    selectedSignalKey = null;
    resetDetail("Sinyal yang dipilih tidak ada di halaman ini.");
  } else {
    resetDetail();
  }

  if (preserveScroll) {
    requestAnimationFrame(() => window.scrollTo(scrollX, scrollY));
  }
}

function performanceQuery() {
  return new URLSearchParams({
    page: String(currentPage),
    page_size: "25",
    period: $("period").value || "all",
    status: $("filter").value || "all",
    lane: $("laneFilter") ? $("laneFilter").value : "all"
  });
}

async function load({manual=false}={}) {
  if (refreshInFlight || document.hidden) return;
  refreshInFlight = true;
  try {
    const response = await fetch("/api/v2/performance?" + performanceQuery().toString(), {cache:"no-store"});
    if (!response.ok) throw new Error("unavailable");
    payload=await response.json();
    $("perfStatus").textContent = (payload.ui.status || "UNKNOWN") + " · " + time(payload.ui.source_evaluated_at) + " · " + (payload.ui.message || "");
    render({preserveScroll:true});
  } catch (_) {
    payload=null;
    $("perfStatus").textContent="Data canonical tidak tersedia atau kedaluwarsa. Tidak memakai snapshot legacy.";
    render({preserveScroll:true});
  } finally {
    refreshInFlight = false;
    scheduleRefresh();
  }
}

function scheduleRefresh() {
  if (refreshTimer) clearTimeout(refreshTimer);
  refreshTimer = null;
  if (!document.hidden) {
    refreshTimer = setTimeout(() => load(), 30000);
  }
}

function resetPerformancePage() {
  currentPage = 1;
  selectedSignalKey = null;
  load();
}

function changePerformancePage(delta) {
  currentPage = Math.max(1, currentPage + delta);
  selectedSignalKey = null;
  load();
}

$("refresh").addEventListener("click", () => load({manual:true}));
$("period").addEventListener("change", resetPerformancePage);
$("filter").addEventListener("change", resetPerformancePage);
$("laneFilter")?.addEventListener("change", resetPerformancePage);
$("perfPrev")?.addEventListener("click", () => changePerformancePage(-1));
$("perfNext")?.addEventListener("click", () => changePerformancePage(1));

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
