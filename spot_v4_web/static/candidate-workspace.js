const $ = (id) => document.getElementById(id);
const workspaceState = {
  requestVersion: 0,
  symbol: null,
  source: null,
  charts: {
    A: {interval:"5m", requestVersion:0, abort:null, payload:null},
    B: {interval:"15m", requestVersion:0, abort:null, payload:null},
    C: {interval:"1h", requestVersion:0, abort:null, payload:null},
  },
};

function escapeHtml(value) {
  return String(value ?? "—")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function normalizeCandidateSymbol(value) {
  let raw = String(value || "").trim().toUpperCase().replace(/\s+/g, "");
  if (!raw || !/^[A-Z0-9]+$/.test(raw) || raw.length > 32) return null;
  if (!raw.endsWith("USDT")) raw += "USDT";
  if (raw === "USDT" || raw.length <= 4) return null;
  return raw;
}

function fmtPrice(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return n >= 1000
    ? n.toLocaleString("en-US", { maximumFractionDigits: 2 })
    : n.toLocaleString("en-US", { maximumFractionDigits: 10 });
}

function fmtPct(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  return (n >= 0 ? "+" : "") + n.toFixed(2) + "%";
}

function ageText(iso) {
  if (!iso) return "age —";
  const ms = Date.now() - new Date(iso).getTime();
  if (!Number.isFinite(ms)) return "age —";
  const sec = Math.max(0, Math.floor(ms / 1000));
  if (sec < 60) return "age " + sec + "s";
  return "age " + Math.floor(sec / 60) + "m";
}

function renderError(message) {
  const el = $("candidateSearchError");
  el.hidden = !message;
  el.textContent = message || "";
}

function renderMarketContext(payload) {
  const ref = payload?.market_reference || {};
  $("cwBtcPrice").textContent = ref.btc_usdt_price == null ? "—" : "$" + fmtPrice(ref.btc_usdt_price);
  $("cwBtcMove").textContent = "1H " + fmtPct(ref?.btc_context?.btc_ret_1h_pct);
  $("cwUsdtD").textContent = ref.usdt_d_pct == null ? "—" : Number(ref.usdt_d_pct).toFixed(4) + "%";
  const u1h = ref.usdt_d_1h_change_pct ?? ref?.usdt_d_context?.usdt_d_frames?.["1h"]?.change_pct;
  $("cwUsdtDMove").textContent = "1H " + fmtPct(u1h);

  const market = payload?.market_stream || {};
  const freshness = market.freshness || {};
  $("cwMarketStatus").textContent = market.status || "—";
  $("cwMarketAge").textContent = freshness.max_event_age_ms == null
    ? "age —"
    : "age " + Math.round(Number(freshness.max_event_age_ms) / 1000) + "s";

  $("cwBsStatus").textContent = payload?.bs?.source_status || "—";
  $("cwBsAge").textContent = ageText(payload?.bs?.source_evaluated_at);
  $("cwOpenCount").textContent = payload?.open_count ?? "—";
  $("cwUpdatedAt").textContent = payload?.source_evaluated_at
    ? new Date(payload.source_evaluated_at).toLocaleString("id-ID", { timeZone: "Asia/Jakarta" }) + " WIB"
    : "—";
}

function detailRows(rows) {
  return rows
    .filter(([,value]) => value !== null && value !== undefined && value !== "")
    .map(([label,value]) => "<dt>" + escapeHtml(label) + "</dt><dd>" + escapeHtml(value) + "</dd>")
    .join("");
}

function renderCandidateDetail(payload) {
  const detail = payload?.candidate_detail || {};
  const detection = detail.detection_evidence || {};
  const early = detection.early_evidence || {};
  const sonar = detection.sonar || {};
  const structure = detail.full_structure || {};
  const targets = detail.extended_targets || {};
  const identity = detail.identity || {};
  const reasons = Array.isArray(detection.reasons) ? detection.reasons : [];
  const blocker = structure.root_blocker || {};
  const targetRows = Array.isArray(targets.targets) ? targets.targets : [];

  $("candidateDetailSummary").textContent = "Candidate Detail / BS Plan — " + (payload?.symbol || "—");

  const planHtml = targets.available
    ? "<ul>" + targetRows.map(t => "<li><strong>" + escapeHtml(t.label || ("TP" + (t.level ?? ""))) +
        "</strong> · " + escapeHtml(fmtPrice(t.price)) + " · " + escapeHtml(fmtPct(t.return_pct)) + "</li>").join("") + "</ul>"
    : '<div class="detail-empty">CURRENT PLAN = NONE · tidak membuat Entry / SL / TP sintetis.</div>';

  $("workspaceDetail").innerHTML = `
    <div class="workspace-detail-grid">
      <section class="workspace-detail-card">
        <h3>Current BS</h3>
        <dl>${detailRows([
          ["Candidate", payload?.bs?.current_candidate ? "YES" : "NO"],
          ["Plan", payload?.bs?.current_plan || "NONE"],
          ["Opportunity", identity.opportunity_id || "NONE"],
          ["Generation", identity.generation_id || "NONE"],
          ["Sonar", sonar.current_state || "—"],
          ["Sonar Score", sonar.current_score ?? "—"],
        ])}</dl>
      </section>
      <section class="workspace-detail-card">
        <h3>Structure / Qualification</h3>
        <dl>${detailRows([
          ["4H", structure.structure_4h || "—"],
          ["1H", structure.structure_1h || "—"],
          ["Flow", structure.flow_state || "—"],
          ["Freshness", structure.freshness_state || "—"],
          ["Room (obs)", structure.room_to_30d_high_pct == null ? "—" : fmtPct(structure.room_to_30d_high_pct)],
          ["Root Blocker", blocker.code ? ("[" + (blocker.phase || "—") + "] " + blocker.code) : "NONE"],
        ])}</dl>
      </section>
      <section class="workspace-detail-card">
        <h3>Detection Evidence</h3>
        <dl>${detailRows([
          ["Current Rotation", detection.candidate_present ? "YES" : "NO"],
          ["Early Evidence", early.available ? "YES" : "NO"],
          ["External Persistent", early.external_persistent ? "YES" : "NO"],
          ["Current BS Join", early.current_bs_joined ? "CAUSAL" : "NO"],
          ["Reasons", reasons.length ? reasons.slice(0, 8).join(" · ") : "—"],
        ])}</dl>
      </section>
      <section class="workspace-detail-card">
        <h3>Current Canonical Plan</h3>
        ${planHtml}
      </section>
    </div>
  `;
}

const CHART_SLOTS = ["A", "B", "C"];
const CHART_INTERVALS = new Set(["5m", "15m", "30m", "1h", "4h", "1d"]);
const CHART_LIMIT = 180;

function intervalLabel(interval) {
  return String(interval || "").toUpperCase();
}

function resetChart(slot, message="No chart data") {
  const chart = workspaceState.charts[slot];
  if (!chart) return;
  chart.requestVersion += 1;
  if (chart.abort) {
    chart.abort.abort();
    chart.abort = null;
  }
  chart.payload = null;
  const canvas = $("candidateChart" + slot);
  const ctx = canvas?.getContext?.("2d");
  if (ctx && canvas) ctx.clearRect(0, 0, canvas.width, canvas.height);
  $("chart" + slot + "Empty").hidden = false;
  $("chart" + slot + "Empty").textContent = message;
  $("chart" + slot + "Status").textContent = message;
  $("chart" + slot + "Overlay").textContent = "Overlay —";
  $("chart" + slot + "Range").textContent = "—";
  $("chart" + slot + "Title").textContent =
    intervalLabel(chart.interval) + " Price · " + (workspaceState.symbol || "—");
  $("refreshChart" + slot + "Btn").disabled = !workspaceState.symbol;
}

function resetAllCharts(message="No chart data") {
  CHART_SLOTS.forEach(slot => resetChart(slot, message));
}

function priceLabel(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "—";
  if (n >= 1000) return n.toFixed(2);
  if (n >= 1) return n.toFixed(4);
  if (n >= 0.01) return n.toFixed(6);
  return n.toFixed(8);
}

function drawChart(slot, payload) {
  const chart = workspaceState.charts[slot];
  const canvas = $("candidateChart" + slot);
  const frame = $("chart" + slot + "Frame");
  const candles = Array.isArray(payload?.candles) ? payload.candles : [];
  if (!chart || !canvas || !frame || !candles.length) {
    resetChart(slot, "Candle tidak tersedia.");
    return;
  }

  const rect = frame.getBoundingClientRect();
  const width = Math.max(280, Math.floor(rect.width));
  const height = Math.max(250, Math.floor(rect.height));
  const dpr = Math.max(1, Math.min(window.devicePixelRatio || 1, 2));
  canvas.width = Math.floor(width * dpr);
  canvas.height = Math.floor(height * dpr);
  const ctx = canvas.getContext("2d");
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

  const pad = {left:10, right:62, top:12, bottom:26};
  const plotW = Math.max(10, width - pad.left - pad.right);
  const plotH = Math.max(10, height - pad.top - pad.bottom);
  const lows = candles.map(row => Number(row.low)).filter(Number.isFinite);
  const highs = candles.map(row => Number(row.high)).filter(Number.isFinite);
  if (!lows.length || !highs.length) {
    resetChart(slot, "OHLC invalid.");
    return;
  }

  let minP = Math.min(...lows);
  let maxP = Math.max(...highs);
  const rawRange = Math.max(maxP - minP, Math.abs(maxP) * 0.0005, 1e-12);
  minP -= rawRange * 0.06;
  maxP += rawRange * 0.06;
  const range = maxP - minP;
  const y = price => pad.top + (maxP - Number(price)) / range * plotH;

  ctx.clearRect(0, 0, width, height);
  ctx.font = "9px ui-monospace, SFMono-Regular, Menlo, monospace";
  ctx.lineWidth = 1;
  ctx.strokeStyle = "rgba(148,163,184,.16)";
  ctx.fillStyle = "rgba(148,163,184,.72)";

  for (let i = 0; i <= 4; i += 1) {
    const py = pad.top + plotH * i / 4;
    const price = maxP - range * i / 4;
    ctx.beginPath();
    ctx.moveTo(pad.left, py);
    ctx.lineTo(width - pad.right, py);
    ctx.stroke();
    ctx.fillText(priceLabel(price), width - pad.right + 5, py + 3);
  }

  const overlay = payload?.presentation_overlays || {};
  const snrLevels = Array.isArray(overlay.snr_levels) ? overlay.snr_levels : [];
  snrLevels.forEach(level => {
    const price = Number(level.price);
    if (!Number.isFinite(price) || price < minP || price > maxP) return;
    const py = y(price);
    const support = level.side === "SUPPORT";
    ctx.save();
    ctx.setLineDash([5, 4]);
    ctx.lineWidth = level.touch_count >= 2 ? 1.5 : 1;
    ctx.strokeStyle = support ? "rgba(56,217,150,.72)" : "rgba(255,184,76,.72)";
    ctx.fillStyle = support ? "rgba(56,217,150,.9)" : "rgba(255,184,76,.9)";
    ctx.beginPath();
    ctx.moveTo(pad.left, py);
    ctx.lineTo(width - pad.right, py);
    ctx.stroke();
    const prefix = support ? "S" : "R";
    ctx.fillText(prefix + String(level.rank || "") + " " + priceLabel(price), pad.left + 4, Math.max(10, py - 3));
    ctx.restore();
  });

  const step = plotW / candles.length;
  const bodyW = Math.max(1.2, Math.min(6, step * 0.68));
  candles.forEach((row, index) => {
    const x = pad.left + step * index + step / 2;
    const open = Number(row.open);
    const high = Number(row.high);
    const low = Number(row.low);
    const close = Number(row.close);
    const color = close >= open ? "#38d996" : "#ff6b7a";
    ctx.strokeStyle = color;
    ctx.fillStyle = color;
    ctx.beginPath();
    ctx.moveTo(x, y(high));
    ctx.lineTo(x, y(low));
    ctx.stroke();
    const top = Math.min(y(open), y(close));
    const bottom = Math.max(y(open), y(close));
    ctx.fillRect(x - bodyW / 2, top, bodyW, Math.max(1, bottom - top));
  });

  const pivots = Array.isArray(overlay.pivots) ? overlay.pivots : [];
  ctx.font = "bold 9px ui-monospace, SFMono-Regular, Menlo, monospace";
  pivots.forEach(point => {
    const index = Number(point.index);
    const price = Number(point.price);
    if (!Number.isInteger(index) || index < 0 || index >= candles.length || !Number.isFinite(price)) return;
    if (!["HH", "HL", "LH", "LL"].includes(point.label)) return;
    const x = pad.left + step * index + step / 2;
    const py = y(price);
    const highPivot = point.kind === "HIGH";
    ctx.fillStyle = highPivot ? "rgba(255,214,102,.96)" : "rgba(118,208,255,.96)";
    ctx.beginPath();
    ctx.arc(x, py, 2.2, 0, Math.PI * 2);
    ctx.fill();
    ctx.fillText(point.label, Math.max(pad.left, x - 7), highPivot ? Math.max(10, py - 6) : Math.min(height - pad.bottom - 2, py + 13));
  });

  const tickCount = Math.min(5, candles.length);
  ctx.fillStyle = "rgba(148,163,184,.72)";
  for (let i = 0; i < tickCount; i += 1) {
    const index = Math.round(i * (candles.length - 1) / Math.max(1, tickCount - 1));
    const row = candles[index];
    const x = pad.left + step * index + step / 2;
    const d = new Date(Number(row.open_time_ms));
    const label = d.toLocaleString("id-ID", {
      timeZone:"Asia/Jakarta",
      hour:"2-digit",
      minute:"2-digit",
      day: chart.interval === "1d" ? "2-digit" : undefined,
      month: chart.interval === "1d" ? "2-digit" : undefined,
    });
    ctx.fillText(label, Math.max(pad.left, Math.min(x - 22, width - pad.right - 46)), height - 7);
  }

  chart.payload = payload;
  $("chart" + slot + "Empty").hidden = true;
  $("chart" + slot + "Title").textContent = intervalLabel(payload.interval) + " Price · " + payload.symbol;
  $("chart" + slot + "Status").textContent =
    payload.candle_count + " candles · " +
    (payload.cache?.hit ? "cache" : "Binance REST") +
    " · backend " + Number(payload.source_latency_ms || 0).toFixed(0) + "ms";
  $("chart" + slot + "Overlay").textContent =
    "SnR " + snrLevels.length + " · HHHL " + pivots.length +
    " · " + (overlay.provenance || "projection unavailable");
  $("chart" + slot + "Range").textContent =
    priceLabel(candles[0]?.open) + " → " + priceLabel(candles[candles.length - 1]?.close);
  $("refreshChart" + slot + "Btn").disabled = false;
}

async function loadChart(slot, symbol, selectionVersion) {
  const chart = workspaceState.charts[slot];
  const normalized = normalizeCandidateSymbol(symbol);
  if (!chart || !normalized || !CHART_INTERVALS.has(chart.interval)) {
    resetChart(slot, "Chart request invalid.");
    return;
  }

  chart.requestVersion += 1;
  const chartRequestVersion = chart.requestVersion;
  if (chart.abort) chart.abort.abort();
  const controller = new AbortController();
  chart.abort = controller;
  $("chart" + slot + "Status").textContent = "Loading " + intervalLabel(chart.interval) + " candles…";
  $("chart" + slot + "Empty").hidden = false;
  $("chart" + slot + "Empty").textContent = "Loading " + intervalLabel(chart.interval) + " candles…";
  $("refreshChart" + slot + "Btn").disabled = true;

  try {
    const query = new URLSearchParams({interval: chart.interval, limit:String(CHART_LIMIT)});
    const response = await fetch(
      "/api/v2/candidate-chart/" + encodeURIComponent(normalized) + "?" + query.toString(),
      {cache:"no-store", signal:controller.signal}
    );
    const payload = await response.json();
    if (chartRequestVersion !== chart.requestVersion) return;
    if (selectionVersion !== workspaceState.requestVersion) return;
    if (workspaceState.symbol !== normalized) return;
    if (String(payload?.symbol || "").toUpperCase() !== normalized) return;
    if (!response.ok) throw new Error(payload?.detail || ("HTTP_" + response.status));
    if (payload.interval !== chart.interval) return;
    if (payload?.ui?.browser_binance_connections !== 0) return;
    if (payload?.ui?.decision_authority !== "NONE") return;
    if (payload?.ui?.overlay_provenance !== "PRESENTATION_CANDLE_PROJECTION_V1") return;
    if (payload?.ui?.overlay_bs_authority !== false) return;
    if (payload?.presentation_overlays?.decision_authority !== "NONE") return;
    drawChart(slot, payload);
  } catch (err) {
    if (controller.signal.aborted) return;
    if (chartRequestVersion !== chart.requestVersion) return;
    if (selectionVersion !== workspaceState.requestVersion) return;
    resetChart(slot, "Chart " + intervalLabel(chart.interval) + " unavailable · fail closed.");
  } finally {
    if (chart.abort === controller) chart.abort = null;
  }
}

function loadAllCharts(symbol, selectionVersion) {
  CHART_SLOTS.forEach(slot => void loadChart(slot, symbol, selectionVersion));
}

function renderWorkspace(payload, source) {
  workspaceState.symbol = payload.symbol;
  workspaceState.source = source || "SEARCH";
  $("candidateSearchInput").value = payload.symbol;
  $("workspaceTitle").textContent = payload.symbol + " · Candidate Workspace";
  $("workspaceSubtitle").textContent = "Focused single-symbol presentation workspace · no execution authority";
  $("cwSymbol").textContent = payload.symbol;
  $("cwProvenance").textContent = "source=" + workspaceState.source + " · presentation provenance only";
  $("cwSource").textContent = "source " + workspaceState.source;
  $("cwValidation").textContent = payload?.symbol_status?.supported ? "BINANCE SPOT USDT · VALID" : "FAIL CLOSED";
  $("cwBsCandidate").textContent = payload?.bs?.current_candidate ? "YES" : "NO";
  $("cwCurrentPlan").textContent = payload?.bs?.current_plan || "NONE";
  renderMarketContext(payload);
  renderCandidateDetail(payload);
  renderError("");
}

async function loadWorkspaceSymbol(symbol, source="SEARCH", {updateUrl=true}={}) {
  const normalized = normalizeCandidateSymbol(symbol);
  if (!normalized) {
    renderError("INVALID SYMBOL · gunakan format seperti MOVR atau MOVRUSDT.");
    return;
  }

  const requestVersion = ++workspaceState.requestVersion;
  renderError("");
  $("cwValidation").textContent = "VALIDATING…";
  if (updateUrl) {
    const params = new URLSearchParams({symbol: normalized, source});
    history.replaceState(null, "", "/candidate?" + params.toString());
  }

  try {
    const response = await fetch("/api/v2/candidate-workspace/" + encodeURIComponent(normalized), {cache:"no-store"});
    const payload = await response.json();
    if (requestVersion !== workspaceState.requestVersion) return;
    if (String(payload?.symbol || "").toUpperCase() !== normalized) return;
    if (!response.ok) {
      const reason = payload?.detail || ("HTTP_" + response.status);
      renderError(reason + " · fail closed.");
      $("cwValidation").textContent = "FAIL CLOSED";
      $("cwBsCandidate").textContent = "—";
      $("cwCurrentPlan").textContent = "—";
      workspaceState.symbol = normalized;
      resetAllCharts("Charts blocked · invalid/unsupported symbol.");
      return;
    }
    renderWorkspace(payload, source);
    loadAllCharts(payload.symbol, requestVersion);
  } catch (err) {
    if (requestVersion !== workspaceState.requestVersion) return;
    renderError("CANDIDATE WORKSPACE UNAVAILABLE · fail closed.");
    $("cwValidation").textContent = "UNAVAILABLE";
    workspaceState.symbol = normalized;
    resetAllCharts("Charts unavailable · workspace fail closed.");
  }
}

$("candidateSearchForm").addEventListener("submit", (event) => {
  event.preventDefault();
  const value = $("candidateSearchInput").value;
  void loadWorkspaceSymbol(value, "SEARCH", {updateUrl:true});
});

const initialParams = new URLSearchParams(window.location.search);
const initialSymbol = initialParams.get("symbol");
const initialSource = initialParams.get("source") || "SEARCH";
if (initialSymbol) {
  void loadWorkspaceSymbol(initialSymbol, initialSource, {updateUrl:true});
} else {
  $("candidateSearchInput").focus();
}

document.querySelectorAll("[data-chart-interval]").forEach(select => {
  select.addEventListener("change", () => {
    const slot = select.dataset.chartInterval;
    const chart = workspaceState.charts[slot];
    const interval = String(select.value || "");
    if (!chart || !CHART_INTERVALS.has(interval)) return;
    chart.interval = interval;
    resetChart(slot, "Timeframe changed · loading…");
    if (workspaceState.symbol) {
      void loadChart(slot, workspaceState.symbol, workspaceState.requestVersion);
    }
  });
});

document.querySelectorAll("[data-chart-refresh]").forEach(button => {
  button.addEventListener("click", () => {
    const slot = button.dataset.chartRefresh;
    if (!workspaceState.symbol || !workspaceState.charts[slot]) return;
    void loadChart(slot, workspaceState.symbol, workspaceState.requestVersion);
  });
});

let chartResizeFrame = null;
window.addEventListener("resize", () => {
  if (chartResizeFrame) cancelAnimationFrame(chartResizeFrame);
  chartResizeFrame = requestAnimationFrame(() => {
    CHART_SLOTS.forEach(slot => {
      const payload = workspaceState.charts[slot]?.payload;
      if (payload) drawChart(slot, payload);
    });
  });
});
