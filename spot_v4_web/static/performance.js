"use strict";
let payload = null;
let performanceEvidence = null;
let evidencePayload = null;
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
        <td>${fmtPct(s.fill_price != null && t.execution_return_pct != null ? t.execution_return_pct : t.return_pct, 1)}</td>
        <td>${(s.fill_price != null && t.execution_rr != null ? t.execution_rr : t.rr) == null ? "—" : Number(s.fill_price != null && t.execution_rr != null ? t.execution_rr : t.rr).toFixed(2) + "R"}</td>
        <td><span class="pill ${hit && s.execution_tp1_qualified !== false ? "early" : "low"}">${hit ? (s.execution_tp1_qualified === false ? "OBSERVED" : "HIT") : "PENDING"}</span></td>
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
      <article><span>TP Hit (plan)</span><strong>${Number(s.highest_tp_hit || 0)}/${Number(s.target_count || 0)}</strong></article>
      <article><span>TP1 execution</span><strong>${s.execution_tp1_hit === true ? "QUALIFIED HIT" : (s.execution_tp1_qualified === false && Number(s.highest_tp_hit || 0) >= 1 ? "OBSERVED / NOT QUALIFIED" : (Number(s.highest_tp_hit || 0) >= 1 ? "HIT (LEGACY READ MODEL)" : "PENDING"))}</strong></article>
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
          <thead><tr><th>Target</th><th>Harga</th><th>Return dari Fill</th><th>RR dari Fill</th><th>Status</th><th>Jam Hit WIB</th><th>Durasi dari Entry</th></tr></thead>
          <tbody>${targetRows || '<tr><td colspan="7" class="loading">Target plan tidak tersedia.</td></tr>'}</tbody>
        </table>
      </div>
    </div>
  `;
  if (scroll) {
    // Move focus only for a user-initiated detail action, never an auto refresh.
    detail.focus({preventScroll:true});
    const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    detail.scrollIntoView({behavior:reducedMotion ? "auto" : "smooth", block:"start"});
  }
}

// Mobile and desktop read the same server-filtered page (payload.rows).
// Cards are a presentation of that page, never an independent query or cohort.
function renderMobileHistory(rows) {
  const host = $("performanceMobileHistory");
  if (!host) return;
  const list = document.createDocumentFragment();
  if (!rows.length) {
    const empty = document.createElement("p");
    empty.className = "performance-history-empty muted";
    empty.textContent = payload ? "Belum ada sinyal pada filter ini." : "Data canonical belum tersedia.";
    list.append(empty);
  }
  for (const s of rows) {
    const card = document.createElement("article");
    card.className = "performance-history-card";
    if (signalKey(s) === selectedSignalKey) card.classList.add("is-selected");

    const heading = document.createElement("div");
    heading.className = "performance-history-card-heading";
    const identity = document.createElement("div");
    const symbol = document.createElement("strong");
    symbol.className = "performance-history-symbol";
    symbol.textContent = value(s.symbol);
    const lane = document.createElement("span");
    lane.className = "performance-history-lane";
    const names = {FAST:"Scalping", MEDIUM:"Day Trading", SWING:"Swing Trading"};
    lane.textContent = names[canonicalLane(s)] || "Belum diklasifikasi";
    identity.append(symbol, lane);
    const status = document.createElement("span");
    status.className = "performance-history-status";
    status.textContent = value(s.lifecycle_state);
    heading.append(identity, status);

    const facts = document.createElement("dl");
    facts.className = "performance-history-facts";
    const priceAvailable = s.fill_price != null && s.fill_price !== "";
    const entries = [
      ["Keputusan", time(s.decision_at)],
      [priceAvailable ? "Entry terisi (PAPER)" : "Harga rencana", fmtPrice(priceAvailable ? s.fill_price : s.entry_reference)],
      ["TP tercapai", Number(s.highest_tp_hit || 0) + " / " + Number(s.target_count || 0)],
      ["Durasi", lifecycleDuration(s)],
    ];
    for (const [label, text] of entries) {
      const wrapper = document.createElement("div");
      const term = document.createElement("dt");
      term.textContent = label;
      const description = document.createElement("dd");
      description.textContent = text;
      wrapper.append(term, description);
      facts.append(wrapper);
    }
    const bottom = document.createElement("div");
    bottom.className = "performance-history-card-bottom";
    const id = document.createElement("small");
    id.className = "performance-history-id";
    id.textContent = "ID sinyal: " + value(s.public_signal_id);
    const button = document.createElement("button");
    button.type = "button";
    button.className = "btn secondary performance-history-detail-btn";
    button.textContent = "Lihat Detail";
    button.setAttribute("aria-label", "Lihat detail sinyal " + value(s.symbol) + " " + value(s.public_signal_id));
    button.addEventListener("click", () => {
      selectedSignalKey = signalKey(s);
      document.querySelectorAll(".clickable-trade.selected-trade").forEach(row => row.classList.remove("selected-trade"));
      document.querySelectorAll(".performance-history-card.is-selected").forEach(row => row.classList.remove("is-selected"));
      card.classList.add("is-selected");
      renderDetail(s, {scroll:true});
    });
    bottom.append(id, button);
    card.append(heading, facts, bottom);
    list.append(card);
  }
  host.replaceChildren(list);
}

function render({preserveScroll=true}={}) {
  const scrollX = window.scrollX;
  const scrollY = window.scrollY;
  const history = $("history");
  const fragment = document.createDocumentFragment();
  if (!payload) {
    history.replaceChildren();
    renderMobileHistory([]);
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
    : "— (belum ada entry terisi)";

  const visible = payload.rows || [];
  const p = payload.pagination || {page:1,pages:1,total:0,from:0,to:0};
  currentPage = Number(p.page || 1);
  $("shown").textContent = String(p.total || 0) + " sinyal cocok filter · " + String(p.from || 0) + "–" + String(p.to || 0);
  $("watermark").textContent = "Aktivasi: " + time(payload.activation_watermark);
  if ($("perfPageLabel")) $("perfPageLabel").textContent = "Halaman " + String(p.page || 1) + " / " + String(p.pages || 1);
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
      document.querySelectorAll(".performance-history-card.is-selected").forEach(card => card.classList.remove("is-selected"));
      renderDetail(s, {scroll:true});
    });
    tr.addEventListener("click", () => {
      selectedSignalKey = signalKey(s);
      document.querySelectorAll(".clickable-trade.selected-trade").forEach(row => row.classList.remove("selected-trade"));
      tr.classList.add("selected-trade");
      document.querySelectorAll(".performance-history-card.is-selected").forEach(card => card.classList.remove("is-selected"));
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
  renderMobileHistory(visible);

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

// A read-only comparison of the server-owned decisive cohort. Do not infer
// real PnL, classify PAPER exits or calculate a replacement win-rate.
function renderLaneComparison() {
  const host = $("performanceLaneChart");
  if (!host) return;
  host.replaceChildren();
  const rows = performanceEvidence?.signal_dev?.lane_metrics;
  if (!Array.isArray(rows) || !rows.length) {
    const empty = document.createElement("p");
    empty.className = "performance-lane-chart-empty";
    empty.textContent = "Belum ada data evidence per gaya untuk periode ini.";
    host.append(empty);
    return;
  }
  const sourceStatus = String(performanceEvidence?.ui?.status || "UNAVAILABLE");
  if (sourceStatus !== "FRESH") {
    const notice = document.createElement("p");
    notice.className = "performance-lane-chart-warning";
    notice.textContent = "Perhatian: bukti berstatus " + sourceStatus + ". Angka berasal dari snapshot terakhir, bukan kondisi real-time.";
    host.append(notice);
  }
  const styles = [["FAST", "Scalping"], ["MEDIUM", "Day Trading"], ["SWING", "Swing Trading"]];
  for (const [lane, name] of styles) {
    const row = rows.find(item => String(item?.lane || "").toUpperCase() === lane);
    const article = document.createElement("article");
    article.className = "performance-lane-chart-item";
    const title = document.createElement("div");
    title.className = "performance-lane-chart-label";
    const strong = document.createElement("strong");
    strong.textContent = name;
    const code = document.createElement("span");
    code.textContent = lane;
    title.append(strong, code);
    const count = document.createElement("p");
    count.className = "performance-lane-chart-count";
    const decisive = row?.decisive == null ? NaN : Number(row.decisive);
    const tp1 = row?.tp1_plus == null ? NaN : Number(row.tp1_plus);
    const percent = row?.decisive_tp1_rate_pct == null ? NaN : Number(row.decisive_tp1_rate_pct);
    const valid = Number.isFinite(decisive) && Number.isFinite(tp1) && Number.isFinite(percent)
      && Number.isInteger(decisive) && Number.isInteger(tp1) && decisive > 0
      && tp1 >= 0 && tp1 <= decisive && percent >= 0 && percent <= 100;
    if (valid) {
      const meter = document.createElement("meter");
      meter.className = "performance-lane-chart-meter";
      meter.min = 0;
      meter.max = 100;
      meter.value = percent;
      meter.setAttribute("aria-label", name + ": " + percent.toFixed(1) + "% TP1 dari hasil decisive");
      count.textContent = tp1 + " dari " + decisive + " hasil decisive mencapai TP1 · " + percent.toFixed(1) + "%";
      article.append(title, meter, count);
    } else {
      count.textContent = row && decisive === 0 ? "Belum ada hasil decisive untuk dinilai" :
        row ? "Angka evidence belum lengkap atau tidak valid" : "Belum ada data untuk gaya ini";
      article.append(title, count);
    }
    host.append(article);
  }
}

function renderPerformanceEvidence() {
  renderLaneComparison();
  const laneBody = $("lanePerformanceRows");
  const regimeBody = $("regimePerformanceRows");
  const horizonBody = $("horizonPerformanceRows");
  if (!performanceEvidence) {
    laneBody.innerHTML = '<tr><td colspan="8" class="loading">Performance evidence tidak tersedia.</td></tr>';
    regimeBody.innerHTML = '<tr><td colspan="8" class="loading">Regime evidence tidak tersedia.</td></tr>';
    horizonBody.innerHTML = '<tr><td colspan="5" class="loading">A2 evidence tidak tersedia.</td></tr>';
    $("perfEvidenceStatus").textContent = "UNAVAILABLE";
    $("a2CohortBadge").textContent = "UNAVAILABLE";
    return;
  }

  const laneRows = performanceEvidence.signal_dev?.lane_metrics || [];
  laneBody.innerHTML = laneRows.map(row =>
    "<tr>" +
      '<td><span class="lane-badge ' + String(row.lane || "").toLowerCase() + '">' + esc(row.lane || "—") + "</span></td>" +
      "<td>" + value(row.signals) + "</td>" +
      "<td>" + value(row.filled) + "</td>" +
      "<td>" + value(row.decisive) + "</td>" +
      "<td>" + value(row.tp1_plus) + "</td>" +
      "<td>" + value(row.invalid_before_tp1) + "</td>" +
      "<td>" + value(row.pre_tp1_failure) + "</td>" +
      "<td>" + (row.decisive_tp1_rate_pct == null ? "—" : Number(row.decisive_tp1_rate_pct).toFixed(1) + "%") + "</td>" +
    "</tr>"
  ).join("") || '<tr><td colspan="8" class="loading">Lane evidence kosong.</td></tr>';

  const regimeRows = performanceEvidence.signal_dev?.btc_regime_metrics || [];
  regimeBody.innerHTML = regimeRows.map(row =>
    "<tr>" +
      "<td>" + esc(row.lane || "—") + "</td>" +
      "<td><strong>" + esc(row.macro_regime || "—") + "</strong></td>" +
      "<td>" + value(row.signals) + "</td>" +
      "<td>" + value(row.decisive) + "</td>" +
      "<td>" + value(row.tp1_plus) + "</td>" +
      "<td>" + value(row.invalid_before_tp1) + "</td>" +
      "<td>" + value(row.pre_tp1_failure) + "</td>" +
      "<td>" + (row.decisive_tp1_rate_pct == null ? "—" : Number(row.decisive_tp1_rate_pct).toFixed(1) + "%") + "</td>" +
    "</tr>"
  ).join("") || '<tr><td colspan="8" class="loading">Regime evidence kosong.</td></tr>';

  const horizons = performanceEvidence.multi_horizon?.horizons || {};
  const preferred = ["1h","3h","6h","12h","24h","48h","72h","5d","7d"];
  horizonBody.innerHTML = preferred.filter(k => horizons[k]).map(k => {
    const row = horizons[k] || {};
    return "<tr>" +
      "<td><strong>" + esc(k) + "</strong></td>" +
      "<td>" + value(row.mature_complete) + "</td>" +
      "<td>" + value(row.partial) + "</td>" +
      '<td class="pos">' + fmtPct(row.median_mfe_pct,2) + "</td>" +
      '<td class="neg">' + fmtPct(row.median_mae_pct,2) + "</td>" +
    "</tr>";
  }).join("") || '<tr><td colspan="5" class="loading">A2 horizon evidence kosong.</td></tr>';

  $("perfEvidenceStatus").className = "pill early";
  $("perfEvidenceStatus").textContent = "SIGNAL DEV · READ ONLY";
  const a2 = performanceEvidence.multi_horizon || {};
  $("a2CohortBadge").className = "pill discovery";
  $("a2CohortBadge").textContent = "A2 · " + value(a2.dataset_row_count) + " rows";
}

function renderPerformanceRegistry() {
  const wanted = new Set([
    "A2_MULTI_HORIZON_OUTCOME",
    "R4_FORWARD_OUTCOME",
    "R4_1_TARGET_PROFILE",
    "R5_FORWARD_PROMOTION_COHORT",
  ]);
  const rows = (evidencePayload?.items || []).filter(row => wanted.has(row.evidence_id));
  $("performanceEvidenceCards").innerHTML = rows.map(row =>
    '<article class="sonar-evidence-card">' +
      '<div class="sonar-evidence-head"><strong>' + esc(row.label || row.evidence_id) + "</strong>" +
      '<span class="pill ' + (row.technical_health === "FRESH" ? "early" : row.technical_health === "BROKEN" ? "hot" : "discovery") + '">' +
      esc(row.technical_health || "—") + "</span></div>" +
      '<div class="sonar-evidence-meta"><span class="pill low">' + esc(row.maturity || "—") + "</span>" +
      '<span class="muted">sample ' + esc(row.sample_count ?? "—") + " · decisive " + esc(row.decisive_count ?? "—") + "</span></div>" +
      "<p>" + esc(row.purpose || "—") + "</p>" +
      '<div class="sonar-evidence-next"><span>Next</span><b>' + esc(row.next_action || "WAIT") + "</b></div>" +
      '<small>review_ready=' + esc(row.review_ready === true) + " · promotion_ready=" + esc(row.promotion_ready === true) + "</small>" +
    "</article>"
  ).join("") || '<div class="loading">Performance registry evidence belum tersedia.</div>';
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
    const [perfResult, evidenceResult, registryResult] = await Promise.allSettled([
      fetch("/api/v2/performance?" + performanceQuery().toString(), {cache:"no-store"}).then(r => {
        if (!r.ok) throw new Error("performance unavailable");
        return r.json();
      }),
      fetch("/api/v2/performance/evidence?period=" + encodeURIComponent($("period").value || "all"), {cache:"no-store"}).then(r => {
        if (!r.ok) throw new Error("performance evidence unavailable");
        return r.json();
      }),
      fetch("/api/v2/research/evidence", {cache:"no-store"}).then(r => {
        if (!r.ok) throw new Error("registry unavailable");
        return r.json();
      }),
    ]);
    payload = perfResult.status === "fulfilled" ? perfResult.value : null;
    performanceEvidence = evidenceResult.status === "fulfilled" ? evidenceResult.value : null;
    evidencePayload = registryResult.status === "fulfilled" ? registryResult.value : null;
    const ui = payload?.ui || {};
    const periodMeta = payload?.period || {};
    const cohortText = periodMeta.mode === "CALENDAR_WIB"
      ? " · cakupan " + (periodMeta.cohort_basis || "—") + " · kalender WIB"
      : "";
    const statusLabel = code => ({
      FRESH:"Data terbaru (FRESH)", UPDATING:"Sedang diperbarui (UPDATING)",
      STALE:"Perlu diperbarui (STALE)", UNAVAILABLE:"Data tidak tersedia (UNAVAILABLE)"
    }[code] || (code || "Data tidak tersedia (UNAVAILABLE)"));
    $("perfStatus").textContent =
      statusLabel(ui.status) + " · Data per " + time(ui.source_evaluated_at) +
      " · Bukti analisis: " + statusLabel(performanceEvidence?.ui?.status) +
      cohortText + " · Hanya laporan, bukan izin transaksi";
    render({preserveScroll:true});
    renderPerformanceEvidence();
    renderPerformanceRegistry();
    // Let the daily report follow the existing Performance refresh timer.
    window.dispatchEvent(new Event("performance:refreshed"));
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
