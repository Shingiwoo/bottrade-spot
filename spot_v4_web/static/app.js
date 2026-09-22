const state = { payload: null, selected: null };
const AUTO_REFRESH_MS = 30000;
const ACTIVE_PIN_STORAGE_KEY = "canonicalBSActiveSignalPinsV1";

function loadActivePins() {
  try {
    const raw = JSON.parse(localStorage.getItem(ACTIVE_PIN_STORAGE_KEY) || "[]");
    return new Set(Array.isArray(raw) ? raw.map(String) : []);
  } catch (_) {
    return new Set();
  }
}

function saveActivePins(pins) {
  localStorage.setItem(ACTIVE_PIN_STORAGE_KEY, JSON.stringify([...pins]));
}

function toggleActivePin(signalId) {
  const pins = loadActivePins();
  if (pins.has(signalId)) pins.delete(signalId);
  else pins.add(signalId);
  saveActivePins(pins);
  renderActiveRows(state.payload || {});
}

function trackedSignalRows(payload) {
  const pins = loadActivePins();
  const active = Array.isArray(payload.active_signals)
    ? payload.active_signals
    : [];
  const history = Array.isArray(payload.signal_history)
    ? payload.signal_history
    : [];

  const byId = new Map();
  active.forEach(row => {
    const id = String(row.signal_id || "");
    if (id) byId.set(id, row);
  });

  history.forEach(row => {
    const id = String(row.signal_id || "");
    if (!id || !pins.has(id) || byId.has(id)) return;
    byId.set(id, row);
  });

  return [...byId.values()].sort((a, b) => {
    const aPinned = pins.has(String(a.signal_id || "")) ? 1 : 0;
    const bPinned = pins.has(String(b.signal_id || "")) ? 1 : 0;
    if (aPinned !== bPinned) return bPinned - aPinned;
    return String(b.decision_at || "").localeCompare(String(a.decision_at || ""));
  });
}

let autoRefreshTimer = null;
let nextRefreshAt = Date.now() + AUTO_REFRESH_MS;

const $ = (id) => document.getElementById(id);

function fmtPct(v, digits=1) {
  if (v == null) return "—";
  const n = Number(v);
  const sign = n > 0 ? "+" : "";
  return `${sign}${n.toFixed(digits)}%`;
}

function pctClass(v) {
  const n = Number(v ?? 0);
  return n > 0 ? "pos" : n < 0 ? "neg" : "";
}

function fmtNum(v, digits=1) {
  return v == null ? "—" : Number(v).toFixed(digits);
}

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

function localTime(iso) {
  if (!iso) return "—";
  const d = new Date(iso);
  return d.toLocaleString("id-ID", {
    timeZone: "Asia/Jakarta",
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit"
  }) + " WIB";
}

function statusClass(status) {
  if (status === "HOT_ROTATION") return "hot";
  if (status === "EARLY_ROTATION") return "early";
  if (status === "DISCOVERY") return "discovery";
  return "low";
}

function statusLabel(status) {
  return String(status || "UNKNOWN").replaceAll("_", " ");
}

function bsDevLabel(c) {
  return statusLabel(c.bs_dev?.bs_dev_state || "PENDING");
}

async function copyText(text) {
  try {
    await navigator.clipboard.writeText(text);
  } catch (_) {
    const el = document.createElement("textarea");
    el.value = text;
    document.body.appendChild(el);
    el.select();
    document.execCommand("copy");
    el.remove();
  }
  showToast("Copied");
}

function showToast(msg) {
  const el = $("toast");
  el.textContent = msg;
  el.classList.add("show");
  clearTimeout(showToast.timer);
  showToast.timer = setTimeout(() => el.classList.remove("show"), 1400);
}

function updateAutoRefreshStatus() {
  const el = $("autoRefreshStatus");
  if (!el) return;
  const remaining = Math.max(0, Math.ceil((nextRefreshAt - Date.now()) / 1000));
  el.textContent = `Auto 30s · next ${remaining}s · Unified BS`;
}

function scheduleAutoRefresh() {
  clearTimeout(autoRefreshTimer);
  nextRefreshAt = Date.now() + AUTO_REFRESH_MS;
  updateAutoRefreshStatus();
  autoRefreshTimer = setTimeout(async () => {
    await loadData(false);
    scheduleAutoRefresh();
  }, AUTO_REFRESH_MS);
}

function detailText(c, rank=null) {
  const lines = [
    "FRESH ROTATION",
    rank ? `Rank: #${rank}` : null,
    `Coin: ${c.symbol}`,
    `Score: ${fmtNum(c.total_score,1)}`,
    `Status: ${statusLabel(c.status)}`,
    `Rotation: ${c.rotation_state || "-"}`,
    `Flow: ${c.flow_state || "-"}`,
    `Freshness: ${c.freshness_state || "-"}`,
    `Room State: ${c.room_state || "-"}`,
    `BS Dev: ${bsDevLabel(c)}`,
    `Market: ${c.bs_dev?.market_state || "-"}`,
    `Market Reason: ${c.bs_dev?.market_reason || "-"}`,
    `BS Plan: ${c.bs_dev?.bs_plan_state || "-"}`,
    `Nearest Resistance Room (obs): ${c.bs_dev?.room_available_pct == null ? "-" : fmtPct(c.bs_dev.room_available_pct)}`,
    `BS Signal ID: ${c.bs_dev?.signal_id || "-"}`,
    `BS Blockers: ${(c.bs_dev?.failures || []).join(", ") || "-"}`,
    "",
    `24H: ${fmtPct(c.change_24h_pct)}`,
    `7D: ${fmtPct(c.return_7d_pct)}`,
    `D1 / EMA50: ${fmtPct(c.ema50_d1_distance_pct)}`,
    `RS24 vs BTC: ${fmtPct(c.rs_24h_vs_btc_pct)}`,
    `RS7 vs BTC: ${fmtPct(c.rs_7d_vs_btc_pct)}`,
    `Room: ${fmtPct(c.room_to_30d_high_pct)}`,
    `Vol 1H: ${fmtNum(c.volume_accel_1h,2)}x`,
    `Vol 4H: ${fmtNum(c.volume_accel_4h,2)}x`,
    `Taker Buy: ${fmtPct(Number(c.taker_buy_ratio_1h || 0) * 100)}`,
    `4H: ${c.structure_4h}`,
    `1H: ${c.structure_1h}`,
    "",
    `Reasons: ${(c.reasons || []).join(", ") || "-"}`,
    "",
    "Ranking discovery — BUKAN BUY / READY."
  ];
  return lines.filter(v => v !== null).join("\n");
}

function activeSignalText(s, index=null) {
  const next = s.next_target || {};
  const lines = [
    s.terminal ? "SIGNAL DEV — PINNED TERMINAL" : "SIGNAL DEV ACTIVE",
    index ? `#${index}` : null,
    `Coin: ${s.symbol}`,
    `Status: ${statusLabel(s.ui_status)}`,
    `Lifecycle: ${statusLabel(s.lifecycle_state)}`,
    `Signal ID: ${s.signal_id}`,
    `Decision: ${localTime(s.decision_at)}`,
    `Entry Ref: ${fmtPrice(s.entry_reference)}`,
    `Fill: ${s.fill_price == null ? "-" : fmtPrice(s.fill_price)}`,
    `Invalid: ${fmtPrice(s.invalid_below)}`,
    `TP Progress: ${s.highest_tp_hit || 0}/${s.target_count || 0}`,
    `Next TP: ${next.label || "-"} ${next.price == null ? "" : fmtPrice(next.price)}`.trim(),
    `Now / MFE / MAE: ${s.current_move_pct == null ? "-" : fmtPct(s.current_move_pct)} / ${fmtPct(s.mfe_pct || 0)} / ${fmtPct(s.mae_pct || 0)}`,
    `Market: ${s.market_state || "-"}`,
    `Macro: ${s.macro_regime || "-"}`,
    "",
    "DEV / PAPER ONLY"
  ];
  return lines.filter(v => v !== null).join("\n");
}

function activeSignalsText() {
  if (!state.payload) return "";
  const rows = trackedSignalRows(state.payload);
  const lines = [
    "SIGNAL DEV — ACTIVE / PINNED",
    `Rows: ${rows.length}`,
    ""
  ];
  rows.forEach((s, i) => lines.push(activeSignalText(s, i + 1), ""));
  if (!rows.length) lines.push("Tidak ada signal aktif.");
  return lines.join("\n").trim();
}

function top10Text() {
  if (!state.payload) return "";
  const meta = state.payload.metadata || {};
  const rows = state.payload.rotation_candidates || state.payload.candidates || [];
  const lines = [
    "FRESH ROTATION TOP 10",
    `Captured: ${localTime(meta.captured_at_utc)}`,
    ""
  ];
  rows.forEach((c, i) => {
    lines.push(
      `${i+1}. ${c.symbol} | ${fmtNum(c.total_score,1)} | ${statusLabel(c.status)} | BS ${bsDevLabel(c)} | Market ${c.bs_dev?.market_state || "-"} | Flow ${c.flow_state || "-"} | Fresh ${c.freshness_state || "-"} | 24H ${fmtPct(c.change_24h_pct)} | 7D ${fmtPct(c.return_7d_pct)} | EMA50 ${fmtPct(c.ema50_d1_distance_pct)} | RS24/BTC ${fmtPct(c.rs_24h_vs_btc_pct)} | Room ${fmtPct(c.room_to_30d_high_pct)} | Vol1H ${fmtNum(c.volume_accel_1h,2)}x | Taker ${fmtPct(Number(c.taker_buy_ratio_1h||0)*100)}`
    );
  });
  lines.push("", "Ranking discovery — BUKAN BUY / READY.");
  return lines.join("\n");
}

function renderMeta(payload) {
  const m = payload.metadata || {};
  $("captured").textContent = localTime(m.captured_at_utc);
  $("universe").textContent = m.canonical_crypto_universe ?? "—";
  $("stage1").textContent = m.stage1_selected ?? "—";
  $("stage2").textContent = m.stage2_selected ?? "—";
  $("topn").textContent = m.top_n ?? (payload.candidates || []).length;
  $("activeCount").textContent = (payload.active_signals || []).length;
  $("subtitle").textContent = `Unified BS · ${payload.ui?.status || "UNKNOWN"} · Signal Dev / PAPER`;
  $("sourceStatus").textContent = payload.ui?.message || "";
  $("servedAt").textContent = `UI served: ${localTime(payload.ui?.served_at_utc)}`;
}

function renderRows(payload) {
  const tbody = $("rows");
  tbody.innerHTML = "";
  (payload.rotation_candidates || payload.candidates || []).forEach((c, idx) => {
    const tr = document.createElement("tr");
    if (state.selected?.symbol === c.symbol) tr.classList.add("selected");
    tr.innerHTML = `
      <td>${c.rotation_rank ?? (idx + 1)}</td>
      <td class="coin">${c.symbol}</td>
      <td class="score">${fmtNum(c.total_score, 1)}</td>
      <td><span class="pill ${statusClass(c.status)}">${statusLabel(c.status)}</span></td>
      <td><strong>${bsDevLabel(c)}</strong></td>
      <td><strong>${c.bs_dev?.market_state || "—"}</strong></td>
      <td>${c.flow_state || "—"}</td>
      <td>${c.freshness_state || "—"}</td>
      <td class="${pctClass(c.change_24h_pct)}">${fmtPct(c.change_24h_pct)}</td>
      <td class="${pctClass(c.return_7d_pct)}">${fmtPct(c.return_7d_pct)}</td>
      <td class="${pctClass(c.ema50_d1_distance_pct)}">${fmtPct(c.ema50_d1_distance_pct)}</td>
      <td class="${pctClass(c.rs_24h_vs_btc_pct)}">${fmtPct(c.rs_24h_vs_btc_pct)}</td>
      <td class="${pctClass(c.rs_7d_vs_btc_pct)}">${fmtPct(c.rs_7d_vs_btc_pct)}</td>
      <td>${fmtPct(c.room_to_30d_high_pct)}</td>
      <td>${fmtNum(c.volume_accel_1h, 2)}x</td>
      <td>${fmtPct(Number(c.taker_buy_ratio_1h || 0) * 100)}</td>
      <td>${c.structure_4h || "—"}</td>
      <td>${c.structure_1h || "—"}</td>
      <td class="copy-cell">
        <button class="btn mini coin-copy">Coin</button>
        <button class="btn mini detail-copy">Detail</button>
      </td>
    `;
    const rank = c.rotation_rank ?? (idx + 1);
    tr.addEventListener("click", () => selectCandidate(c, rank));
    tr.querySelector(".coin-copy").addEventListener("click", (ev) => {
      ev.stopPropagation();
      copyText(c.symbol);
    });
    tr.querySelector(".detail-copy").addEventListener("click", (ev) => {
      ev.stopPropagation();
      copyText(detailText(c, rank));
    });
    tbody.appendChild(tr);
  });

  if (!(payload.rotation_candidates || payload.candidates || []).length) {
    tbody.innerHTML = '<tr><td colspan="19" class="loading">Belum ada kandidat.</td></tr>';
  }
}

function renderActiveRows(payload) {
  const tbody = $("activeRows");
  tbody.innerHTML = "";
  const rows = trackedSignalRows(payload);
  const pins = loadActivePins();

  rows.forEach((s, idx) => {
    const signalId = String(s.signal_id || "");
    const isPinned = pins.has(signalId);
    const isTerminal = Boolean(s.terminal);
    const isInvalid = String(s.lifecycle_state || "").toUpperCase() === "INVALID";
    const next = s.next_target || {};
    const tr = document.createElement("tr");
    if (isPinned) tr.classList.add("user-pinned");
    if (isTerminal) tr.classList.add("terminal-row");
    if (isPinned && isInvalid) tr.classList.add("terminal-invalid");

    let statusClassName = "hot";
    if (s.ui_status === "SIGNAL_READY") statusClassName = "early";
    else if (isInvalid) statusClassName = "invalid";
    else if (isTerminal) statusClassName = "low";

    tr.innerHTML = `
      <td>${idx + 1}</td>
      <td class="pin-cell">
        <button
          class="btn mini pin-toggle ${isPinned ? "pinned" : ""}"
          title="${isPinned ? "Lepas pin posisi saya" : "Pin coin yang saya entry"}"
          aria-label="${isPinned ? "Unpin" : "Pin"} ${s.symbol}"
        >${isPinned ? "📌" : "📍"}</button>
      </td>
      <td class="coin">${isPinned ? "📌 " : ""}${s.symbol}</td>
      <td><span class="pill ${statusClassName}">${statusLabel(s.ui_status)}</span></td>
      <td><strong>${statusLabel(s.lifecycle_state)}</strong></td>
      <td class="mono">${s.public_signal_id || "Belum ditetapkan"}</td>
      <td>${localTime(s.decision_at)}</td>
      <td>${fmtPrice(s.entry_reference)}</td>
      <td>${s.fill_price == null ? "—" : fmtPrice(s.fill_price)}</td>
      <td>${fmtPrice(s.invalid_below)}</td>
      <td>${s.highest_tp_hit || 0}/${s.target_count || 0}</td>
      <td>${next.label || "—"} ${next.price == null ? "" : fmtPrice(next.price)}</td>
      <td>
        <span class="${pctClass(s.current_move_pct)}">${s.current_move_pct == null ? "—" : fmtPct(s.current_move_pct)}</span>
        / ${fmtPct(s.mfe_pct || 0)} / ${fmtPct(s.mae_pct || 0)}
      </td>
      <td class="copy-cell"><button class="btn mini active-copy icon-only" title="Copy signal" aria-label="Copy signal">📋</button></td>
    `;

    tr.querySelector(".pin-toggle").addEventListener("click", (ev) => {
      ev.stopPropagation();
      toggleActivePin(signalId);
    });
    tr.querySelector(".active-copy").addEventListener("click", (ev) => {
      ev.stopPropagation();
      copyText(activeSignalText(s, idx + 1));
    });
    tbody.appendChild(tr);
  });

  if (!rows.length) {
    tbody.innerHTML = '<tr><td colspan="14" class="loading">Tidak ada signal READY / ACTIVE atau pinned position.</td></tr>';
  }
}

function selectCandidate(c, rank) {
  state.selected = { ...c, rank };
  renderRows(state.payload);
  const reasons = (c.reasons || []).map(x => `<span class="reason">${x}</span>`).join("");
  $("detail").className = "detail";
  $("detail").innerHTML = `
    <div class="detail-grid">
      <div><span>Coin</span><strong>${c.symbol}</strong></div>
      <div><span>Rank / Score</span><strong>#${rank} · ${fmtNum(c.total_score,1)}</strong></div>
      <div><span>Status</span><strong>${statusLabel(c.status)}</strong></div>
      <div><span>BS Dev</span><strong>${bsDevLabel(c)}</strong></div>
      <div><span>Market</span><strong>${c.bs_dev?.market_state || "—"} · ${c.bs_dev?.market_reason || "—"}</strong></div>
      <div><span>BS Plan</span><strong>${c.bs_dev?.bs_plan_state || "—"}</strong></div>
      <div><span>Nearest Resistance Room (obs)</span><strong>${c.bs_dev?.room_available_pct == null ? "—" : fmtPct(c.bs_dev.room_available_pct)}</strong></div>
      <div><span>Signal Dev ID</span><strong>${c.bs_dev?.signal_id || "—"}</strong></div>
      <div><span>Macro Regime</span><strong>${c.bs_dev?.macro_regime || "—"}</strong></div>
      <div><span>Rotation</span><strong>${c.rotation_state || "—"}</strong></div>
      <div><span>Flow</span><strong>${c.flow_state || "—"} (${c.flow_admission_count ?? "—"}/4)</strong></div>
      <div><span>Freshness</span><strong>${c.freshness_state || "—"}</strong></div>
      <div><span>Room</span><strong>${fmtPct(c.room_to_30d_high_pct)} · ${c.room_state || "—"}</strong></div>
      <div><span>24H / 7D</span><strong>${fmtPct(c.change_24h_pct)} / ${fmtPct(c.return_7d_pct)}</strong></div>
      <div><span>D1 / EMA50</span><strong>${fmtPct(c.ema50_d1_distance_pct)}</strong></div>
      <div><span>RS24 / RS7 BTC</span><strong>${fmtPct(c.rs_24h_vs_btc_pct)} / ${fmtPct(c.rs_7d_vs_btc_pct)}</strong></div>
      <div><span>Vol 1H / Taker</span><strong>${fmtNum(c.volume_accel_1h,2)}x / ${fmtPct(Number(c.taker_buy_ratio_1h||0)*100)}</strong></div>
      <div><span>4H</span><strong>${c.structure_4h}</strong></div>
      <div><span>1H</span><strong>${c.structure_1h}</strong></div>
      <div><span>Structure Score</span><strong>${fmtNum(c.score_structure,1)}</strong></div>
      <div><span>Flow Score</span><strong>${fmtNum(c.score_flow,1)}</strong></div>
    </div>
    <div class="reasons">${reasons || '<span class="muted">No reasons</span>'}</div>
    <div class="reasons" style="margin-top:10px">
      ${(c.bs_dev?.failures || []).map(x => `<span class="reason">BS: ${x}</span>`).join("") || '<span class="muted">BS blockers: none / pending</span>'}
    </div>
  `;
  $("copyDetailBtn").disabled = false;
}

async function loadData(show=false) {
  try {
    const response = await fetch("/api/latest", { cache: "no-store" });
    if (!response.ok) throw new Error(await response.text());
    const payload = await response.json();

    state.payload = payload;

    if (state.selected) {
      const visible = state.payload.rotation_candidates || state.payload.candidates || [];
      const replacement = visible.find(c => c.symbol === state.selected.symbol);
      if (replacement) {
        state.selected = {
          ...replacement,
          rank: replacement.rotation_rank ?? (visible.indexOf(replacement) + 1)
        };
      } else {
        state.selected = null;
      }
    }

    renderMeta(state.payload);
    renderRows(state.payload);
    renderActiveRows(state.payload);
    if (state.selected) selectCandidate(state.selected, state.selected.rank);
    if (!state.selected) { $("detail").textContent = "Belum ada coin dipilih."; $("copyDetailBtn").disabled = true; }
    if (show) showToast("Data refreshed");
  } catch (err) {
    state.payload = null;
    state.selected = null;
    renderMeta({});
    renderRows({});
    renderActiveRows({});
    $("detail").textContent = "Data tidak tersedia.";
    $("copyDetailBtn").disabled = true;
    $("sourceStatus").textContent = "Data canonical tidak tersedia. Tunggu pembaruan; tidak memakai data lama.";
    $("subtitle").textContent = "API unavailable";
  }
}

$("refreshBtn").addEventListener("click", async () => {
  await loadData(true);
  scheduleAutoRefresh();
});
$("copyTopBtn").addEventListener("click", () => copyText(top10Text()));
$("copyActiveBtn").addEventListener("click", () => copyText(activeSignalsText()));
$("copyDetailBtn").addEventListener("click", () => {
  if (state.selected) copyText(detailText(state.selected, state.selected.rank));
});

loadData().finally(scheduleAutoRefresh);
updateAutoRefreshStatus();
setInterval(updateAutoRefreshStatus, 1000);
