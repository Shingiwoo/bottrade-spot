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
  alerts: {
    rows: [],
    pollTimer: null,
    pollInFlight: false,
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


const ALERT_STORAGE_KEY = "spot_v4_alert1_rows_v1";
const ALERT_SCHEMA_VERSION = "1.0.0";
const ALERT_POLL_MS = 5000;
const ALERT_MAX_ROWS = 50;
const ALERT_MAX_ARMED = 20;
const ALERT_MAX_ACTIVE_SYMBOLS = 8;
const ALERT_EXPIRIES = new Set([900, 3600, 14400, 86400]);
const ALERT_TYPES = {
  PRICE: [
    ["ABOVE", "Price ≥ target"],
    ["BELOW", "Price ≤ target"],
    ["ENTER_ZONE", "Enter zone"],
  ],
  MOVE: [
    ["UP_PCT", "Move up ≥ %"],
    ["DOWN_PCT", "Move down ≥ %"],
  ],
  BS_ENTRY: [
    ["READY", "Canonical BS state = READY"],
  ],
};

function loadAlertRows() {
  try {
    const raw = JSON.parse(localStorage.getItem(ALERT_STORAGE_KEY) || "[]");
    workspaceState.alerts.rows = Array.isArray(raw)
      ? raw.filter(row =>
          row
          && row.schema_version === ALERT_SCHEMA_VERSION
          && typeof row.id === "string"
          && typeof row.symbol === "string"
          && ["PRICE","MOVE","BS_ENTRY"].includes(row.alert_type)
          && ["ARMED","TRIGGERED","CANCELLED","EXPIRED"].includes(row.status)
        ).slice(0, ALERT_MAX_ROWS)
      : [];
  } catch (_) {
    workspaceState.alerts.rows = [];
  }
}

function persistAlertRows() {
  workspaceState.alerts.rows = workspaceState.alerts.rows.slice(0, ALERT_MAX_ROWS);
  localStorage.setItem(ALERT_STORAGE_KEY, JSON.stringify(workspaceState.alerts.rows));
}

function alertConditionAllowed(type, condition) {
  return (ALERT_TYPES[type] || []).some(([value]) => value === condition);
}

function configureAlertForm() {
  const type = $("alertType").value;
  const options = ALERT_TYPES[type] || [];
  const current = $("alertCondition").value;
  $("alertCondition").replaceChildren(...options.map(([value,label]) => {
    const option = document.createElement("option");
    option.value = value;
    option.textContent = label;
    return option;
  }));
  if (options.some(([value]) => value === current)) $("alertCondition").value = current;

  const condition = $("alertCondition").value;
  const needsValue = type !== "BS_ENTRY";
  $("alertValueWrap").hidden = !needsValue;
  $("alertValue2Wrap").hidden = !(type === "PRICE" && condition === "ENTER_ZONE");
  $("alertRepeat").disabled = false;
  $("alertValue").placeholder = type === "MOVE" ? "Percent > 0" : condition === "ENTER_ZONE" ? "Zone low" : "Target price";
  renderAlertDraftPreview();
}

function buildAlertDraft() {
  const symbol = normalizeCandidateSymbol(workspaceState.symbol || "");
  if (!symbol) return {ok:false, error:"SELECT_VALID_SYMBOL"};

  const alertType = String($("alertType").value || "");
  const condition = String($("alertCondition").value || "");
  if (!ALERT_TYPES[alertType] || !alertConditionAllowed(alertType, condition)) {
    return {ok:false, error:"UNSUPPORTED_ALERT_CONDITION"};
  }

  const expirySeconds = Number($("alertExpiry").value);
  if (!ALERT_EXPIRIES.has(expirySeconds)) return {ok:false, error:"UNSUPPORTED_EXPIRY"};

  const spec = {
    schema_version: ALERT_SCHEMA_VERSION,
    model: "SPOT_V4_BROWSER_LOCAL_ALERT1_V1",
    symbol,
    alert_type: alertType,
    condition,
    repeat: $("alertRepeat").checked === true,
    expires_in_seconds: expirySeconds,
    decision_authority: "NONE",
    execution_effect: "NONE",
  };

  if (alertType === "PRICE") {
    const value = Number($("alertValue").value);
    if (!(value > 0)) return {ok:false, error:"PRICE_TARGET_REQUIRED"};
    if (condition === "ENTER_ZONE") {
      const high = Number($("alertValue2").value);
      if (!(high > value)) return {ok:false, error:"ZONE_HIGH_MUST_EXCEED_LOW"};
      spec.threshold = {zone_low:value, zone_high:high};
    } else {
      spec.threshold = {price:value};
    }
  } else if (alertType === "MOVE") {
    const pct = Number($("alertValue").value);
    if (!(pct > 0) || pct > 1000) return {ok:false, error:"MOVE_PCT_OUT_OF_RANGE"};
    spec.threshold = {pct};
  } else if (alertType === "BS_ENTRY") {
    if (condition !== "READY") return {ok:false, error:"UNSUPPORTED_BS_STATE"};
    spec.target_bs_state = "READY";
  }

  return {ok:true, spec};
}

function renderAlertDraftPreview() {
  const built = buildAlertDraft();
  $("alertJsonPreview").textContent = JSON.stringify(
    built.ok ? built.spec : {valid:false, error:built.error},
    null,
    2
  );
  $("armAlertBtn").disabled = !built.ok;
}

function alertId() {
  if (globalThis.crypto?.randomUUID) return crypto.randomUUID();
  return "A1-" + Date.now().toString(36) + "-" + String(workspaceState.alerts.rows.length + 1);
}

function alertRuleText(row) {
  const t = row.threshold || {};
  if (row.alert_type === "PRICE") {
    if (row.condition === "ABOVE") return "Price ≥ " + fmtPrice(t.price);
    if (row.condition === "BELOW") return "Price ≤ " + fmtPrice(t.price);
    return "Zone " + fmtPrice(t.zone_low) + " – " + fmtPrice(t.zone_high);
  }
  if (row.alert_type === "MOVE") {
    return (row.condition === "UP_PCT" ? "Move up ≥ " : "Move down ≥ ") + Number(t.pct).toFixed(2) + "%";
  }
  return "Canonical BS = READY";
}

function renderAlertRows() {
  const rows = workspaceState.alerts.rows;
  const target = $("alertRows");
  if (!target) return;
  if (!rows.length) {
    target.innerHTML = '<div class="detail-empty">Belum ada alert.</div>';
  } else {
    target.innerHTML = rows.slice(0, 20).map(row => {
      const stateClass = String(row.status || "").toLowerCase();
      const triggerText = Number(row.trigger_count || 0) > 0 ? " · triggers " + Number(row.trigger_count) : "";
      const evalText = row.last_eval_result ? row.last_eval_result : "NOT_EVALUATED";
      const cancel = row.status === "ARMED"
        ? '<button class="btn secondary" type="button" data-alert-cancel="' + escapeHtml(row.id) + '">Cancel</button>'
        : "";
      return '<div class="candidate-alert-row">' +
        '<div><strong>' + escapeHtml(row.symbol + " · " + alertRuleText(row)) + '</strong>' +
          '<small>' + escapeHtml(row.alert_type + " · " + (row.repeat ? "REPEAT" : "ONE-SHOT")) + '</small></div>' +
        '<div><span class="candidate-alert-state ' + escapeHtml(stateClass) + '">' + escapeHtml(row.status) + '</span>' +
          '<small>' + escapeHtml(evalText + triggerText) + '</small></div>' +
        '<div><strong>' + escapeHtml(row.expires_at ? new Date(row.expires_at).toLocaleString("id-ID",{timeZone:"Asia/Jakarta"}) + " WIB" : "—") + '</strong>' +
          '<small>' + escapeHtml(row.notification_permission || "notification —") + '</small></div>' +
        '<div>' + cancel + '</div>' +
      '</div>';
    }).join("");
  }
  const armed = rows.filter(row => row.status === "ARMED").length;
  const triggered = rows.filter(row => row.status === "TRIGGERED").length;
  const staleSkipped = rows.filter(row => String(row.last_eval_result || "").includes("STALE")).length;
  $("alertStatusLabel").textContent = "ALERT-1 · " + armed + " ARMED";
  $("alertEngineStatus").textContent =
    armed + " armed · " + triggered + " triggered · " + staleSkipped +
    " stale-skipped · poll " + (ALERT_POLL_MS / 1000) + "s · tab must remain open";
}

async function requestWebNotificationPermission() {
  if (!("Notification" in window)) return "UNSUPPORTED";
  if (Notification.permission !== "default") return Notification.permission.toUpperCase();
  try {
    return String(await Notification.requestPermission()).toUpperCase();
  } catch (_) {
    return "ERROR";
  }
}

function emitWebNotification(row, snapshot) {
  if (!("Notification" in window) || Notification.permission !== "granted") return;
  const price = snapshot?.market?.price;
  const body = row.alert_type === "BS_ENTRY"
    ? row.symbol + " canonical BS READY"
    : row.symbol + " " + alertRuleText(row) + " · price " + fmtPrice(price);
  try {
    new Notification("BOTTRADE Alert · " + row.symbol, {
      body,
      tag: "bottrade-alert-" + row.id,
      renotify: Boolean(row.repeat),
    });
  } catch (_) {}
}

async function fetchAlertSnapshot(symbol) {
  const normalized = normalizeCandidateSymbol(symbol);
  if (!normalized) throw new Error("INVALID_SYMBOL");
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 8000);
  try {
    const response = await fetch(
      "/api/v2/candidate-alert-snapshot/" + encodeURIComponent(normalized),
      {cache:"no-store", signal:controller.signal}
    );
    const payload = await response.json();
    if (!response.ok) throw new Error(payload?.detail || ("HTTP_" + response.status));
    if (String(payload?.symbol || "").toUpperCase() !== normalized) throw new Error("SYMBOL_MISMATCH");
    const ui = payload?.ui || {};
    if (
      ui.decision_authority !== "NONE"
      || ui.execution_effect !== "NONE"
      || ui.browser_binance_connections !== 0
      || ui.bs_mutation !== false
      || ui.ready_mutation !== false
      || ui.paper_mutation !== false
      || ui.telegram_mutation !== false
      || ui.be_mutation !== false
      || ui.live_order_mutation !== false
    ) throw new Error("ALERT_AUTHORITY_INVARIANT");
    return payload;
  } finally {
    clearTimeout(timer);
  }
}

function alertConditionTrue(row, snapshot) {
  if (row.alert_type === "BS_ENTRY") {
    return snapshot?.bs?.stale === false && snapshot?.bs?.state === "READY";
  }
  const price = Number(snapshot?.market?.price);
  if (snapshot?.market?.stale !== false || !(price > 0)) return null;
  const threshold = row.threshold || {};
  if (row.alert_type === "PRICE") {
    if (row.condition === "ABOVE") return price >= Number(threshold.price);
    if (row.condition === "BELOW") return price <= Number(threshold.price);
    if (row.condition === "ENTER_ZONE") {
      return price >= Number(threshold.zone_low) && price <= Number(threshold.zone_high);
    }
  }
  if (row.alert_type === "MOVE") {
    const base = Number(row.baseline_price);
    const pct = Number(threshold.pct);
    if (!(base > 0) || !(pct > 0)) return null;
    const move = 100 * (price / base - 1);
    return row.condition === "UP_PCT" ? move >= pct : move <= -pct;
  }
  return null;
}

function markExpiredAlerts(nowMs=Date.now()) {
  let changed = false;
  workspaceState.alerts.rows.forEach(row => {
    if (row.status === "ARMED" && Number(row.expires_at_ms) <= nowMs) {
      row.status = "EXPIRED";
      row.expired_at = new Date(nowMs).toISOString();
      row.last_eval_result = "EXPIRED";
      changed = true;
    }
  });
  return changed;
}

function triggerAlert(row, snapshot, nowMs) {
  row.trigger_count = Number(row.trigger_count || 0) + 1;
  row.last_triggered_at = new Date(nowMs).toISOString();
  row.last_eval_result = "TRIGGERED";
  row.latched = true;
  emitWebNotification(row, snapshot);
  if (!row.repeat) row.status = "TRIGGERED";
}

async function evaluateAlertEngine() {
  if (workspaceState.alerts.pollInFlight) return;
  workspaceState.alerts.pollInFlight = true;
  let changed = markExpiredAlerts();
  try {
    const armed = workspaceState.alerts.rows.filter(row => row.status === "ARMED");
    const symbols = [...new Set(armed.map(row => row.symbol))].slice(0, ALERT_MAX_ACTIVE_SYMBOLS);
    const snapshots = new Map();
    await Promise.all(symbols.map(async symbol => {
      try {
        snapshots.set(symbol, await fetchAlertSnapshot(symbol));
      } catch (err) {
        snapshots.set(symbol, {error:String(err?.message || err)});
      }
    }));

    const nowMs = Date.now();
    for (const row of armed) {
      if (row.status !== "ARMED") continue;
      if (Number(row.expires_at_ms) <= nowMs) {
        row.status = "EXPIRED";
        row.expired_at = new Date(nowMs).toISOString();
        row.last_eval_result = "EXPIRED";
        changed = true;
        continue;
      }
      const snapshot = snapshots.get(row.symbol);
      if (!snapshot || snapshot.error) {
        row.last_eval_at = new Date(nowMs).toISOString();
        row.last_eval_result = "SOURCE_UNAVAILABLE_SKIPPED";
        changed = true;
        continue;
      }

      row.last_eval_at = new Date(nowMs).toISOString();
      row.last_price = snapshot?.market?.price ?? null;
      row.last_bs_state = snapshot?.bs?.state || "UNKNOWN";

      if (row.alert_type === "BS_ENTRY" && snapshot?.bs?.stale !== false) {
        row.last_eval_result = "STALE_BS_SKIPPED";
        changed = true;
        continue;
      }
      if (row.alert_type !== "BS_ENTRY" && snapshot?.market?.stale !== false) {
        row.last_eval_result = "STALE_MARKET_SKIPPED";
        changed = true;
        continue;
      }

      const condition = alertConditionTrue(row, snapshot);
      if (condition === null) {
        row.last_eval_result = "INVALID_SOURCE_SKIPPED";
        changed = true;
        continue;
      }
      if (condition && !row.latched) {
        triggerAlert(row, snapshot, nowMs);
        changed = true;
      } else if (!condition && row.latched) {
        row.latched = false;
        row.last_eval_result = "REARMED_AFTER_RECROSS";
        changed = true;
      } else {
        row.last_eval_result = condition ? "CONDITION_TRUE_LATCHED" : "WAIT_CONDITION";
        changed = true;
      }
    }
  } finally {
    if (changed) persistAlertRows();
    renderAlertRows();
    workspaceState.alerts.pollInFlight = false;
  }
}

function scheduleAlertPolling() {
  clearInterval(workspaceState.alerts.pollTimer);
  workspaceState.alerts.pollTimer = setInterval(() => void evaluateAlertEngine(), ALERT_POLL_MS);
}

async function armAlertFromForm(event) {
  event.preventDefault();
  const built = buildAlertDraft();
  if (!built.ok) {
    $("alertEngineStatus").textContent = built.error + " · ARM rejected.";
    return;
  }

  const armedRows = workspaceState.alerts.rows.filter(row => row.status === "ARMED");
  if (armedRows.length >= ALERT_MAX_ARMED) {
    $("alertEngineStatus").textContent = "MAX_ARMED_ALERTS_REACHED · ARM rejected.";
    return;
  }
  const activeSymbols = new Set(armedRows.map(row => row.symbol));
  activeSymbols.add(built.spec.symbol);
  if (activeSymbols.size > ALERT_MAX_ACTIVE_SYMBOLS) {
    $("alertEngineStatus").textContent = "MAX_ACTIVE_SYMBOLS_REACHED · ARM rejected.";
    return;
  }

  $("armAlertBtn").disabled = true;
  $("alertEngineStatus").textContent = "ARMING · validating fresh backend snapshot…";
  try {
    const permissionPromise = requestWebNotificationPermission();
    const snapshotPromise = fetchAlertSnapshot(built.spec.symbol);
    const [permission, snapshot] = await Promise.all([permissionPromise, snapshotPromise]);

    const marketPrice = Number(snapshot?.market?.price);
    if (built.spec.alert_type !== "BS_ENTRY") {
      if (snapshot?.market?.stale !== false || !(marketPrice > 0)) {
        throw new Error("STALE_OR_INVALID_MARKET_SOURCE");
      }
    } else {
      if (snapshot?.bs?.stale !== false) throw new Error("STALE_BS_SOURCE");
      if (snapshot?.bs?.state === "READY") throw new Error("BS_READY_ALREADY_TRUE");
    }

    const t = built.spec.threshold || {};
    if (built.spec.alert_type === "PRICE") {
      if (built.spec.condition === "ABOVE" && !(Number(t.price) > marketPrice)) {
        throw new Error("ABOVE_TARGET_MUST_EXCEED_ARM_PRICE");
      }
      if (built.spec.condition === "BELOW" && !(Number(t.price) < marketPrice)) {
        throw new Error("BELOW_TARGET_MUST_BE_BELOW_ARM_PRICE");
      }
      if (
        built.spec.condition === "ENTER_ZONE"
        && marketPrice >= Number(t.zone_low)
        && marketPrice <= Number(t.zone_high)
      ) throw new Error("CURRENT_PRICE_ALREADY_INSIDE_ZONE");
    }

    const nowMs = Date.now();
    const row = {
      ...built.spec,
      id: alertId(),
      status: "ARMED",
      created_at: new Date(nowMs).toISOString(),
      armed_at: new Date(nowMs).toISOString(),
      expires_at_ms: nowMs + built.spec.expires_in_seconds * 1000,
      expires_at: new Date(nowMs + built.spec.expires_in_seconds * 1000).toISOString(),
      baseline_price: built.spec.alert_type === "MOVE" ? marketPrice : null,
      arm_price: marketPrice > 0 ? marketPrice : null,
      arm_bs_state: snapshot?.bs?.state || "UNKNOWN",
      notification_permission: permission,
      trigger_count: 0,
      latched: false,
      last_eval_at: null,
      last_eval_result: "ARMED_WAITING",
    };
    workspaceState.alerts.rows.unshift(row);
    persistAlertRows();
    renderAlertRows();
    void evaluateAlertEngine();
  } catch (err) {
    $("alertEngineStatus").textContent = String(err?.message || err) + " · ARM rejected.";
  } finally {
    renderAlertDraftPreview();
  }
}

function cancelAlert(id) {
  const row = workspaceState.alerts.rows.find(item => item.id === id);
  if (!row || row.status !== "ARMED") return;
  row.status = "CANCELLED";
  row.cancelled_at = new Date().toISOString();
  row.last_eval_result = "CANCELLED";
  persistAlertRows();
  renderAlertRows();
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
  configureAlertForm();
  renderAlertRows();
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
      $("armAlertBtn").disabled = true;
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
    $("armAlertBtn").disabled = true;
    resetAllCharts("Charts unavailable · workspace fail closed.");
  }
}

$("candidateSearchForm").addEventListener("submit", (event) => {
  event.preventDefault();
  const value = $("candidateSearchInput").value;
  void loadWorkspaceSymbol(value, "SEARCH", {updateUrl:true});
});


$("alertForm").addEventListener("submit", event => void armAlertFromForm(event));
$("alertType").addEventListener("change", configureAlertForm);
$("alertCondition").addEventListener("change", configureAlertForm);
$("alertValue").addEventListener("input", renderAlertDraftPreview);
$("alertValue2").addEventListener("input", renderAlertDraftPreview);
$("alertExpiry").addEventListener("change", renderAlertDraftPreview);
$("alertRepeat").addEventListener("change", renderAlertDraftPreview);
$("alertRows").addEventListener("click", event => {
  const button = event.target.closest("[data-alert-cancel]");
  if (!button) return;
  cancelAlert(button.dataset.alertCancel);
});

loadAlertRows();
markExpiredAlerts();
persistAlertRows();
configureAlertForm();
renderAlertRows();
scheduleAlertPolling();
void evaluateAlertEngine();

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
