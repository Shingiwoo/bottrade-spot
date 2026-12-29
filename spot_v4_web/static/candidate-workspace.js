const $ = (id) => document.getElementById(id);
let historyModalReturnFocus = null;
const workspaceState = {
  requestVersion: 0,
  detailForCopy: null,
  detailCopyVersion: -1,
  manualReviewPayload: null,
  symbol: null,
  source: null,
  historyPage: {symbol:null, requestVersion:0, offset:0, limit:40},
  charts: {
    A: {interval:"5m", requestVersion:0, abort:null, payload:null, lwc:null, series:null, markers:null, priceLines:[]},
    B: {interval:"15m", requestVersion:0, abort:null, payload:null, lwc:null, series:null, markers:null, priceLines:[]},
    C: {interval:"1h", requestVersion:0, abort:null, payload:null, lwc:null, series:null, markers:null, priceLines:[]},
  },
  alerts: {
    rows: [],
    pollTimer: null,
    pollInFlight: false,
    serverRehydrateTimer: null,
    serverRehydrateInFlight: false,
    validatedCustomPlan: null,
    customValidationSeq: 0,
    editingCustomAlertId: null,
    editingCustomPlanBase: null,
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
  let raw = String(value || "").trim().toUpperCase().replace(/\s+/gu, "");
  if (!raw || !/^[\p{L}\p{N}]+$/u.test(raw) || raw.length > 32) return null;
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

function openWorkspaceModal(id, focusSelector=null) {
  const modal = $(id);
  if (!modal) return;
  modal.hidden = false;
  document.body.classList.add("modal-open");
  if (focusSelector) requestAnimationFrame(() => modal.querySelector(focusSelector)?.focus());
}

function closeWorkspaceModal(id) {
  const modal = $(id);
  if (!modal) return;
  const wasOpen = !modal.hidden;
  modal.hidden = true;
  if (!document.querySelector(".workspace-modal:not([hidden])")) {
    document.body.classList.remove("modal-open");
  }
  if (id === "candidateHistoryModal" && wasOpen) {
    const previous = historyModalReturnFocus;
    historyModalReturnFocus = null;
    if (previous?.isConnected && !previous.disabled) previous.focus();
  }
}

function selectAlertTab(name) {
  document.querySelectorAll("[data-alert-tab]").forEach(button => {
    const active = button.dataset.alertTab === name;
    button.classList.toggle("is-active", active);
    button.setAttribute("aria-selected", active ? "true" : "false");
  });
  document.querySelectorAll("[data-alert-panel]").forEach(panel => {
    const active = panel.dataset.alertPanel === name;
    panel.hidden = !active;
    panel.classList.toggle("is-active", active);
  });
}

function closeUiSelects(except=null) {
  document.querySelectorAll(".ui-select.is-open").forEach(wrapper => {
    if (wrapper === except) return;
    wrapper.classList.remove("is-open");
    wrapper.querySelector(".ui-select-menu")?.setAttribute("hidden", "");
    wrapper.querySelector(".ui-select-trigger")?.setAttribute("aria-expanded", "false");
  });
}

function syncUiSelect(select) {
  const wrapper = select?._uiSelectWrapper;
  if (!wrapper) return;
  const label = wrapper.querySelector(".ui-select-label");
  const menu = wrapper.querySelector(".ui-select-menu");
  const selected = select.options[select.selectedIndex] || select.options[0] || null;
  label.textContent = selected?.textContent || "—";
  menu.replaceChildren(...Array.from(select.options).map(option => {
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.value = option.value;
    button.setAttribute("role", "option");
    button.setAttribute("aria-selected", option.value === select.value ? "true" : "false");
    button.textContent = option.textContent;
    button.disabled = option.disabled;
    return button;
  }));
}

function enhanceUiSelect(select) {
  if (!select || select.dataset.uiEnhanced === "true") return;
  select.dataset.uiEnhanced = "true";
  select.classList.add("native-select-source");

  const wrapper = document.createElement("div");
  wrapper.className = "ui-select";
  const trigger = document.createElement("button");
  trigger.type = "button";
  trigger.className = "ui-select-trigger";
  trigger.setAttribute("aria-haspopup", "listbox");
  trigger.setAttribute("aria-expanded", "false");

  const label = document.createElement("span");
  label.className = "ui-select-label";
  const icon = document.createElement("img");
  icon.src = "/static/icons/chevron-down.svg";
  icon.alt = "";
  trigger.append(label, icon);

  const menu = document.createElement("div");
  menu.className = "ui-select-menu";
  menu.setAttribute("role", "listbox");
  menu.hidden = true;
  wrapper.append(trigger, menu);
  select.insertAdjacentElement("afterend", wrapper);
  select._uiSelectWrapper = wrapper;

  trigger.addEventListener("click", event => {
    event.preventDefault();
    event.stopPropagation();
    const nextOpen = !wrapper.classList.contains("is-open");
    closeUiSelects(wrapper);
    wrapper.classList.toggle("is-open", nextOpen);
    menu.hidden = !nextOpen;
    trigger.setAttribute("aria-expanded", nextOpen ? "true" : "false");
  });

  menu.addEventListener("click", event => {
    const option = event.target.closest("[data-value]");
    if (!option || option.disabled) return;
    select.value = option.dataset.value;
    select.dispatchEvent(new Event("change", {bubbles:true}));
    syncUiSelect(select);
    closeUiSelects();
  });

  syncUiSelect(select);
}

function enhanceUiSelects() {
  document.querySelectorAll("select[data-ui-select]").forEach(enhanceUiSelect);
}

function closeChartTfMenus(exceptSlot=null) {
  document.querySelectorAll("[data-chart-tf-menu]").forEach(menu => {
    const slot = menu.dataset.chartTfMenu;
    if (slot === exceptSlot) return;
    menu.hidden = true;
    const trigger = document.querySelector('[data-chart-tf-trigger="' + slot + '"]');
    trigger?.setAttribute("aria-expanded", "false");
    trigger?.closest(".chart-tf-control")?.classList.remove("is-open");
  });
}

function syncChartTfControl(slot, interval) {
  const label = document.querySelector('[data-chart-tf-label="' + slot + '"]');
  if (label) label.textContent = String(interval).toUpperCase();
  document.querySelectorAll('[data-chart-interval-option="' + slot + '"]').forEach(option => {
    option.setAttribute("aria-selected", option.dataset.value === interval ? "true" : "false");
  });
}

function setChartInterval(slot, interval) {
  const chart = workspaceState.charts[slot];
  if (!chart || !CHART_INTERVALS.has(interval)) return;
  chart.interval = interval;
  syncChartTfControl(slot, interval);
  resetChart(slot, "Timeframe changed · loading…");
  if (workspaceState.symbol) void loadChart(slot, workspaceState.symbol, workspaceState.requestVersion);
}

document.addEventListener("click", event => {
  if (!event.target.closest(".ui-select")) closeUiSelects();
  if (!event.target.closest(".chart-tf-control")) closeChartTfMenus();
});

document.addEventListener("keydown", event => {
  if (event.key === "Tab" && !$("candidateHistoryModal").hidden) {
    // Keep keyboard focus inside the in-page history dialog.
    const visible = [...$("candidateHistoryModal").querySelectorAll(
      'button:not([disabled]):not([hidden]), select:not([disabled]), summary, a[href]')]
      .filter(el => el.getClientRects().length > 0);
    if (visible.length) {
      const first = visible[0], last = visible[visible.length - 1];
      if (event.shiftKey && (document.activeElement === first
          || !$("candidateHistoryModal").contains(document.activeElement))) {
        event.preventDefault(); last.focus();
      } else if (!event.shiftKey && (document.activeElement === last
          || !$("candidateHistoryModal").contains(document.activeElement))) {
        event.preventDefault(); first.focus();
      }
    }
  }
  if (event.key === "Escape") {
    closeUiSelects();
    closeChartTfMenus();
    document.querySelectorAll(".workspace-modal:not([hidden])").forEach(modal => closeWorkspaceModal(modal.id));
  }
});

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

// S7UI: current data only. Reuses existing BS/market GET and the three
// existing chart GETs; never fetches a new market feed or authorizes entry.
const MANUAL_REVIEW_TFS = {"5m":"A","15m":"B","1h":"C"};
const MANUAL_REVIEW_MS = {"5m":300000,"15m":900000,"1h":3600000};
const MANUAL_REVIEW_IDS = ["candidateManualPrice","candidateManualMomentum",
  "candidateManualFlow","candidateManualStructure","candidateManualRs",
  "candidateManualMacro","candidateManualRoom","candidateManualWhyNext"];
function manualReviewFresh(iso, limitMs=300000, nowMs=Date.now()) {
  const t=Date.parse(String(iso||""));
  return Number.isFinite(t) && t<=nowMs+60000 && nowMs-t>=0 && nowMs-t<=limitMs;
}
function manualReviewNumber(value) {
  return value!==null && value!==undefined && value!=="" &&
    Number.isFinite(Number(value)) ? Number(value) : null;
}
function manualReviewWib(iso) {
  return manualReviewFresh(iso,86400000)
    ? new Intl.DateTimeFormat("id-ID",{timeZone:"Asia/Jakarta",
      day:"2-digit",month:"short",hour:"2-digit",minute:"2-digit",
      hourCycle:"h23"}).format(new Date(iso))+" WIB"
    : "RECHECK_REQUIRED";
}
function manualReviewClosedChart(payload,interval,nowMs=Date.now()) {
  const ms=MANUAL_REVIEW_MS[interval],captured=Date.parse(String(payload?.captured_at_utc||""));
  if(!ms || payload?.interval!==interval || payload?.symbol!==workspaceState.symbol
    || payload?.source!=="BINANCE_SPOT_REST_KLINES"
    || payload?.ui?.decision_authority!=="NONE"
    || payload?.ui?.execution_effect!=="NONE"
    || payload?.ui?.browser_binance_connections!==0
    || payload?.ui?.overlay_bs_authority!==false
    || !Number.isFinite(captured) || captured>nowMs+60000
    || captured<nowMs-300000) return null;
  const rows=Array.isArray(payload?.candles)?payload.candles:[];
  const closed=rows.filter(c=>{
    const o=manualReviewNumber(c?.open_time_ms),t=manualReviewNumber(c?.close_time_ms);
    return o!==null && t!==null && t-o===ms-1
      && t<captured && t<nowMs
      && ["open","high","low","close","volume"].every(k=>manualReviewNumber(c[k])!==null)
      && Number(c.high)>=Math.max(Number(c.open),Number(c.close))
      && Number(c.low)<=Math.min(Number(c.open),Number(c.close))
      && Number(c.volume)>=0;
  }).sort((a,b)=>a.close_time_ms-b.close_time_ms);
  if(closed.length<2) return null;
  const last=closed.at(-1),prev=closed.at(-2);
  // Contiguous fully closed candles; never compare different gaps or a live
  // partial candle. Age bound is intentionally conservative for operator UI.
  if(Number(last.open_time_ms)-Number(prev.open_time_ms)!==ms
     || nowMs-Number(last.close_time_ms)>ms+300000) return null;
  const price=Number(last.close),prior=Number(prev.close);
  if(price<=0 || prior<=0) return null;
  return {close:price,move:(price/prior-1)*100,
    volume:Number(last.volume),closedAt:new Date(Number(last.close_time_ms)).toISOString(),
    capturedAt:payload.captured_at_utc};
}
function manualReviewChartProjection(slot,tf,closed) {
  const state=workspaceState.charts[slot],p=state?.payload;
  const overlay=p?.presentation_overlays||{},ms=MANUAL_REVIEW_MS[tf];
  if(!closed || state?.interval!==tf
    || overlay.model!=="PRESENTATION_CANDLE_PROJECTION_V1"
    || overlay.source!=="CHART_CANDLES_ONLY"
    || overlay.decision_authority!=="NONE"
    || overlay.execution_effect!=="NONE"
    || overlay.method?.confirmed_only!==true
    || !Number.isInteger(overlay.method?.confirmation_bars_right)
    || overlay.method.confirmation_bars_right<1) return null;
  const cutoff=Date.parse(closed.closedAt)
    -(overlay.method.confirmation_bars_right*ms);
  const pivots=(Array.isArray(overlay.pivots)?overlay.pivots:[])
    .filter(v=>["HH","HL","LH","LL"].includes(v?.label)
      && manualReviewNumber(v?.open_time_ms)!==null
      && Number(v.open_time_ms)<=cutoff
      && manualReviewNumber(v?.price)>0)
    .sort((a,b)=>a.open_time_ms-b.open_time_ms);
  const resistance=(Array.isArray(overlay.snr_levels)?overlay.snr_levels:[])
    .filter(v=>v?.side==="RESISTANCE" && manualReviewNumber(v?.price)>closed.close
      && manualReviewNumber(v?.last_touch_time_ms)!==null
      && Number(v.last_touch_time_ms)<=Date.parse(closed.closedAt)
      && Number.isInteger(v?.touch_count) && v.touch_count>=1)
    .sort((a,b)=>Number(a.price)-Number(b.price))[0];
  return {lastPivot:pivots.at(-1)?.label||null,
    resistance:resistance?{price:Number(resistance.price),touches:resistance.touch_count}:null};
}
function manualReviewRender(payload=workspaceState.manualReviewPayload) {
  const dataFresh=payload?.symbol===workspaceState.symbol &&
    payload?.symbol_status?.supported===true
    && payload?.ui?.decision_authority==="NONE"
    && payload?.ui?.execution_effect==="NONE"
    && workspaceSourcesFresh(payload)
    && payload?.bs?.source_status==="FRESH";
  const fallback="DATA_UNAVAILABLE";
  $("candidateManualRefreshBtn").disabled=!workspaceState.symbol;
  $("candidateManualDetailBtn").disabled=!dataFresh;
  if(!dataFresh){
    $("candidateManualVerdict").textContent="RECHECK_REQUIRED · source BS/current tidak terverifikasi atau stale; bukan keputusan entry.";
    $("candidateManualAsOf").textContent="Current BS / chart / market: DATA_UNAVAILABLE atau stale.";
    for(const id of MANUAL_REVIEW_IDS)$(id).textContent=fallback;
    return;
  }
  const detail=payload.candidate_detail||{}, structure=detail.full_structure||{};
  const detect=detail.detection_evidence||{},early=detect.early_evidence||{};
  const macro=payload.market_reference||{};
  const chart={};
  for(const [tf,slot] of Object.entries(MANUAL_REVIEW_TFS)){
    const state=workspaceState.charts[slot];
    chart[tf]=state?.interval===tf ? manualReviewClosedChart(state.payload,tf):null;
  }
  const show=v=>v===null||v===undefined||v===""?fallback:String(v);
  const fmtVal=(v,fmt)=>manualReviewNumber(v)===null?fallback:fmt(manualReviewNumber(v));
  const makeMove=tf=>chart[tf]?tf.toUpperCase()+" "+fmtPct(chart[tf].move):tf.toUpperCase()+" "+fallback;
  $("candidateManualVerdict").textContent=
    "RECHECK_REQUIRED · "+(early.current_bs_joined===true && early.current_bs_status
      ? String(early.current_bs_status).replaceAll("_"," ") : "keputusan BS tidak tersedia")
    +" · READY/PAPER/BE tidak divalidasi dari review manual.";
  $("candidateManualAsOf").textContent="BS "+manualReviewWib(payload.bs.source_evaluated_at)
    +" · Chart 5M "+(chart["5m"]?manualReviewWib(chart["5m"].capturedAt):fallback)
    +" · Market "+(manualReviewFresh(macro.updated_at)?manualReviewWib(macro.updated_at):"RECHECK_REQUIRED")
    +" · snapshot sesuai symbol "+payload.symbol;
  $("candidateManualPrice").textContent=chart["5m"]
    ? "$"+fmtPrice(chart["5m"].close)+" · close "+manualReviewWib(chart["5m"].closedAt)
      +" · Binance closed 5M (bukan ticker live)"
    : "RECHECK_REQUIRED · close 5M fresh DATA_UNAVAILABLE";
  $("candidateManualMomentum").textContent=["5m","15m","1h"].map(makeMove).join(" · ")
    +" · close-to-close, bukan estimasi candle berjalan";
  const flow=manualReviewNumber(structure.taker_buy_ratio_1h);
  const volume=manualReviewNumber(structure.volume_accel_1h);
  $("candidateManualFlow").textContent="Flow "+show(structure.flow_state)
    +" · vol accel 1H "+(volume===null?fallback:volume.toFixed(2)+"x")
    +" · taker buy 1H "+(flow===null?fallback:(flow*100).toFixed(1)+"%")
    +" · volume close 5M "+(chart["5m"]?chart["5m"].volume.toLocaleString("en-US"):fallback);
  const proj5=manualReviewChartProjection("A","5m",chart["5m"]);
  const proj15=manualReviewChartProjection("B","15m",chart["15m"]);
  const proj1h=manualReviewChartProjection("C","1h",chart["1h"]);
  $("candidateManualStructure").textContent=
    "5M chart pivot "+show(proj5?.lastPivot)+" · 15M chart pivot "+show(proj15?.lastPivot)
    +"\n1H BS "+show(structure.structure_1h)+" · 4H BS "+show(structure.structure_4h)
    +" (chart pivots ≠ authoritative BS structure)";
  $("candidateManualRs").textContent=
    "24H "+fmtVal(structure.rs_24h_vs_btc_pct,fmtPct)
    +" · 7D "+fmtVal(structure.rs_7d_vs_btc_pct,fmtPct);
  const btcFresh=manualReviewFresh(macro.updated_at);
  const usdtFresh=manualReviewFresh(macro.usdt_d_sample_at,900000);
  const btc=macro.btc_context||{}, usdt=macro.usdt_d_context||{};
  $("candidateManualMacro").textContent=
    (btcFresh && btc.btc_context_complete===true &&
        manualReviewNumber(macro.btc_usdt_price)!==null
      ? "BTC $"+fmtPrice(macro.btc_usdt_price)+" · 1H "+fmtVal(btc.btc_ret_1h_pct,fmtPct)
        +" · stress "+show(btc.btc_stress_state)+" · "+manualReviewWib(macro.updated_at)
      : "BTC RECHECK_REQUIRED")
    +"\n"+(usdtFresh && usdt.usdt_d_context_complete===true
        && manualReviewNumber(macro.usdt_d_pct)!==null
      ? "USDT.D "+Number(macro.usdt_d_pct).toFixed(4)+"% · 1H "
        +fmtVal(macro.usdt_d_1h_change_pct,fmtPct)
        +" · "+manualReviewWib(macro.usdt_d_sample_at)
        +" · source "+show(usdt.usdt_d_credential_mode)
      : "USDT.D RECHECK_REQUIRED");
  const resistance=proj1h?.resistance||null;
  $("candidateManualRoom").textContent=
    "Room ke 30D high (BS) "+fmtVal(structure.room_to_30d_high_pct,fmtPct)
    +"\nR chart 1H "+(resistance?"$"+fmtPrice(resistance.price)
      +" · "+resistance.touches+" touch · jarak dari close 1H "
      +fmtPct((resistance.price/chart["1h"].close-1)*100):fallback)
    +"\nChart resistance & room observasional, BUKAN target eksekusi";
  const root=structure.root_blocker||{};
  const blockers=early.current_bs_joined===true && Array.isArray(early.current_blockers)
    ? early.current_blockers.filter(Boolean).slice(0,4):[];
  const codes=[root.code,...blockers].filter(Boolean);
  const currentState=early.current_bs_joined===true
    ? String(early.current_bs_status||""):"";
  const nextHint={
    WAIT_TARGET_EXIT_PLAN:"menunggu target/exit plan dari BS",
    WAIT_REQUALIFICATION:"menunggu requalification oleh BS",
    WAIT_RETEST:"menunggu validasi retest oleh BS",
    WAIT_RECLAIM:"menunggu reclaim terverifikasi oleh BS",
    CHASE:"hindari chase; tunggu BS requalification",
    EXTENDED:"tunggu setup valid baru, bukan chase"
  }[currentState]||"bukti BS saat ini belum cukup";
  $("candidateManualWhyNext").textContent=
    "CURRENT BS "+(currentState||fallback)
    +"\nWHY "+(codes.length?codes.join(" / "):fallback)
    +"\nBLOCKER "+(codes.length?codes.join(", "):fallback)
    +"\nNEXT RECHECK_REQUIRED · "+nextHint+"; tidak membuat READY.";
}
function manualReviewReset(){
  workspaceState.manualReviewPayload=null;
  manualReviewRender(null);
}
function detailRows(rows) {
  return rows
    .filter(([,value]) => value !== null && value !== undefined && value !== "")
    .map(([label,value]) => "<dt>" + escapeHtml(label) + "</dt><dd>" + escapeHtml(value) + "</dd>")
    .join("");
}

// P3 presentation guard: even a manual symbol search cannot label mixed or
// stale PAPER target geometry as the current BS plan. No execution authority.
function workspaceSourcesFresh(payload, nowMs=Date.now()) {
  const fresh = timestamp => {
    const at = Date.parse(String(timestamp || ""));
    return Number.isFinite(at) && at <= nowMs + 60000 && nowMs - at <= 300000;
  };
  return fresh(payload?.source_evaluated_at)
    && fresh(payload?.bs?.source_evaluated_at)
    && fresh(payload?.candidate_detail?.source_evaluated_at);
}

function workspacePlanGeometryVerified(payload, nowMs=Date.now()) {
  const targets = payload?.candidate_detail?.extended_targets || {};
  if (targets.available !== true || !workspaceSourcesFresh(payload, nowMs)) return false;
  const detailId = payload?.candidate_detail?.identity || {};
  const planId = targets.plan_identity || {};
  if (!payload?.symbol || String(detailId.symbol || "").toUpperCase() !== String(payload.symbol).toUpperCase()) return false;
  const keys = ["opportunity_id","generation_id","signal_id","plan_hash"];
  return keys.every(key => Boolean(planId[key]) && String(planId[key]) === String(detailId[key] || ""));
}

// Copy the currently loaded, fresh read-model only. This is not an
// executable instruction. In particular, NEVER borrow a different generation's
// PAPER geometry or use a symbol-only match to manufacture READY targets.
function candidateWorkspaceCopyText(payload, nowMs=Date.now()) {
  const symbol = String(payload?.symbol || "").toUpperCase();
  const detail = payload?.candidate_detail || {};
  if (!symbol || symbol !== String(workspaceState.symbol || "").toUpperCase()
      || detail?.identity?.symbol !== symbol
      || payload?.symbol_status?.supported !== true
      || !workspaceSourcesFresh(payload, nowMs)) return "";
  const clean = value => String(value ?? "—").replace(/[\r\n]+/g, " ").trim();
  const structure = detail.full_structure || {};
  const detection = detail.detection_evidence || {};
  const early = detection.early_evidence || {};
  const sonar = detection.sonar || {};
  const blocker = structure.root_blocker || {};
  const verified = workspacePlanGeometryVerified(payload, nowMs);
  const targets = detail.extended_targets || {};
  const lines = [
    "BOTTRADE SPOT — CANDIDATE DETAIL",
    "READ-ONLY · observational information, NOT ENTRY authorization",
    "Symbol: " + symbol,
    "Source: " + clean(workspaceState.source || "SEARCH"),
    "BS evaluated at: " + clean(payload?.bs?.source_evaluated_at),
    "Detection / ranking ≠ BUY / READY / execution",
    "",
    "01 CURRENT CONDITION",
    "BS candidate: " + (payload?.bs?.current_candidate ? "YES" : "NO"),
    "BS plan geometry: " + (verified ? "PAPER OBSERVATION ONLY" : "NOT VERIFIED"),
    "",
    "02 SONAR / EARLY DETECTION",
    "Sonar: " + clean(sonar.current_state),
    "Early evidence: " + (early.available ? "YES" : "NO"),
    "Current BS join: " + (early.current_bs_joined ? "CAUSAL" : "NO"),
    "",
    "03 CURRENT ACTIONABILITY",
    "ENTRY NOW: NOT AUTHORIZED · missing independently verified BE executable quote/size",
    "",
    "04 NEXT CONDITION",
    "Root blocker: " + clean(blocker.code || "NONE"),
    "Required action: recheck canonical BS/PAPER identity and executable Spot conditions",
    "",
    "05 SIGNAL / TRADE PLAN",
    verified ? "PAPER plan identity verified for observational display only" : "NOT ACTIVE / NO CURRENT PLAN GEOMETRY",
    "",
    "06 RISK / TARGET / ROOM",
    "Room (observation): " + (
      structure.room_to_30d_high_pct == null ? "NOT VERIFIED" : fmtPct(structure.room_to_30d_high_pct)),
  ];
  if (verified) {
    const path = Array.isArray(targets.targets) ? targets.targets : [];
    for (const target of path.filter(x => Number.isFinite(Number(x?.price)) && Number(x.price) > 0).slice(0,10)) {
      lines.push(clean(target.label || ("TP" + (target.level ?? ""))) + " (PAPER only): "
        + fmtPrice(target.price) + " · " + fmtPct(target.return_pct));
    }
  } else {
    lines.push("SL / TP: NOT VERIFIED (no plan geometry copied)");
  }
  lines.push("", "No LIVE order, BE execution, or canonical READY authorization from this copy.");
  return lines.join("\n");
}

async function copyCandidateWorkspaceDetail() {
  const token = workspaceState.requestVersion;
  const payload = workspaceState.detailForCopy;
  const text = workspaceState.detailCopyVersion === token ? candidateWorkspaceCopyText(payload) : "";
  const status = $("candidateDetailCopyStatus");
  if (!text || $("candidateDetailModal")?.hidden) {
    if (status) status.textContent = "COPY BLOCKED · STALE/UNVERIFIED";
    return false;
  }
  const stillCurrent = () => token === workspaceState.requestVersion
    && workspaceState.detailForCopy === payload
    && !$("candidateDetailModal")?.hidden;
  try {
    if (!navigator.clipboard?.writeText) throw new Error("CLIPBOARD_UNAVAILABLE");
    await navigator.clipboard.writeText(text);
    if (stillCurrent() && status) status.textContent = "COPIED · READ-ONLY";
    return true;
  } catch (_) {
    if (!stillCurrent()) return false;
    if (status) status.textContent = "COPY UNAVAILABLE · SALIN MANUAL";
    if (typeof window.prompt === "function") window.prompt("Pilih teks untuk salin manual", text);
    return false;
  }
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
  const lifecycle = payload?.bs?.detection_lifecycle || {};
  const sourceVerified = lifecycle.status === "EXACT_CURRENT_BS_OBSERVATIONAL";
  const lifecycleStructure = sourceVerified && lifecycle.current_structure?.status === "EXACT_CURRENT_M10_STRUCTURE"
    ? lifecycle.current_structure : null;
  const lifecycleQualification = sourceVerified && lifecycle.current_qualification?.status === "EXACT_CURRENT_M19_QUALIFICATION"
    ? lifecycle.current_qualification : null;
  const lifecycleTf = (name) => {
    const x = lifecycleStructure?.timeframes?.[name] || {};
    const bits = [
      x.latest_high_label,
      x.latest_low_label,
      x.last_event_kind,
      x.last_event_direction,
    ].filter(Boolean);
    if (x.status === "EXACT_CURRENT_OBSERVATIONAL" && x.observation_only === true && x.decision_authority === "NONE") return (bits.join(" / ") || "closed candle verified") + " · OBS ONLY";
    if (x.status === "EXACT_CURRENT" && bits.length) return bits.join(" / ");
    if (x.availability === "STALE") return "STALE · " + (x.reason || "M10 timeframe stale");
    return "UNAVAILABLE · " + (x.reason || "M10 timeframe not published");
  };
  const native = sourceVerified && lifecycle.native_watch_status === "EXACT_CURRENT_OWNER_WATCH_ONLY"
    ? lifecycle.native_pattern_lane_watch : null;
  const nativePatterns = Array.isArray(native?.pattern_evidence) ? native.pattern_evidence.filter(p => p?.status === "CONFIRMED") : [];
  const detectionRows = [
    ["BS Source", sourceVerified ? "EXACT CURRENT OPPORTUNITY · WATCH ONLY" : "UNAVAILABLE · exact BS source unverified"],
    ["First Seen (BS)", sourceVerified && lifecycle.first_seen_at ? historyTimeWib(lifecycle.first_seen_at) : "UNAVAILABLE"],
    ["Movement Stage · Current", sourceVerified && lifecycle.movement_stage_status === "EXACT_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11" && lifecycle.movement_stage_current
      ? lifecycle.movement_stage_current + " · SIGNED M11" : "UNAVAILABLE · no exact-current signed M11 stage"],
    ["Previous Stage", sourceVerified && lifecycle.movement_stage_previous || "UNAVAILABLE"],
    ["Stage Transition", sourceVerified && lifecycle.movement_stage_as_of ? historyTimeWib(lifecycle.movement_stage_as_of) : "UNAVAILABLE"],
    ["Stage History", sourceVerified && Array.isArray(lifecycle.movement_stage_history) && lifecycle.movement_stage_history.length
      ? lifecycle.movement_stage_history.map(row => row.stage).join(" → ") + " · SIGNED LIFECYCLE"
      : "UNAVAILABLE · no verified transition"],
    ["Native Pattern", native ? "WATCH" : "—"],
    ["Native Candle As-of", native?.market_data_as_of ? historyTimeWib(native.market_data_as_of) : "UNAVAILABLE"],
    ["Evidence Episode / Generation", native ? String(native.episode_index) + " / " + String(native.generation_id) : "UNAVAILABLE"],
    ["BS Evaluated", sourceVerified && lifecycle.source_evaluated_at ? historyTimeWib(lifecycle.source_evaluated_at) : "UNAVAILABLE"],
    ["Pure BS Move · Current / Peak", sourceVerified && (lifecycle.pure_bs_current_move_pct != null || lifecycle.pure_bs_peak_move_pct != null)
      ? fmtPct(lifecycle.pure_bs_current_move_pct) + " / " + fmtPct(lifecycle.pure_bs_peak_move_pct)
      : "UNAVAILABLE"],
    ["Current Blocker", sourceVerified && lifecycle.current_blocker || "NONE / UNAVAILABLE"],
    ["NEXT · BS Trigger", sourceVerified && lifecycle.next_trigger || "UNAVAILABLE · recheck original BS"],
    ["Entry Plan", "NOT VERIFIED HERE · canonical READY required"],
  ];
  const patternHtml = nativePatterns.length
    ? '<ul>' + nativePatterns.map(p => '<li>' + escapeHtml(p.timeframe) + ' · ' + escapeHtml(p.label) + '</li>').join('') + '</ul>'
    : '<p class="muted">—</p>';

  $("candidateDetailSummary").textContent = "Candidate Detail / BS Context — " + (payload?.symbol || "—");

  const verifiedPlan = workspacePlanGeometryVerified(payload);
  const planSource = targets.geometry_source || (verifiedPlan ? "PAPER_POSITION_RECORD" : null);
  const canonicalPlan = payload?.candidate_detail?.canonical_ready_plan || {};
  const paperPosition = canonicalPlan.paper_position || {};
  const paperState = paperPosition.position_state || null;
  const planMeta = verifiedPlan
    ? detailRows([
        ["Sumber plan", planSource === "CANONICAL_READY_FEED_EXACT_IDENTITY"
          ? "READY feed canonical · identitas exact" : "Posisi PAPER"],
        ["Entry reference", targets.entry_reference == null ? "—" : fmtPrice(targets.entry_reference)],
        ["Invalidasi", targets.invalid_below == null ? "—" : fmtPrice(targets.invalid_below)],
        ["Risiko", targets.risk_pct == null ? "—" : fmtPct(targets.risk_pct)],
        ["Status PAPER", paperState
          ? paperState + (paperPosition.position_closed_at
            ? " · ditutup " + historyTimeWib(paperPosition.position_closed_at) : "")
          : "TIDAK ADA DATA PAPER"],
        ["Exit profile", canonicalPlan.exit_profile || "—"],
      ])
    : "";
  const planHtml = verifiedPlan
    ? '<p class="muted">PAPER plan geometry · observational only. BS/BE ENTRY authorization NOT verified.</p><dl>' + planMeta + '</dl><ul>' + targetRows.map(t => "<li><strong>" + escapeHtml(t.label || ("TP" + (t.level ?? ""))) +
        "</strong> · " + escapeHtml(fmtPrice(t.price)) + " · " + escapeHtml(fmtPct(t.return_pct))
        + (t.net_return_pct != null ? " · net " + escapeHtml(fmtPct(t.net_return_pct)) : "") + "</li>").join("") + "</ul>"
    : '<div class="detail-empty">CURRENT PLAN GEOMETRY = NOT VERIFIED · plan identity or freshness missing/mismatched. No Entry / SL / TP from this observation.</div>';

  $("workspaceDetail").innerHTML = `
    <div class="workspace-detail-grid">
      <section class="workspace-detail-card">
        <h3>BS Detection · First Seen / Stage / Pattern (READ ONLY)</h3>
        <dl>${detailRows(detectionRows)}</dl>
        ${patternHtml}
      </section>
      <section class="workspace-detail-card">
        <h3>Current BS</h3>
        <dl>${detailRows([
          ["Candidate", payload?.bs?.current_candidate ? "YES" : "NO"],
          ["Plan", verifiedPlan ? (payload?.bs?.current_plan || "AVAILABLE") : "NOT VERIFIED"],
          ["Opportunity", identity.opportunity_id || "NONE"],
          ["Generation", identity.generation_id || "NONE"],
          ["Sonar", sonar.current_state || "—"],
          ["Sonar Score", sonar.current_score ?? "—"],
        ])}</dl>
      </section>
      <section class="workspace-detail-card">
        <h3>Exact Current Structure / Qualification</h3>
        <dl>${detailRows([
          ["HTF 1D", lifecycleStructure ? lifecycleTf("1d") : "UNAVAILABLE · exact-current M10 not verified"],
          ["HTF 4H", lifecycleStructure ? lifecycleTf("4h") : "UNAVAILABLE · exact-current M10 not verified"],
          ["HTF 1H", lifecycleStructure ? lifecycleTf("1h") : "UNAVAILABLE · exact-current M10 not verified"],
          ["15M Structure", lifecycleStructure ? lifecycleTf("15m") : "UNAVAILABLE"],
          ["5M Structure", lifecycleStructure ? lifecycleTf("5m") : "UNAVAILABLE"],
          ["Swing Bias 1W", lifecycleStructure ? lifecycleTf("1w") : "UNAVAILABLE"],
          ["Scalp Trigger 1M", lifecycleStructure ? lifecycleTf("1m") : "UNAVAILABLE"],
          ["Execution Readiness", lifecycleQualification?.entry_execution_readiness?.state
            || lifecycleStructure?.execution_readiness?.state || "UNAVAILABLE"],
          ["Qualification", lifecycleQualification
            ? (lifecycleQualification.qualification_status || "UNAVAILABLE") + " · pass=" + String(lifecycleQualification.qualification_pass === true)
            : "UNAVAILABLE · exact M14/M19 identity not verified"],
          ["Entry Policy", lifecycleQualification?.entry_policy_status || "UNAVAILABLE"],
          ["Anti-Chase", lifecycleQualification?.anti_chase_state || "UNAVAILABLE"],
          ["Room to Resistance", lifecycleQualification?.nearest_resistance_room_pct == null
            ? "UNAVAILABLE" : fmtPct(lifecycleQualification.nearest_resistance_room_pct)],
          ["M10 Momentum / Flow", lifecycleStructure?.momentum_flow_state || "UNAVAILABLE"],
          ["Reason Codes", Array.isArray(lifecycleQualification?.reason_codes) && lifecycleQualification.reason_codes.length
            ? lifecycleQualification.reason_codes.join(" · ") : "NONE / UNAVAILABLE"],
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
        <h3>PAPER Plan Geometry · Read-only</h3>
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

function clearInteractiveChart(slot) {
  const state = workspaceState.charts[slot];
  if (!state) return;
  if (state.series) {
    for (const line of state.priceLines || []) {
      try { state.series.removePriceLine(line); } catch (_) {}
    }
    state.priceLines = [];
    state.series.setData([]);
  }
  if (state.markers) state.markers.setMarkers([]);
}

function resetChart(slot, message="No chart data") {
  const state = workspaceState.charts[slot];
  if (!state) return;
  state.requestVersion += 1;
  if (state.abort) {
    state.abort.abort();
    state.abort = null;
  }
  state.payload = null;
  manualReviewRender();
  clearInteractiveChart(slot);
  $("chart" + slot + "Empty").hidden = false;
  $("chart" + slot + "Empty").textContent = message;
  $("chart" + slot + "Status").textContent = message;
  $("chart" + slot + "Overlay").textContent = "Overlay —";
  $("chart" + slot + "Range").textContent = "—";
  $("chart" + slot + "Title").textContent =
    intervalLabel(state.interval) + " Price · " + (workspaceState.symbol || "—");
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

function pricePrecision(value) {
  const n = Math.abs(Number(value));
  if (!Number.isFinite(n)) return 8;
  if (n >= 1000) return 2;
  if (n >= 1) return 4;
  if (n >= 0.01) return 6;
  return 8;
}

function chartTimeLabel(time, interval, detailed=false) {
  const seconds = Number(time);
  if (!Number.isFinite(seconds)) return "";
  const date = new Date(seconds * 1000);
  const dayLevel = interval === "1d" || interval === "4h";
  const options = detailed
    ? {timeZone:"Asia/Jakarta", day:"2-digit", month:"2-digit", year:"2-digit", hour:"2-digit", minute:"2-digit"}
    : dayLevel
      ? {timeZone:"Asia/Jakarta", day:"2-digit", month:"2-digit", hour:"2-digit"}
      : {timeZone:"Asia/Jakarta", hour:"2-digit", minute:"2-digit"};
  return new Intl.DateTimeFormat("id-ID", options).format(date);
}

function ensureInteractiveChart(slot) {
  const state = workspaceState.charts[slot];
  const surface = $("candidateChart" + slot);
  const L = window.LightweightCharts;
  if (!state || !surface || !L?.createChart || !L?.CandlestickSeries || !L?.createSeriesMarkers) {
    return null;
  }
  if (state.lwc && state.series && state.markers) return state;

  const api = L.createChart(surface, {
    autoSize:true,
    layout:{
      background:{type:L.ColorType.Solid, color:"#0b1118"},
      textColor:"#8fa1b5",
      fontFamily:"ui-monospace, SFMono-Regular, Menlo, monospace",
      fontSize:10,
      attributionLogo:true,
    },
    grid:{
      vertLines:{color:"rgba(148,163,184,.08)"},
      horzLines:{color:"rgba(148,163,184,.10)"},
    },
    crosshair:{
      mode:L.CrosshairMode.Normal,
      vertLine:{color:"rgba(148,163,184,.46)", width:1, style:L.LineStyle.Dashed, labelBackgroundColor:"#263445"},
      horzLine:{color:"rgba(148,163,184,.46)", width:1, style:L.LineStyle.Dashed, labelBackgroundColor:"#263445"},
    },
    rightPriceScale:{
      borderColor:"#263445",
      scaleMargins:{top:0.07,bottom:0.07},
      autoScale:true,
    },
    timeScale:{
      borderColor:"#263445",
      timeVisible:true,
      secondsVisible:false,
      rightOffset:2,
      minBarSpacing:0.5,
      lockVisibleTimeRangeOnResize:true,
      rightBarStaysOnScroll:true,
      tickMarkFormatter:(time) => chartTimeLabel(time, workspaceState.charts[slot]?.interval || "5m", false),
    },
    localization:{
      locale:"id-ID",
      priceFormatter:priceLabel,
      timeFormatter:(time) => chartTimeLabel(time, workspaceState.charts[slot]?.interval || "5m", true),
    },
    handleScroll:{
      mouseWheel:true,
      pressedMouseMove:true,
      horzTouchDrag:true,
      vertTouchDrag:false,
    },
    handleScale:{
      axisPressedMouseMove:{time:true,price:true},
      mouseWheel:true,
      pinch:true,
    },
    kineticScroll:{mouse:true,touch:true},
  });

  const series = api.addSeries(L.CandlestickSeries, {
    upColor:"#38d996",
    downColor:"#ff6b7a",
    borderVisible:false,
    wickUpColor:"#38d996",
    wickDownColor:"#ff6b7a",
    priceLineVisible:false,
    lastValueVisible:true,
  });
  const markers = L.createSeriesMarkers(series, [], {autoScale:false});

  state.lwc = api;
  state.series = series;
  state.markers = markers;
  state.priceLines = [];
  surface.dataset.renderer = "LIGHTWEIGHT_CHARTS_5_2_1";
  surface.dataset.zoom = "WHEEL_PINCH_AXIS";
  surface.dataset.pan = "DRAG";
  return state;
}

function drawChart(slot, payload) {
  const state = workspaceState.charts[slot];
  const candles = Array.isArray(payload?.candles) ? payload.candles : [];
  if (!state || !candles.length) {
    resetChart(slot, "Candle tidak tersedia.");
    return;
  }

  const renderer = ensureInteractiveChart(slot);
  if (!renderer) {
    resetChart(slot, "Lightweight Charts unavailable · fail closed.");
    return;
  }

  const L = window.LightweightCharts;
  const candleData = candles.map(row => ({
    time:Math.floor(Number(row.open_time_ms) / 1000),
    open:Number(row.open),
    high:Number(row.high),
    low:Number(row.low),
    close:Number(row.close),
  })).filter(row =>
    Number.isFinite(row.time) &&
    Number.isFinite(row.open) &&
    Number.isFinite(row.high) &&
    Number.isFinite(row.low) &&
    Number.isFinite(row.close)
  );

  if (!candleData.length) {
    resetChart(slot, "OHLC invalid.");
    return;
  }

  const lastClose = candleData[candleData.length - 1].close;
  const precision = pricePrecision(lastClose);
  renderer.series.applyOptions({
    priceFormat:{type:"price", precision, minMove:10 ** (-precision)},
  });
  renderer.series.setData(candleData);

  for (const line of renderer.priceLines || []) {
    try { renderer.series.removePriceLine(line); } catch (_) {}
  }
  renderer.priceLines = [];

  const overlay = payload?.presentation_overlays || {};
  const snrLevels = Array.isArray(overlay.snr_levels) ? overlay.snr_levels : [];
  snrLevels.forEach(level => {
    const price = Number(level.price);
    if (!Number.isFinite(price)) return;
    const support = level.side === "SUPPORT";
    const prefix = support ? "S" : "R";
    const line = renderer.series.createPriceLine({
      price,
      color:support ? "rgba(56,217,150,.78)" : "rgba(255,184,76,.78)",
      lineWidth:Number(level.touch_count) >= 2 ? 2 : 1,
      lineStyle:L.LineStyle.Dashed,
      axisLabelVisible:true,
      title:prefix + String(level.rank || ""),
    });
    renderer.priceLines.push(line);
  });

  const pivots = Array.isArray(overlay.pivots) ? overlay.pivots : [];
  const markerData = [];
  pivots.forEach(point => {
    const index = Number(point.index);
    const price = Number(point.price);
    if (!Number.isInteger(index) || index < 0 || index >= candleData.length || !Number.isFinite(price)) return;
    if (!["HH", "HL", "LH", "LL"].includes(point.label)) return;
    const highPivot = point.kind === "HIGH";
    markerData.push({
      time:candleData[index].time,
      position:highPivot ? "atPriceTop" : "atPriceBottom",
      price,
      color:highPivot ? "#ffd666" : "#76d0ff",
      shape:"circle",
      text:point.label,
      size:0.8,
    });
  });
  renderer.markers.setMarkers(markerData);

  renderer.lwc.timeScale().fitContent();

  state.payload = payload;
  manualReviewRender();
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
const ALERT_SERVER_REHYDRATE_MS = 15000;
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

const CUSTOM_PLAN_SCHEMA = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1";
const CUSTOM_PLAN_SCHEMA_V2 = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V2";
const CUSTOM_PLAN_LANES = Object.freeze({
  FAST:"5M",
  MEDIUM:"15M",
  SWING:"1H",
});
const CUSTOM_PLAN_LANE_EXPIRES_MAX = Object.freeze({
  FAST:12,
  MEDIUM:24,
  SWING:168,
});
const CUSTOM_PLAN_STRUCTURE_TFS = Object.freeze({
  FAST:["5M"],
  MEDIUM:["5M","15M"],
  SWING:["15M","1H"],
});
const CUSTOM_PLAN_PHASE_MODES = Object.freeze({
  FRESH:"FIRST_IGNITION",
  CONTINUATION:"SHALLOW_ACCEPTANCE",
  SECOND_LEG:"REACCELERATION",
});
const CUSTOM_PLAN_MODEL = "SPOT_V4_BROWSER_LOCAL_ALERT2_V1";
const CUSTOM_PLAN_TF = new Map([
  ["5M","5m"], ["15M","15m"], ["30M","30m"],
  ["1H","1h"], ["4H","4h"], ["1D","1d"],
]);
const CUSTOM_PLAN_BS_STATES = new Set(["NONE","CANDIDATE","READY","OPEN"]);
const CUSTOM_PLAN_CONDITIONS = new Set([
  "PRICE_IN_ZONE",
  "PRICE_ABOVE",
  "PRICE_BELOW",
  "CANDLE_CLOSE_ABOVE",
  "CANDLE_CLOSE_BELOW",
  "MOVE_UP_PCT",
  "MOVE_DOWN_PCT",
  "HH_CONFIRMED",
  "HL_CONFIRMED",
  "LH_CONFIRMED",
  "LL_CONFIRMED",
  "BS_STATUS_IN",
]);
const CUSTOM_PLAN_UNSUPPORTED_CANDIDATE_CONDITIONS = new Set([
  "SNR_BREAK", "SNR_RECLAIM", "SNR_RETEST", "BLOCKER_CLEARED",
]);

function plainObject(value) {
  return value != null && typeof value === "object" && !Array.isArray(value);
}

function strictKeys(obj, allowed, required, path) {
  if (!plainObject(obj)) return path + "_MUST_BE_OBJECT";
  for (const key of Object.keys(obj)) {
    if (!allowed.includes(key)) return path + "_UNKNOWN_KEY_" + key;
  }
  for (const key of required) {
    if (!(key in obj)) return path + "_MISSING_" + key;
  }
  return null;
}

function finitePositive(value) {
  const number = Number(value);
  return Number.isFinite(number) && number > 0 ? number : null;
}

function normalizeCustomTimeframe(value) {
  const tf = String(value || "").trim().toUpperCase();
  return CUSTOM_PLAN_TF.has(tf) ? tf : null;
}

function validateCustomCondition(raw, planTimeframe) {
  if (!plainObject(raw)) return {ok:false, error:"CONDITION_MUST_BE_OBJECT"};
  const type = String(raw.type || "").trim().toUpperCase();
  if (!type) return {ok:false, error:"CONDITION_TYPE_REQUIRED"};
  if (CUSTOM_PLAN_UNSUPPORTED_CANDIDATE_CONDITIONS.has(type)) {
    return {ok:false, error:"CONDITION_NOT_ENABLED_V1_" + type};
  }
  if (!CUSTOM_PLAN_CONDITIONS.has(type)) {
    return {ok:false, error:"UNKNOWN_CONDITION_" + type};
  }

  if (type === "PRICE_IN_ZONE") {
    const err = strictKeys(raw, ["type"], ["type"], "CONDITION_" + type);
    return err ? {ok:false,error:err} : {ok:true, condition:{type}};
  }

  if (type === "PRICE_ABOVE" || type === "PRICE_BELOW") {
    const err = strictKeys(raw, ["type","price"], ["type","price"], "CONDITION_" + type);
    if (err) return {ok:false,error:err};
    const price = finitePositive(raw.price);
    if (price == null) return {ok:false,error:type + "_PRICE_INVALID"};
    return {ok:true, condition:{type,price}};
  }

  if (type === "CANDLE_CLOSE_ABOVE" || type === "CANDLE_CLOSE_BELOW") {
    const err = strictKeys(raw, ["type","price","timeframe"], ["type","price"], "CONDITION_" + type);
    if (err) return {ok:false,error:err};
    const price = finitePositive(raw.price);
    const timeframe = normalizeCustomTimeframe(raw.timeframe || planTimeframe);
    if (price == null) return {ok:false,error:type + "_PRICE_INVALID"};
    if (!timeframe) return {ok:false,error:type + "_TIMEFRAME_INVALID"};
    return {ok:true, condition:{type,price,timeframe}};
  }

  if (type === "MOVE_UP_PCT" || type === "MOVE_DOWN_PCT") {
    const err = strictKeys(raw, ["type","pct"], ["type","pct"], "CONDITION_" + type);
    if (err) return {ok:false,error:err};
    const pct = Number(raw.pct);
    if (!Number.isFinite(pct) || pct <= 0 || pct > 1000) {
      return {ok:false,error:type + "_PCT_OUT_OF_RANGE"};
    }
    return {ok:true, condition:{type,pct}};
  }

  if (["HH_CONFIRMED","HL_CONFIRMED","LH_CONFIRMED","LL_CONFIRMED"].includes(type)) {
    const err = strictKeys(raw, ["type","timeframe","within_bars"], ["type"], "CONDITION_" + type);
    if (err) return {ok:false,error:err};
    const timeframe = normalizeCustomTimeframe(raw.timeframe || planTimeframe);
    const withinBars = raw.within_bars == null ? 6 : Number(raw.within_bars);
    if (!timeframe) return {ok:false,error:type + "_TIMEFRAME_INVALID"};
    if (!Number.isInteger(withinBars) || withinBars < 1 || withinBars > 20) {
      return {ok:false,error:type + "_WITHIN_BARS_OUT_OF_RANGE"};
    }
    return {ok:true, condition:{type,timeframe,within_bars:withinBars}};
  }

  if (type === "BS_STATUS_IN") {
    const err = strictKeys(raw, ["type","states"], ["type","states"], "CONDITION_" + type);
    if (err) return {ok:false,error:err};
    if (!Array.isArray(raw.states) || raw.states.length < 1 || raw.states.length > 4) {
      return {ok:false,error:"BS_STATUS_IN_STATES_INVALID"};
    }
    const states = [...new Set(raw.states.map(value => String(value || "").trim().toUpperCase()))];
    if (!states.length || states.some(value => !CUSTOM_PLAN_BS_STATES.has(value))) {
      return {ok:false,error:"BS_STATUS_IN_UNKNOWN_STATE"};
    }
    return {ok:true, condition:{type,states}};
  }
  return {ok:false,error:"UNKNOWN_CONDITION_" + type};
}

function validateCustomPlanObject(raw) {
  if (!plainObject(raw)) return {ok:false,error:"PLAN_MUST_BE_OBJECT"};
  const isV2 = raw.schema === CUSTOM_PLAN_SCHEMA_V2;
  const baseFields = ["schema","symbol","side","timeframe","entry","conditions","invalidation","targets","expires_in_hours","repeat","note"];
  const v2Fields = ["trading_lane","movement_stage","entry_mode"];
  const topError = strictKeys(
    raw,
    isV2 ? [...baseFields,...v2Fields] : baseFields,
    isV2
      ? ["schema","symbol","side","timeframe","entry","conditions","invalidation","targets","expires_in_hours","repeat",...v2Fields]
      : ["schema","symbol","side","timeframe","entry","conditions","invalidation","targets","expires_in_hours","repeat"],
    "PLAN"
  );
  if (topError) return {ok:false,error:topError};
  if (raw.schema !== CUSTOM_PLAN_SCHEMA && !isV2) return {ok:false,error:"SCHEMA_MISMATCH"};
  const lane = isV2 ? String(raw.trading_lane || "").trim().toUpperCase() : null;
  const movementStage = isV2 ? String(raw.movement_stage || "").trim().toUpperCase() : null;
  const entryMode = isV2 ? String(raw.entry_mode || "").trim().toUpperCase() : null;
  if (isV2) {
    if (!Object.hasOwn(CUSTOM_PLAN_LANES,lane)) return {ok:false,error:"TRADING_LANE_INVALID"};
    if (movementStage === "CHASE") return {ok:false,error:"CHASE_IS_SKIP_NOT_ENTRY"};
    if (!Object.hasOwn(CUSTOM_PLAN_PHASE_MODES,movementStage)) return {ok:false,error:"MOVEMENT_STAGE_INVALID"};
    if (entryMode !== CUSTOM_PLAN_PHASE_MODES[movementStage]) return {ok:false,error:"ENTRY_MODE_STAGE_MISMATCH"};
    if (String(raw.timeframe || "").trim().toUpperCase() !== CUSTOM_PLAN_LANES[lane]) {
      return {ok:false,error:"TRADING_LANE_TRIGGER_TIMEFRAME_MISMATCH"};
    }
  }

  const symbol = normalizeCandidateSymbol(raw.symbol);
  if (!symbol) return {ok:false,error:"SYMBOL_INVALID"};
  const side = String(raw.side || "").trim().toUpperCase();
  if (!["LONG","SHORT"].includes(side)) return {ok:false,error:"SIDE_MUST_BE_LONG_OR_SHORT"};
  const timeframe = normalizeCustomTimeframe(raw.timeframe);
  if (!timeframe) return {ok:false,error:"TIMEFRAME_UNSUPPORTED"};

  const entryError = strictKeys(raw.entry, ["type","low","high"], ["type","low","high"], "ENTRY");
  if (entryError) return {ok:false,error:entryError};
  if (String(raw.entry.type || "").toUpperCase() !== "ZONE") {
    return {ok:false,error:"ENTRY_TYPE_ONLY_ZONE_V1"};
  }
  const low = finitePositive(raw.entry.low);
  const high = finitePositive(raw.entry.high);
  if (low == null || high == null || !(high > low)) {
    return {ok:false,error:"ENTRY_ZONE_GEOMETRY_INVALID"};
  }

  const invalidation = finitePositive(raw.invalidation);
  if (invalidation == null) return {ok:false,error:"INVALIDATION_INVALID"};
  if (side === "LONG" && !(invalidation < low)) {
    return {ok:false,error:"LONG_INVALIDATION_MUST_BE_BELOW_ENTRY"};
  }
  if (side === "SHORT" && !(invalidation > high)) {
    return {ok:false,error:"SHORT_INVALIDATION_MUST_BE_ABOVE_ENTRY"};
  }

  if (!Array.isArray(raw.targets) || raw.targets.length < 1 || raw.targets.length > 10) {
    return {ok:false,error:"TARGETS_COUNT_INVALID"};
  }
  const targets = raw.targets.map(finitePositive);
  if (targets.some(value => value == null)) return {ok:false,error:"TARGET_PRICE_INVALID"};
  if (side === "LONG") {
    if (targets.some(value => !(value > high))) return {ok:false,error:"LONG_TARGET_MUST_BE_ABOVE_ENTRY"};
    for (let i=1;i<targets.length;i+=1) {
      if (!(targets[i] > targets[i-1])) return {ok:false,error:"LONG_TARGETS_MUST_ASCEND"};
    }
  } else {
    if (targets.some(value => !(value < low))) return {ok:false,error:"SHORT_TARGET_MUST_BE_BELOW_ENTRY"};
    for (let i=1;i<targets.length;i+=1) {
      if (!(targets[i] < targets[i-1])) return {ok:false,error:"SHORT_TARGETS_MUST_DESCEND"};
    }
  }

  const conditionsError = strictKeys(raw.conditions, ["all"], ["all"], "CONDITIONS");
  if (conditionsError) return {ok:false,error:conditionsError};
  if (!Array.isArray(raw.conditions.all) || raw.conditions.all.length < 1 || raw.conditions.all.length > 8) {
    return {ok:false,error:"CONDITIONS_ALL_COUNT_INVALID"};
  }
  const conditions = [];
  let zoneConditionCount = 0;
  const seen = new Set();
  for (const item of raw.conditions.all) {
    const checked = validateCustomCondition(item, timeframe);
    if (!checked.ok) return checked;
    const condition = checked.condition;
    const identity = condition.type + ":" + (condition.timeframe || "") + ":" +
      (condition.price ?? "") + ":" + JSON.stringify(condition.states || []);
    if (seen.has(identity)) return {ok:false,error:"DUPLICATE_CONDITION_" + condition.type};
    seen.add(identity);
    if (condition.type === "PRICE_IN_ZONE") zoneConditionCount += 1;
    conditions.push(condition);
  }
  if (zoneConditionCount !== 1) return {ok:false,error:"PRICE_IN_ZONE_REQUIRED_EXACTLY_ONCE"};

  // V2 uses the lane's execution timeframe and an evaluable, simultaneous
  // price/closed-candle/structure conjunction. This does NOT imply a stored
  // breakout -> pullback -> reclaim sequence; it remains an advisory alert.
  if (isV2) {
    const closeType = side === "LONG" ? "CANDLE_CLOSE_ABOVE" : "CANDLE_CLOSE_BELOW";
    const structureTypes = side === "LONG"
      ? new Set(["HL_CONFIRMED","HH_CONFIRMED"])
      : new Set(["LH_CONFIRMED","LL_CONFIRMED"]);
    const laneTf = CUSTOM_PLAN_LANES[lane];
    const closeConditions = conditions.filter(c => c.type === closeType && c.timeframe === laneTf);
    if (!closeConditions.length) return {ok:false,error:"V2_LANE_CLOSE_TRIGGER_REQUIRED"};
    const refinementTfs = CUSTOM_PLAN_STRUCTURE_TFS[lane];
    if (!conditions.some(c => structureTypes.has(c.type) && refinementTfs.includes(c.timeframe))) {
      return {ok:false,error:"V2_LANE_STRUCTURE_REQUIRED"};
    }
    // Otherwise PRICE_IN_ZONE and the candle-close test may never overlap.
    if (closeConditions.some(c => side === "LONG" ? c.price > high : c.price < low)) {
      return {ok:false,error:"V2_TRIGGER_OUTSIDE_ZONE"};
    }
  }

  const expiresHours = Number(raw.expires_in_hours);
  const expiryMax = isV2 ? CUSTOM_PLAN_LANE_EXPIRES_MAX[lane] : 72;
  if (!Number.isFinite(expiresHours) || expiresHours < 0.25 || expiresHours > expiryMax) {
    return {ok:false,error:"EXPIRES_IN_HOURS_OUT_OF_RANGE"};
  }
  if (typeof raw.repeat !== "boolean") return {ok:false,error:"REPEAT_MUST_BE_BOOLEAN"};
  const note = raw.note == null ? "" : String(raw.note);
  if (note.length > 500) return {ok:false,error:"NOTE_TOO_LONG"};

  return {ok:true,plan:{
    schema:raw.schema,
    symbol,
    side,
    timeframe,
    ...(isV2 ? {trading_lane:lane,movement_stage:movementStage,entry_mode:entryMode} : {}),
    entry:{type:"ZONE",low,high},
    conditions:{all:conditions},
    invalidation,
    targets,
    expires_in_hours:expiresHours,
    repeat:raw.repeat,
    note,
    authority:"USER_MANUAL_ALERT",
    decision_authority:"NONE",
    execution_effect:"NONE",
    canonical_ready:false,
    automatic_promotion:false,
    ready_mutation:false,
    paper_mutation:false,
    canonical_telegram_signal_mutation:false,
    be_mutation:false,
    live_order_change:false,
  }};
}

function parseAndValidateCustomPlan(text) {
  let raw;
  try {
    raw = JSON.parse(String(text || ""));
  } catch (_) {
    return {ok:false,error:"MALFORMED_JSON"};
  }
  return validateCustomPlanObject(raw);
}

function invalidateCustomPlanImport(message="NOT VALIDATED") {
  workspaceState.alerts.customValidationSeq += 1;
  workspaceState.alerts.validatedCustomPlan = null;
  $("customPlanValidationStatus").textContent = message;
  $("armCustomPlanBtn").disabled = true;
  $("customPlanPreview").textContent = JSON.stringify({valid:false,status:message}, null, 2);
}

function validateCustomPlanImport() {
  const result = parseAndValidateCustomPlan($("customPlanInput").value);
  workspaceState.alerts.customValidationSeq += 1;
  if (!result.ok) {
    workspaceState.alerts.validatedCustomPlan = null;
    $("customPlanValidationStatus").textContent = "REJECTED · " + result.error;
    $("customPlanPreview").textContent = JSON.stringify({valid:false,error:result.error}, null, 2);
    $("armCustomPlanBtn").disabled = true;
    return result;
  }
  const frozen = JSON.parse(JSON.stringify(result.plan));
  workspaceState.alerts.validatedCustomPlan = frozen;
  $("customPlanValidationStatus").textContent = "VALIDATED · REVIEW BEFORE ARM";
  $("customPlanPreview").textContent = JSON.stringify(frozen, null, 2);
  $("armCustomPlanBtn").disabled = false;
  return {ok:true,plan:frozen};
}

function customPlanChartIntervals(plan) {
  const intervals = new Set();
  for (const condition of plan?.conditions?.all || []) {
    if (condition.timeframe && (
      condition.type.startsWith("CANDLE_CLOSE_") || condition.type.endsWith("_CONFIRMED")
    )) {
      const interval = CUSTOM_PLAN_TF.get(condition.timeframe);
      if (interval) intervals.add(interval);
    }
  }
  return [...intervals];
}

async function fetchCustomChartSnapshot(symbol, interval) {
  const normalized = normalizeCandidateSymbol(symbol);
  if (!normalized || ![...CUSTOM_PLAN_TF.values()].includes(interval)) {
    throw new Error("CUSTOM_CHART_REQUEST_INVALID");
  }
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 12000);
  try {
    const query = new URLSearchParams({interval,limit:"180"});
    const response = await fetch(
      "/api/v2/candidate-chart/" + encodeURIComponent(normalized) + "?" + query.toString(),
      {cache:"no-store",signal:controller.signal}
    );
    const payload = await response.json();
    if (!response.ok) throw new Error(payload?.detail || ("HTTP_" + response.status));
    if (String(payload?.symbol || "").toUpperCase() !== normalized) throw new Error("CUSTOM_CHART_SYMBOL_MISMATCH");
    if (payload?.interval !== interval) throw new Error("CUSTOM_CHART_INTERVAL_MISMATCH");
    if (
      payload?.ui?.decision_authority !== "NONE"
      || payload?.ui?.execution_effect !== "NONE"
      || payload?.ui?.browser_binance_connections !== 0
      || payload?.ui?.overlay_bs_authority !== false
    ) throw new Error("CUSTOM_CHART_AUTHORITY_INVARIANT");
    return payload;
  } finally {
    clearTimeout(timer);
  }
}

function latestClosedCandle(chart, nowMs=Date.now()) {
  const candles = Array.isArray(chart?.candles) ? chart.candles : [];
  for (let i=candles.length-1;i>=0;i-=1) {
    const closeTime = Number(candles[i]?.close_time_ms);
    if (Number.isFinite(closeTime) && closeTime < nowMs) return candles[i];
  }
  return null;
}

function customPlanConditionResult(condition, row, snapshot, charts, nowMs=Date.now()) {
  const plan = row.custom_plan;
  const price = Number(snapshot?.market?.price);
  if (condition.type !== "BS_STATUS_IN" && snapshot?.market?.stale !== false) {
    return {ok:false,unavailable:true,reason:"STALE_MARKET"};
  }
  if (condition.type !== "BS_STATUS_IN" && !(price > 0)) {
    return {ok:false,unavailable:true,reason:"INVALID_MARKET"};
  }
  if (condition.type === "PRICE_IN_ZONE") {
    return {ok:true,value:price >= plan.entry.low && price <= plan.entry.high};
  }
  if (condition.type === "PRICE_ABOVE") return {ok:true,value:price >= condition.price};
  if (condition.type === "PRICE_BELOW") return {ok:true,value:price <= condition.price};
  if (condition.type === "MOVE_UP_PCT" || condition.type === "MOVE_DOWN_PCT") {
    const base = Number(row.baseline_price);
    if (!(base > 0)) return {ok:false,unavailable:true,reason:"BASELINE_UNAVAILABLE"};
    const move = 100 * (price / base - 1);
    return {ok:true,value:condition.type === "MOVE_UP_PCT" ? move >= condition.pct : move <= -condition.pct};
  }
  if (condition.type === "BS_STATUS_IN") {
    if (snapshot?.bs?.stale !== false) return {ok:false,unavailable:true,reason:"STALE_BS"};
    return {ok:true,value:condition.states.includes(snapshot?.bs?.state)};
  }

  const interval = CUSTOM_PLAN_TF.get(condition.timeframe || plan.timeframe);
  const chart = charts.get(row.symbol + "|" + interval);
  if (!chart || chart.error) return {ok:false,unavailable:true,reason:"CHART_UNAVAILABLE"};

  if (condition.type === "CANDLE_CLOSE_ABOVE" || condition.type === "CANDLE_CLOSE_BELOW") {
    const candle = latestClosedCandle(chart, nowMs);
    const close = Number(candle?.close);
    if (!(close > 0)) return {ok:false,unavailable:true,reason:"CLOSED_CANDLE_UNAVAILABLE"};
    return {ok:true,value:condition.type === "CANDLE_CLOSE_ABOVE" ? close >= condition.price : close <= condition.price};
  }

  if (condition.type.endsWith("_CONFIRMED")) {
    const expected = condition.type.replace("_CONFIRMED","");
    const pivots = Array.isArray(chart?.presentation_overlays?.pivots)
      ? chart.presentation_overlays.pivots : [];
    const candleCount = Number(chart?.candle_count || 0);
    if (!candleCount) return {ok:false,unavailable:true,reason:"PIVOT_SOURCE_UNAVAILABLE"};
    const floor = Math.max(0, candleCount - Number(condition.within_bars || 6));
    const matched = pivots.some(point =>
      point?.label === expected
      && Number.isInteger(Number(point?.index))
      && Number(point.index) >= floor
    );
    return {ok:true,value:matched};
  }
  return {ok:false,unavailable:true,reason:"CONDITION_NOT_IMPLEMENTED"};
}

function evaluateCustomPlan(row, snapshot, charts, nowMs=Date.now()) {
  if (!row?.custom_plan) return {ok:false,unavailable:true,reason:"CUSTOM_PLAN_MISSING"};
  const details = [];
  for (const condition of row.custom_plan.conditions.all) {
    const result = customPlanConditionResult(condition,row,snapshot,charts,nowMs);
    if (!result.ok) return result;
    details.push({type:condition.type,value:Boolean(result.value)});
    if (!result.value) return {ok:true,value:false,details};
  }
  return {ok:true,value:true,details};
}


function alertRowActiveForWorkspace(row) {
  if (!row || row.status !== "ARMED") return false;
  // A Custom Plan becomes a server-owned lifecycle episode after its first
  // trigger. It belongs on Live/Telegram from that point, not in this waiting list.
  if (row.alert_type === "CUSTOM_PLAN" && Number(row.trigger_count || 0) > 0) return false;
  return true;
}

function loadAlertRows() {
  try {
    const raw = JSON.parse(localStorage.getItem(ALERT_STORAGE_KEY) || "[]");
    workspaceState.alerts.rows = Array.isArray(raw)
      ? raw.filter(row =>
          row
          && row.schema_version === ALERT_SCHEMA_VERSION
          && typeof row.id === "string"
          && typeof row.symbol === "string"
          && ["PRICE","MOVE","BS_ENTRY","CUSTOM_PLAN"].includes(row.alert_type)
          && ["ARMED","TRIGGERED","CANCELLED","EXPIRED"].includes(row.status)
          && alertRowActiveForWorkspace(row)
        ).slice(0, ALERT_MAX_ROWS)
      : [];
  } catch (_) {
    workspaceState.alerts.rows = [];
  }
}

function persistAlertRows() {
  workspaceState.alerts.rows = workspaceState.alerts.rows
    .filter(alertRowActiveForWorkspace)
    .slice(0, ALERT_MAX_ROWS);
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
  syncUiSelect($("alertType"));
  syncUiSelect($("alertCondition"));
  syncUiSelect($("alertExpiry"));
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
  if (row.alert_type === "CUSTOM_PLAN") {
    const plan = row.custom_plan || {};
    return "CUSTOM PLAN" + (plan.trading_lane ? " · " + plan.trading_lane + "/" + plan.movement_stage : "") + " · " + String(plan.side || "—") + " · ZONE " +
      fmtPrice(plan?.entry?.low) + " – " + fmtPrice(plan?.entry?.high);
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
      const editAction = row.status === "ARMED"
        && row.alert_type === "CUSTOM_PLAN"
        && Number(row.trigger_count || 0) === 0
        ? '<button class="alert-action-icon edit" type="button" data-alert-edit="' + escapeHtml(row.id) + '" aria-label="Edit Custom Plan" title="Edit Custom Plan"><span aria-hidden="true">✎</span></button>'
        : '';
      const actions = row.status === "ARMED"
        ? editAction + '<button class="btn secondary" type="button" data-alert-cancel="' + escapeHtml(row.id) + '">Cancel</button>'
        : '<button class="alert-action-icon delete" type="button" data-alert-delete="' + escapeHtml(row.id) + '" aria-label="Delete saved alert">' +
            '<img src="/static/icons/trash3.svg" alt="">' +
          '</button>';
      return '<div class="candidate-alert-row">' +
        '<div><strong>' + escapeHtml(row.symbol + " · " + alertRuleText(row)) + '</strong>' +
          '<small>' + escapeHtml(
            (row.alert_type === "CUSTOM_PLAN" ? "CUSTOM PLAN · USER_MANUAL_ALERT" : row.alert_type) +
            " · " + (row.repeat ? "REPEAT" : "ONE-SHOT")
          ) + '</small></div>' +
        '<div><span class="candidate-alert-state ' + escapeHtml(stateClass) + '">' + escapeHtml(row.status) + '</span>' +
          '<small>' + escapeHtml(evalText + triggerText + (row.server_sync_state ? " · " + row.server_sync_state : "")) + '</small></div>' +
        '<div><strong>' + escapeHtml(row.expires_at ? new Date(row.expires_at).toLocaleString("id-ID",{timeZone:"Asia/Jakarta"}) + " WIB" : "—") + '</strong>' +
          '<small>' + escapeHtml(row.notification_permission || "notification —") + '</small></div>' +
        '<div class="alert-row-actions">' + actions + '</div>' +
      '</div>';
    }).join("");
  }
  const armed = rows.filter(row => row.status === "ARMED").length;
  const triggered = rows.filter(row => row.status === "TRIGGERED").length;
  const staleSkipped = rows.filter(row => String(row.last_eval_result || "").includes("STALE")).length;
  $("alertStatusLabel").textContent = armed + " ACTIVE";
  const badge = $("alertBadge");
  if (badge) {
    badge.textContent = String(rows.length);
    badge.hidden = rows.length === 0;
    $("openAlertModalBtn").title = rows.length + " active alert(s)";
  }
  $("alertEngineStatus").textContent =
    armed + " armed · " + triggered + " triggered · " + staleSkipped +
    " stale-skipped · poll " + (ALERT_POLL_MS / 1000) + "s · tab must remain open";
}

function editableCustomPlanShape(plan) {
  const isV2 = plan?.schema === CUSTOM_PLAN_SCHEMA_V2;
  return {
    schema:isV2 ? CUSTOM_PLAN_SCHEMA_V2 : CUSTOM_PLAN_SCHEMA,
    ...(isV2 ? {
      trading_lane:String(plan?.trading_lane || ""),
      movement_stage:String(plan?.movement_stage || ""),
      entry_mode:String(plan?.entry_mode || ""),
    } : {}),
    symbol:String(plan?.symbol || ""),
    side:String(plan?.side || "LONG"),
    timeframe:String(plan?.timeframe || "15M"),
    entry:{
      type:"ZONE",
      low:Number(plan?.entry?.low),
      high:Number(plan?.entry?.high),
    },
    conditions:JSON.parse(JSON.stringify(plan?.conditions || {all:[]})),
    invalidation:Number(plan?.invalidation),
    targets:(plan?.targets || []).map(Number),
    expires_in_hours:Number(plan?.expires_in_hours),
    repeat:Boolean(plan?.repeat),
    note:String(plan?.note || ""),
  };
}

function fillEditCustomPlanForm(plan) {
  $("editCustomSymbol").value = plan.symbol || "";
  $("editCustomSide").value = plan.side || "LONG";
  $("editCustomTimeframe").value = plan.timeframe || "15M";
  $("editCustomEntryLow").value = Number.isFinite(Number(plan?.entry?.low)) ? String(plan.entry.low) : "";
  $("editCustomEntryHigh").value = Number.isFinite(Number(plan?.entry?.high)) ? String(plan.entry.high) : "";
  $("editCustomInvalidation").value = Number.isFinite(Number(plan?.invalidation)) ? String(plan.invalidation) : "";
  $("editCustomExpiresHours").value = Number.isFinite(Number(plan?.expires_in_hours)) ? String(plan.expires_in_hours) : "8";
  $("editCustomRepeat").checked = Boolean(plan?.repeat);
  $("editCustomTargets").value = (plan?.targets || []).join(", ");
  $("editCustomNote").value = String(plan?.note || "");
  $("editCustomConditions").textContent = JSON.stringify(plan?.conditions || {all:[]}, null, 2);
}

function editCustomTargetsFromText(value) {
  return String(value || "")
    .split(/[s,;]+/)
    .map(item => item.trim())
    .filter(Boolean)
    .map(Number);
}

function buildEditCustomPlanFromForm() {
  const base = workspaceState.alerts.editingCustomPlanBase;
  if (!base) return {ok:false,error:"EDIT_BASE_MISSING"};
  const raw = {
    schema:base.schema === CUSTOM_PLAN_SCHEMA_V2 ? CUSTOM_PLAN_SCHEMA_V2 : CUSTOM_PLAN_SCHEMA,
    ...(base.schema === CUSTOM_PLAN_SCHEMA_V2 ? {
      trading_lane:base.trading_lane,
      movement_stage:base.movement_stage,
      entry_mode:base.entry_mode,
    } : {}),
    symbol:String($("editCustomSymbol").value || ""),
    side:String($("editCustomSide").value || ""),
    timeframe:String($("editCustomTimeframe").value || ""),
    entry:{
      type:"ZONE",
      low:Number($("editCustomEntryLow").value),
      high:Number($("editCustomEntryHigh").value),
    },
    conditions:JSON.parse(JSON.stringify(base.conditions || {all:[]})),
    invalidation:Number($("editCustomInvalidation").value),
    targets:editCustomTargetsFromText($("editCustomTargets").value),
    expires_in_hours:Number($("editCustomExpiresHours").value),
    repeat:$("editCustomRepeat").checked === true,
    note:String($("editCustomNote").value || ""),
  };
  return validateCustomPlanObject(raw);
}

function openEditCustomPlan(id) {
  const row = workspaceState.alerts.rows.find(item => item.id === id);
  if (
    !row
    || row.alert_type !== "CUSTOM_PLAN"
    || row.status !== "ARMED"
    || Number(row.trigger_count || 0) !== 0
  ) return;

  const raw = editableCustomPlanShape(row.custom_plan || {});
  const validated = validateCustomPlanObject(raw);
  if (!validated.ok) {
    $("alertEngineStatus").textContent = "EDIT BLOCKED · " + validated.error;
    return;
  }
  const plan = editableCustomPlanShape(validated.plan);
  workspaceState.alerts.editingCustomAlertId = row.id;
  workspaceState.alerts.editingCustomPlanBase = plan;
  fillEditCustomPlanForm(plan);
  $("editCustomPlanJson").value = JSON.stringify(plan, null, 2);
  $("editCustomPlanStatus").textContent = "READY · ARMED / UNTRIGGERED";
  $("editCustomPlanMeta").textContent =
    [row.public_signal_id || row.id, row.symbol, "revision " + Number(row.edit_revision || 0), "server guarded"]
      .join(" · ");
  openWorkspaceModal("editCustomPlanModal", "#editCustomEntryLow");
}

function applyEditCustomPlanJson() {
  const id = workspaceState.alerts.editingCustomAlertId;
  const row = workspaceState.alerts.rows.find(item => item.id === id);
  if (!row) return;
  const parsed = parseAndValidateCustomPlan($("editCustomPlanJson").value);
  if (!parsed.ok) {
    $("editCustomPlanStatus").textContent = "JSON REJECTED · " + parsed.error;
    return;
  }
  if (parsed.plan.symbol !== row.symbol) {
    $("editCustomPlanStatus").textContent = "JSON REJECTED · SYMBOL_IMMUTABLE";
    return;
  }
  const plan = editableCustomPlanShape(parsed.plan);
  workspaceState.alerts.editingCustomPlanBase = plan;
  fillEditCustomPlanForm(plan);
  $("editCustomPlanJson").value = JSON.stringify(plan, null, 2);
  $("editCustomPlanStatus").textContent = "JSON APPLIED · REVIEW THEN SAVE";
}

async function saveEditedCustomPlan() {
  const id = workspaceState.alerts.editingCustomAlertId;
  const row = workspaceState.alerts.rows.find(item => item.id === id);
  if (
    !row
    || row.alert_type !== "CUSTOM_PLAN"
    || row.status !== "ARMED"
    || Number(row.trigger_count || 0) !== 0
  ) {
    $("editCustomPlanStatus").textContent = "EDIT BLOCKED · ALERT_NOT_EDITABLE";
    return;
  }

  const built = buildEditCustomPlanFromForm();
  if (!built.ok) {
    $("editCustomPlanStatus").textContent = "EDIT REJECTED · " + built.error;
    return;
  }
  const plan = built.plan;
  if (plan.symbol !== row.symbol) {
    $("editCustomPlanStatus").textContent = "EDIT REJECTED · SYMBOL_IMMUTABLE";
    return;
  }

  $("saveEditCustomPlanBtn").disabled = true;
  $("editCustomPlanStatus").textContent = "VALIDATING FRESH SOURCES…";
  try {
    const snapshotPromise = fetchAlertSnapshot(plan.symbol);
    const chartIntervals = customPlanChartIntervals(plan);
    const chartsPromise = Promise.all(chartIntervals.map(async interval => [
      plan.symbol + "|" + interval,
      await fetchCustomChartSnapshot(plan.symbol, interval),
    ]));
    const [snapshot, chartPairs] = await Promise.all([snapshotPromise, chartsPromise]);

    const marketPrice = Number(snapshot?.market?.price);
    if (snapshot?.market?.stale !== false || !(marketPrice > 0)) {
      throw new Error("STALE_OR_INVALID_MARKET_SOURCE");
    }
    const needsBs = plan.conditions.all.some(condition => condition.type === "BS_STATUS_IN");
    if (needsBs && snapshot?.bs?.stale !== false) throw new Error("STALE_BS_SOURCE");

    const current = evaluateCustomPlan(
      {symbol:plan.symbol, alert_type:"CUSTOM_PLAN", custom_plan:plan, baseline_price:marketPrice},
      snapshot,
      new Map(chartPairs),
      Date.now()
    );
    if (!current.ok) throw new Error("CUSTOM_SOURCE_UNAVAILABLE_" + String(current.reason || "UNKNOWN"));
    if (current.value) throw new Error("CUSTOM_CONDITION_ALREADY_TRUE");

    const nowMs = Date.now();
    const expiresSeconds = Math.round(Number(plan.expires_in_hours) * 3600);
    const updated = {
      ...row,
      custom_plan:plan,
      repeat:plan.repeat,
      armed_at:new Date(nowMs).toISOString(),
      expires_in_seconds:expiresSeconds,
      expires_at_ms:nowMs + expiresSeconds * 1000,
      expires_at:new Date(nowMs + expiresSeconds * 1000).toISOString(),
      baseline_price:marketPrice,
      arm_price:marketPrice,
      arm_bs_state:snapshot?.bs?.state || "UNKNOWN",
      trigger_count:0,
      latched:false,
      last_eval_at:null,
      last_eval_result:"EDIT_VALIDATED_WAITING",
      last_condition_detail:current.details || [],
      server_sync_state:"EDIT_PENDING",
      pending_edit_revision:Number(row.edit_revision || 0) + 1,
    };

    const synced = await syncManualAlertServer(updated, "EDIT");
    if (!synced) throw new Error(updated.server_sync_error || "EDIT_SYNC_FAILED");
    updated.server_sync_state = "QUEUED_EDIT";

    const index = workspaceState.alerts.rows.findIndex(item => item.id === row.id);
    if (index >= 0) workspaceState.alerts.rows[index] = updated;
    workspaceState.alerts.editingCustomPlanBase = editableCustomPlanShape(plan);
    persistAlertRows();
    renderAlertRows();
    $("editCustomPlanJson").value = JSON.stringify(editableCustomPlanShape(plan), null, 2);
    $("editCustomPlanStatus").textContent = "EDIT QUEUED · SERVER WILL REVALIDATE";
    setTimeout(() => void rehydrateActiveAlertsFromServer(), 5000);
  } catch (err) {
    $("editCustomPlanStatus").textContent = "EDIT REJECTED · " + String(err?.message || err);
  } finally {
    $("saveEditCustomPlanBtn").disabled = false;
  }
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
    : row.alert_type === "CUSTOM_PLAN"
      ? row.symbol + " CUSTOM PLAN condition met · Canonical BS READY: NO"
      : row.symbol + " " + alertRuleText(row) + " · price " + fmtPrice(price);
  try {
    new Notification(
      (row.alert_type === "CUSTOM_PLAN" ? "CUSTOM ENTRY ALERT · " : "BOTTRADE Alert · ") + row.symbol,
      {
        body,
        tag: "bottrade-alert-" + row.id,
        renotify: Boolean(row.repeat),
      }
    );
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

async function syncManualAlertServer(row, action) {
  if (!row || !["UPSERT","EDIT","BROWSER_TRIGGER","CANCEL","DELETE"].includes(action)) return false;
  try {
    const response = await bsPrivateFetch("/api/v2/custom-signal/manual-event", {
      method:"POST",
      headers:{"Content-Type":"application/json"},
      cache:"no-store",
      body:JSON.stringify({action, alert:row}),
    });
    const payload = await response.json();
    if (!response.ok || payload?.status !== "QUEUED") {
      throw new Error(payload?.detail || ("HTTP_" + response.status));
    }
    row.server_sync_state = "QUEUED_" + action;
    row.server_sync_at = new Date().toISOString();
    return true;
  } catch (err) {
    row.server_sync_state = "ERROR_" + action;
    row.server_sync_error = String(err?.message || err);
    return false;
  }
}

function syncExistingManualAlertsToServer(serverIds=new Set()) {
  for (const row of workspaceState.alerts.rows) {
    if (row?.status === "ARMED" && !serverIds.has(row.id)) {
      void syncManualAlertServer(row, "UPSERT");
    }
  }
}

async function fetchServerAlertMirror() {
  const response = await fetch("/api/v2/custom-signal/feed?limit=100", {cache:"no-store"});
  const payload = await response.json();
  if (!response.ok) throw new Error(payload?.detail || ("HTTP_" + response.status));
  if (
    payload?.decision_authority !== "NONE"
    || payload?.execution_effect !== "NONE"
    || payload?.signal_dev_mixed !== false
    || !Array.isArray(payload?.active_alerts)
  ) throw new Error("ACTIVE_ALERT_MIRROR_AUTHORITY_INVALID");
  return payload;
}

async function rehydrateActiveAlertsFromServer({syncLocal=false}={}) {
  if (workspaceState.alerts.serverRehydrateInFlight) return false;
  workspaceState.alerts.serverRehydrateInFlight = true;
  try {
    const payload = await fetchServerAlertMirror();
    const active = payload.active_alerts || [];
    const states = payload.alert_states && typeof payload.alert_states === "object"
      ? payload.alert_states : {};
    const byId = new Map(workspaceState.alerts.rows.map(row => [row.id, row]));

    for (const [id, state] of Object.entries(states)) {
      if (!byId.has(id)) continue;
      if (String(state?.state || "") !== "ARMED" || state?.presentation_hidden === true) {
        byId.delete(id);
      }
    }

    for (const serverRow of active) {
      if (!serverRow || typeof serverRow.id !== "string") continue;
      const local = byId.get(serverRow.id);
      if (
        local?.server_sync_state === "QUEUED_EDIT"
        && Number(serverRow.edit_revision || 0) < Number(local.pending_edit_revision || 0)
      ) {
        continue;
      }
      const merged = {
        ...(local || {}),
        ...serverRow,
        notification_permission:
          local?.notification_permission && local.notification_permission !== "SERVER_REHYDRATED"
            ? local.notification_permission
            : (serverRow.notification_permission || "SERVER_REHYDRATED"),
        server_sync_state:"SERVER_DURABLE",
      };
      if (alertRowActiveForWorkspace(merged)) byId.set(merged.id, merged);
    }

    workspaceState.alerts.rows = [...byId.values()]
      .filter(alertRowActiveForWorkspace)
      .sort((a,b) => String(b.created_at || "").localeCompare(String(a.created_at || "")))
      .slice(0, ALERT_MAX_ROWS);
    persistAlertRows();
    renderAlertRows();

    if (syncLocal) {
      const serverIds = new Set(active.map(row => row?.id).filter(Boolean));
      syncExistingManualAlertsToServer(serverIds);
    }
    return true;
  } catch (err) {
    const target = $("alertEngineStatus");
    if (target) target.textContent = "SERVER REHYDRATE ERROR · " + String(err?.message || err);
    return false;
  } finally {
    workspaceState.alerts.serverRehydrateInFlight = false;
  }
}

function scheduleAlertServerRehydrate() {
  clearInterval(workspaceState.alerts.serverRehydrateTimer);
  workspaceState.alerts.serverRehydrateTimer = setInterval(
    () => void rehydrateActiveAlertsFromServer(),
    ALERT_SERVER_REHYDRATE_MS
  );
}

function triggerAlert(row, snapshot, nowMs) {
  row.trigger_count = Number(row.trigger_count || 0) + 1;
  row.last_triggered_at = new Date(nowMs).toISOString();
  row.last_eval_result = "TRIGGERED";
  row.latched = true;
  emitWebNotification(row, snapshot);
  if (!row.repeat) row.status = "TRIGGERED";
  if (typeof syncManualAlertServer === "function") {
    void syncManualAlertServer(row, "BROWSER_TRIGGER");
  }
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

    const chartKeys = new Set();
    for (const row of armed) {
      if (row.alert_type !== "CUSTOM_PLAN" || !row.custom_plan) continue;
      for (const interval of customPlanChartIntervals(row.custom_plan)) {
        chartKeys.add(row.symbol + "|" + interval);
      }
    }
    const charts = new Map();
    await Promise.all([...chartKeys].map(async key => {
      const [symbol, interval] = key.split("|");
      try {
        charts.set(key, await fetchCustomChartSnapshot(symbol, interval));
      } catch (err) {
        charts.set(key, {error:String(err?.message || err)});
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

      let condition = null;
      if (row.alert_type === "CUSTOM_PLAN") {
        const result = evaluateCustomPlan(row, snapshot, charts, nowMs);
        if (!result.ok) {
          row.last_eval_result = "CUSTOM_" + String(result.reason || "SOURCE_UNAVAILABLE") + "_SKIPPED";
          changed = true;
          continue;
        }
        row.last_condition_detail = result.details || [];
        condition = Boolean(result.value);
      } else {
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
        condition = alertConditionTrue(row, snapshot);
      }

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
    void syncManualAlertServer(row, "UPSERT");
    void evaluateAlertEngine();
  } catch (err) {
    $("alertEngineStatus").textContent = String(err?.message || err) + " · ARM rejected.";
  } finally {
    renderAlertDraftPreview();
  }
}

async function armValidatedCustomPlan() {
  const plan = workspaceState.alerts.validatedCustomPlan
    ? JSON.parse(JSON.stringify(workspaceState.alerts.validatedCustomPlan))
    : null;
  if (!plan) {
    $("customPlanValidationStatus").textContent = "VALIDATE IMPORT BEFORE ARM";
    return;
  }

  const armedRows = workspaceState.alerts.rows.filter(row => row.status === "ARMED");
  if (armedRows.length >= ALERT_MAX_ARMED) {
    $("customPlanValidationStatus").textContent = "MAX_ARMED_ALERTS_REACHED";
    return;
  }
  const activeSymbols = new Set(armedRows.map(row => row.symbol));
  activeSymbols.add(plan.symbol);
  if (activeSymbols.size > ALERT_MAX_ACTIVE_SYMBOLS) {
    $("customPlanValidationStatus").textContent = "MAX_ACTIVE_SYMBOLS_REACHED";
    return;
  }

  const validationSeq = workspaceState.alerts.customValidationSeq;
  $("armCustomPlanBtn").disabled = true;
  $("customPlanValidationStatus").textContent = "ARMING · VERIFYING SOURCES";
  try {
    const permissionPromise = requestWebNotificationPermission();
    const snapshotPromise = fetchAlertSnapshot(plan.symbol);
    const chartIntervals = customPlanChartIntervals(plan);
    const chartsPromise = Promise.all(chartIntervals.map(async interval => [
      plan.symbol + "|" + interval,
      await fetchCustomChartSnapshot(plan.symbol, interval),
    ]));
    const [permission, snapshot, chartPairs] = await Promise.all([
      permissionPromise,
      snapshotPromise,
      chartsPromise,
    ]);
    if (validationSeq !== workspaceState.alerts.customValidationSeq) {
      throw new Error("CUSTOM_IMPORT_CHANGED_DURING_ARM");
    }

    const marketPrice = Number(snapshot?.market?.price);
    if (snapshot?.market?.stale !== false || !(marketPrice > 0)) {
      throw new Error("STALE_OR_INVALID_MARKET_SOURCE");
    }
    const needsBs = plan.conditions.all.some(condition => condition.type === "BS_STATUS_IN");
    if (needsBs && snapshot?.bs?.stale !== false) throw new Error("STALE_BS_SOURCE");

    const nowMs = Date.now();
    const draftRow = {
      symbol:plan.symbol,
      alert_type:"CUSTOM_PLAN",
      custom_plan:plan,
      baseline_price:marketPrice,
    };
    const current = evaluateCustomPlan(draftRow, snapshot, new Map(chartPairs), nowMs);
    if (!current.ok) throw new Error("CUSTOM_SOURCE_UNAVAILABLE_" + String(current.reason || "UNKNOWN"));
    if (current.value) throw new Error("CUSTOM_CONDITION_ALREADY_TRUE");

    const expiresSeconds = Math.round(Number(plan.expires_in_hours) * 3600);
    const row = {
      schema_version:ALERT_SCHEMA_VERSION,
      model:CUSTOM_PLAN_MODEL,
      id:alertId(),
      symbol:plan.symbol,
      alert_type:"CUSTOM_PLAN",
      source:"USER_CUSTOM_PLAN",
      authority:"USER_MANUAL_ALERT",
      decision_authority:"NONE",
      execution_effect:"NONE",
      canonical_ready:false,
      automatic_promotion:false,
      ready_mutation:false,
      paper_mutation:false,
      canonical_telegram_signal_mutation:false,
      be_mutation:false,
      live_order_change:false,
      custom_plan:plan,
      repeat:plan.repeat,
      expires_in_seconds:expiresSeconds,
      status:"ARMED",
      created_at:new Date(nowMs).toISOString(),
      armed_at:new Date(nowMs).toISOString(),
      expires_at_ms:nowMs + expiresSeconds * 1000,
      expires_at:new Date(nowMs + expiresSeconds * 1000).toISOString(),
      baseline_price:marketPrice,
      arm_price:marketPrice,
      arm_bs_state:snapshot?.bs?.state || "UNKNOWN",
      notification_permission:permission,
      trigger_count:0,
      latched:false,
      last_eval_at:null,
      last_eval_result:"ARMED_WAITING",
      last_condition_detail:current.details || [],
    };
    workspaceState.alerts.rows.unshift(row);
    persistAlertRows();
    renderAlertRows();
    void syncManualAlertServer(row, "UPSERT");
    $("customPlanValidationStatus").textContent = "ARMED · CUSTOM PLAN";
    workspaceState.alerts.validatedCustomPlan = null;
    $("armCustomPlanBtn").disabled = true;
    void evaluateAlertEngine();
  } catch (err) {
    $("customPlanValidationStatus").textContent = "ARM REJECTED · " + String(err?.message || err);
    $("armCustomPlanBtn").disabled = workspaceState.alerts.validatedCustomPlan == null;
  }
}

async function cancelAlert(id) {
  const row = workspaceState.alerts.rows.find(item => item.id === id);
  if (!row || row.status !== "ARMED") return;

  row.status = "CANCELLED";
  row.cancelled_at = new Date().toISOString();
  row.last_eval_result = "CANCELLED";

  const synced = await syncManualAlertServer(row, "CANCEL");
  if (!synced) {
    row.status = "ARMED";
    row.cancelled_at = null;
    row.last_eval_result = "CANCEL_SYNC_FAILED";
  }

  persistAlertRows();
  renderAlertRows();
}

async function deleteAlert(id) {
  const row = workspaceState.alerts.rows.find(item => item.id === id);
  if (!row || row.status === "ARMED") return;
  const synced = await syncManualAlertServer(row, "DELETE");
  if (!synced) {
    persistAlertRows();
    renderAlertRows();
    return;
  }
  workspaceState.alerts.rows = workspaceState.alerts.rows.filter(item => item.id !== id);
  persistAlertRows();
  renderAlertRows();
}

function renderWorkspace(payload, source) {
  workspaceState.symbol = payload.symbol;
  workspaceState.source = source || "SEARCH";
  workspaceState.detailForCopy = payload;
  workspaceState.detailCopyVersion = workspaceState.requestVersion;
  $("copyCandidateDetailBtn").disabled = !candidateWorkspaceCopyText(payload);
  $("candidateDetailCopyStatus").textContent = "OBSERVATIONAL ONLY";
  $("candidateSearchInput").value = payload.symbol;
  $("workspaceTitle").textContent = payload.symbol + " · Candidate Workspace";
  $("workspaceSubtitle").textContent = "Focused single-symbol presentation workspace · no execution authority";
  $("cwSymbol").textContent = payload.symbol;
  $("cwProvenance").textContent = "source=" + workspaceState.source + " · presentation provenance only";
  $("cwSource").textContent = "source " + workspaceState.source;
  const sourceFresh = workspaceSourcesFresh(payload);
  $("cwValidation").textContent = payload?.symbol_status?.supported
    ? (sourceFresh ? "BINANCE SPOT USDT · VALID" : "BINANCE SPOT USDT · VALID · SOURCE STALE")
    : "FAIL CLOSED";
  $("cwBsCandidate").textContent = payload?.bs?.current_candidate ? "YES" : "NO";
  $("cwCurrentPlan").textContent = sourceFresh ? (payload?.bs?.current_plan || "NONE") : "SOURCE STALE";
  $("openCandidateDetailBtn").disabled = false;
  renderMarketContext(payload);
  workspaceState.manualReviewPayload=payload;
  manualReviewRender(payload);
  renderCandidateDetail(payload);
  configureAlertForm();
  renderAlertRows();
  renderError("");
}

// P4 S2: compact source-backed Sonar milestones. The retained journal is NOT a
// single causal episode; current READY never follows from historical events.
function historyTimeWib(iso) {
  const time = new Date(iso);
  if (!iso || Number.isNaN(time.getTime())) return "WAKTU UNAVAILABLE";
  return new Intl.DateTimeFormat("id-ID", {timeZone:"Asia/Jakarta", day:"2-digit",
    month:"short", year:"numeric", hour:"2-digit", minute:"2-digit", second:"2-digit"}).format(time) + " WIB";
}
function milestoneDate(iso) {
  if (!iso || Number.isNaN(Date.parse(iso))) return "WAKTU DATA_UNAVAILABLE";
  return new Intl.DateTimeFormat("id-ID", {
    timeZone:"Asia/Jakarta", day:"2-digit", month:"short",
    hour:"2-digit", minute:"2-digit", hourCycle:"h23"
  }).format(new Date(iso)) + " WIB";
}
function sonarTraderState(raw) {
  const code = String(raw || "").trim().toUpperCase();
  const text = {
    DIRECT_ENTRY:"indikasi entry langsung (historis)",
    BREAKOUT_CONFIRMATION:"indikasi konfirmasi breakout",
    SECOND_LEG_ARMED:"indikasi gelombang lanjutan",
    WAIT_RECLAIM:"menunggu reclaim",
    WAIT_RETEST:"menunggu retest",
    WAIT_PULLBACK:"menunggu pullback",
    REACCEL_WATCH:"memantau akselerasi ulang",
    INVALID:"setup tidak valid",
    CHASE:"harga terlalu jauh untuk dikejar",
    WAIT:"menunggu konfirmasi",
  };
  return text[code] || (code ? "status " + code.replaceAll("_", " ").toLowerCase() : "status tidak tersedia");
}
function historyMilestoneLabel(row) {
  const source = String(row?.source || "");
  const event = String(row?.event || "").toUpperCase();
  if (source === "SONAR_DECISION" || source === "SONAR_QUALIFICATION") {
    const value = row.to || row.event;
    return "Sonar: " + sonarTraderState(value);
  }
  if (source === "CANONICAL_PLAN") return event.includes("READY_EMITTED")
    ? "Rencana trading READY historis tercatat"
    : event.includes("PENDING") ? "Rencana trading historis masih pending"
    : "Evaluasi rencana trading historis tercatat";
  if (source === "GENERATION") return "Catatan generasi trading historis";
  if (source === "UNIFIED_OPPORTUNITY") return "Kandidat masuk jurnal Unified BS";
  if (source === "FAST_STRENGTH") return event.includes("CLOSED")
    ? "Pemantauan FAST berakhir" : "Pemantauan FAST tercatat";
  return "Catatan historis " + (source || "tidak diketahui");
}
function compactMilestones(packet) {
  // Selected events are an excerpt from the *current bounded retained page*,
  // not a continuous episode and never "the first detection ever".
  const rows = (Array.isArray(packet?.events) ? packet.events : []).filter(row =>
    row?.observed_at && Number.isFinite(Date.parse(row.observed_at)));
  const score = row => {
    const source = String(row.source || "");
    const event = String(row.event || "").toUpperCase();
    const to = String(row.to || "").toUpperCase();
    if (source === "SONAR_DECISION" && event === "ENTRY_DECISION_CHANGED") {
      if (to === "DIRECT_ENTRY") return 120;
      if (to === "BREAKOUT_CONFIRMATION" || to === "SECOND_LEG_ARMED") return 110;
      if (row.from !== row.to) return 85;
      return 20;
    }
    if (source === "SONAR_QUALIFICATION" && row.from !== row.to)
      return ["BREAKOUT_CONFIRMATION","SECOND_LEG_ARMED"].includes(to) ? 100 : 72;
    if (source === "FAST_STRENGTH" && event.includes("OPENED")) return 80;
    if (source === "CANONICAL_PLAN" && event === "CANONICAL_READY_EMITTED"
        && ["opportunity_id","generation_id","signal_id","plan_hash"].every(k => row[k]))
      return 95; // historical plan only
    if (source === "CANONICAL_PLAN" && event.includes("PENDING")) return 40;
    if (source === "GENERATION") return 35;
    if (source === "UNIFIED_OPPORTUNITY") return 30;
    return 10;
  };
  // One salient event per source where possible; allow a second Sonar
  // transition to surface DIRECT_ENTRY → WAIT_RETEST after the first entry.
  const ranked = rows.map((row, index) => ({row,index,score:score(row)}))
    .sort((a,b) => b.score-a.score ||
      Date.parse(b.row.observed_at)-Date.parse(a.row.observed_at) || a.index-b.index);
  const selected=[],sources=new Set();
  const add = x => {
    if (!x || selected.some(y => y.index===x.index) || selected.length>=3) return;
    selected.push(x);sources.add(x.row.source);
  };
  add(ranked[0]);
  // Preserve latest Sonar decision even when unchanged (STRK WAIT_RECLAIM),
  // and its later WAIT_RETEST after an older actionable shadow (CHIP).
  const latestSonar=ranked.filter(x=>x.row.source==="SONAR_DECISION")
    .sort((a,b)=>Date.parse(b.row.observed_at)-Date.parse(a.row.observed_at))[0];
  add(latestSonar);
  add(ranked.find(x=>x.row.source==="FAST_STRENGTH"
    && String(x.row.event || "").includes("OPENED")));
  ranked.filter(x => !sources.has(x.row.source) && x.score>=35).forEach(add);
  ranked.forEach(add);
  const picked=selected.map(({row})=>({
    observed_at:row.observed_at,
    label:historyMilestoneLabel(row),
    source:row.source,
    event:row.event,
    from:row.from,
    to:row.to,
    state:row.to || row.event,
    kind:"event",
    price:row.price_source==="VERIFIED_HISTORICAL_PRICE" && Number(row.historical_detection_price)>0
      ? Number(row.historical_detection_price):null,
    source_identity:row.fast_episode_id || row.sonar_decision_id ||
      (row.opportunity_id && row.generation_id
        ? row.opportunity_id+" / "+row.generation_id : row.opportunity_id || null)
  }));
  // These ordinals describe chronology ONLY, not STEP 1/2/3, READY or PAPER.
  return picked.sort((a,b)=>Date.parse(a.observed_at)-Date.parse(b.observed_at)).slice(0,3);
}
function compactConclusion(packet, items) {
  const sonar = items.find(r=>r.source==="SONAR_DECISION" && r.kind==="event");
  if (sonar) {
    return "Catatan Sonar yang diperiksa menunjukkan " + sonarTraderState(sonar.state)
      + "; kelayakan entry pada kondisi sekarang belum diverifikasi.";
  }
  if (items.length) return "Coin ini memiliki catatan dalam jurnal historis; tidak tersedia bukti cukup untuk menyimpulkan entry saat ini.";
  return packet.history_status === "EVIDENCE_UNAVAILABLE"
    ? "Belum ada bukti histori pada jurnal yang diperiksa; kelayakan entry tidak dapat disimpulkan."
    : "Histori belum dapat diverifikasi; tidak ada keputusan entry yang dihasilkan.";
}
function renderCompactHistory(packet) {
  const el = $("candidateHistoryMilestones");
  const entries = compactMilestones(packet);
  el.replaceChildren(...entries.map(row => {
    const li=document.createElement("li"),date=document.createElement("time"),
      group=document.createElement("div"),label=document.createElement("strong"),
      proof=document.createElement("small");
    date.dateTime=row.observed_at;
    date.textContent=milestoneDate(row.observed_at);
    label.textContent=row.label;
    proof.textContent=String(row.source || "DATA_UNAVAILABLE").replaceAll("_"," ")
      +(row.from || row.to ? " · "+String(row.from || "—")+" → "+String(row.to || "—") : "")
      +" · "+(row.price!=null ? "T0: "+fmtPrice(row.price) : "HARGA T0 DATA_UNAVAILABLE")
      +" · LINTAS SUMBER UNLINKED";
    group.className="candidate-history-event-copy";
    group.append(label,proof);
    li.append(date,group);
    li.title="Urutan EVENT, bukan STEP trading; source ID: "+
      (row.source_identity || "DATA_UNAVAILABLE");
    return li;
  }));
  if (!entries.length) el.textContent = "Belum ada milestone historis yang dapat dibuktikan.";
  $("candidateHistoryConclusion").textContent = compactConclusion(packet, entries);
}
function renderCrossDayHistory(packet) {
  const el = $("candidateCrossDayTimeline");
  const hint = $("candidateCrossDayHint");
  el.replaceChildren();
  if (packet?.historical_timeline_authority !== "OBSERVATION_ONLY"
      || packet?.historical_timeline_scope !== "SOURCE_EVENT_EXCERPT_LAST_5_WIB_DAYS"
      || !Array.isArray(packet?.historical_timeline)) {
    hint.textContent = "TIMELINE_UNAVAILABLE · data lintas hari belum terverifikasi.";
    return;
  }
  const rows = packet.historical_timeline.filter(row =>
    row?.source && row?.observed_at && Number.isFinite(Date.parse(row.observed_at)))
    .slice(0, 15);
  hint.textContent = rows.length
    ? "Cuplikan event dari 5 hari kalender WIB terakhir yang tercatat di jurnal. "
      + "Bukan semua perubahan, bukan prioritas BUY, dan bukan bukti reclaim harga."
    : "Belum ada perubahan status terverifikasi pada jendela jurnal ini.";
  for (const row of rows) {
    const li = document.createElement("li");
    const time = document.createElement("time");
    time.dateTime = row.observed_at;
    time.textContent = historyTimeWib(row.observed_at);
    const name = document.createElement("strong");
    name.textContent = historyMilestoneLabel(row);
    const provenance = document.createElement("small");
    provenance.textContent = String(row.source).replaceAll("_", " ")
      + (row.from || row.to
        ? " · " + String(row.from || "—") + " → " + String(row.to || "—")
        : " · " + String(row.event || "OBSERVED"))
      + " · HISTORIS / " + (row.exact_cross_source_link === true ? "EXACT SOURCE LINK" : "UNLINKED");
    li.append(time, name, provenance);
    el.append(li);
  }
}

function renderHistoryEvent(row) {
  const item=document.createElement("article");
  item.className="candidate-discovery-row";
  item.dataset.observedMs=String(Date.parse(row.observed_at) || 0);
  const metaLine=document.createElement("div");
  metaLine.className="candidate-history-event-meta";
  const ordinal=document.createElement("span");
  ordinal.className="candidate-history-sequence";
  ordinal.textContent="EVENT";
  const time=document.createElement("time");
  time.dateTime=row.observed_at || "";
  time.textContent=historyTimeWib(row.observed_at);
  metaLine.append(ordinal,time);
  const heading=document.createElement("strong");
  heading.textContent=historyMilestoneLabel(row);
  const note=document.createElement("span");
  note.className="candidate-history-state-change";
  note.textContent=(row.from || row.to)
    ? String(row.from || "—")+" → "+String(row.to || "—")
    : String(row.event || "OBSERVED");
  const source=document.createElement("small");
  source.className="candidate-history-source";
  source.textContent="SUMBER "+String(row.source || "DATA_UNAVAILABLE").replaceAll("_"," ")
    +" · HISTORICAL / "+
    (row.exact_cross_source_link===true ? "EXACT SOURCE LINK" : "UNLINKED ACROSS SOURCES");
  const price=document.createElement("p");
  price.className="candidate-history-price";
  price.textContent=row.price_source==="VERIFIED_HISTORICAL_PRICE"
      && Number(row.historical_detection_price)>0
    ? "Harga T0 terverifikasi: "+fmtPrice(row.historical_detection_price)
    : "Harga T0: DATA_UNAVAILABLE (sumber historis belum terverifikasi)";
  const waiting=document.createElement("p");
  waiting.className="candidate-history-why";
  const state=String(row.to || "").toUpperCase();
  waiting.textContent=state.startsWith("WAIT_")
    ? "Kondisi tercatat: "+sonarTraderState(state)+
      " · alasan/blocker rinci: DATA_UNAVAILABLE dalam event ini."
    : row.source==="CANONICAL_PLAN" && String(row.event || "").includes("PENDING")
      ? "Rencana historis PENDING · bukan canonical READY."
      : "Event observasional · tidak menetapkan status READY saat ini.";
  const technical=document.createElement("details");
  technical.className="candidate-history-technical";
  const summary=document.createElement("summary");
  summary.textContent="Detail teknis & identitas sumber";
  const ids=["fast_episode_id","sonar_decision_id","opportunity_id",
    "generation_id","signal_id","plan_hash"];
  const list=document.createElement("dl");
  const facts=[
    ["Sumber",row.source || "—"],
    ["Timestamp UTC",row.observed_at || "—"],
    ["Perubahan status",note.textContent],
    ["Source linkage",row.exact_cross_source_link===true
      ? "EXACT LINK · source-provided" : "UNLINKED ACROSS SOURCES"],
    ["Harga provenance",row.price_source || "HISTORICAL_PRICE_UNAVAILABLE"],
    ["Otoritas",row.authority || "OBSERVATION_ONLY"],
    ...ids.filter(id=>row[id]).map(id=>[id,String(row[id])])
  ];
  for(const [key,value] of facts){
    const dt=document.createElement("dt"),dd=document.createElement("dd");
    dt.textContent=key;dd.textContent=value;list.append(dt,dd);
  }
  technical.append(summary,list);
  item.append(metaLine,heading,note,source,price,waiting,technical);
  return item;
}
function orderVisibleHistoricalEvents(){
  const root=$("candidateHistoryRows");
  const sorted=[...root.children].filter(node=>node.classList.contains("candidate-discovery-row"))
    .sort((a,b)=>Number(a.dataset.observedMs)-Number(b.dataset.observedMs));
  if(!sorted.length)return;
  root.replaceChildren(...sorted);
  sorted.forEach((node,i)=>{
    const ordinal=node.querySelector(".candidate-history-sequence");
    if(ordinal)ordinal.textContent="EVENT "+(i+1);
  });
}

function resetDiscoveryHistory(symbol=null, currentCandidate=null, reconciliationAt=null) {
  workspaceState.historyPage = {symbol, requestVersion:workspaceState.requestVersion, offset:0, limit:40};
  $("candidateHistoryRows").textContent = symbol ? "Membaca jurnal deteksi yang tersedia…" : "Cari symbol untuk histori.";
  $("candidateHistoryMilestones").textContent = symbol ? "Mencari milestone yang terbukti…" : "Cari coin untuk melihat histori.";
  $("candidateCrossDayTimeline").textContent = symbol ? "Memuat status lintas hari…" : "Cari coin untuk melihat perkembangan status.";
  $("candidateCrossDayHint").textContent = "Cuplikan historis saja; bukan sinyal BUY.";
  $("candidateHistoryConclusion").textContent = symbol ? "Menunggu data jurnal yang terverifikasi." : "Pilih coin untuk melihat catatan yang dapat dibuktikan.";
  $("candidateHistorySummary").textContent = symbol
    ? symbol + " · " + (currentCandidate === true ? "CURRENT RECONCILIATION (SNAPSHOT)"
      : currentCandidate === false ? "HISTORICAL / NOT CURRENT BS"
      : "CURRENT MEMBERSHIP UNVERIFIED")
      + (reconciliationAt ? " · as-of " + historyTimeWib(reconciliationAt) : " · AS-OF UNAVAILABLE")
    : "History not loaded";
  $("candidateHistoryModalTitle").textContent = "Detail Riwayat Sonar" + (symbol ? " · " + symbol : "");
  $("candidateHistoryCoverage").textContent = "";
  $("candidateHistoryMoreBtn").hidden = true;
  $("candidateHistoryDetailBtn").disabled = !symbol;
  $("reviewCandidateManualBtn").disabled = !symbol;
  $("candidateHistorySource").value = "ALL";
  $("candidateHistoryDay").value = "";
  closeWorkspaceModal("candidateHistoryModal");
}

async function loadDiscoveryHistory({append=false}={}) {
  const spec = workspaceState.historyPage;
  const symbol = spec?.symbol;
  if (!symbol || spec.requestVersion !== workspaceState.requestVersion) return;
  const offset = append ? spec.offset + spec.limit : 0;
  const source = $("candidateHistorySource").value;
  const day = $("candidateHistoryDay").value;
  if (!append) $("candidateHistoryRows").textContent = "Memuat event historis…";
  $("candidateHistoryMoreBtn").disabled = true;
  try {
    const args = new URLSearchParams({offset:String(offset), limit:String(spec.limit), source});
    if (day) args.set("day", day);
    const response = await fetch("/api/v2/candidate-workspace/" + encodeURIComponent(symbol)
      + "/history?" + args, {cache:"no-store"});
    const packet = await response.json();
    if (workspaceState.requestVersion !== spec.requestVersion || workspaceState.historyPage.symbol !== symbol
        || $("candidateHistorySource").value !== source
        || $("candidateHistoryDay").value !== day) return;
    if (!response.ok || packet.symbol !== symbol || packet.read_only !== true
        || packet.execution_effect !== "NONE" || packet.current_ready_authority !== "NONE"
        || packet.historical_price_status !== "HISTORICAL_PRICE_UNAVAILABLE")
      throw new Error("HISTORY_NOT_VERIFIED");
    const elements = (packet.events || []).map(renderHistoryEvent);
    if (!append) $("candidateHistoryRows").replaceChildren(...elements);
    else $("candidateHistoryRows").append(...elements);
    orderVisibleHistoricalEvents(); // oldest → latest across ALL loaded bounded pages
    if (!elements.length && !append) $("candidateHistoryRows").textContent = "EVIDENCE_UNAVAILABLE pada sumber/filter ini.";
    workspaceState.historyPage = {...spec, offset};
    $("candidateHistoryMoreBtn").hidden = !packet.has_more;
    $("candidateHistoryMoreBtn").disabled = false;
    const available = (packet.coverage || []).filter(x => x.events_for_symbol_in_inspected_bytes > 0);
    const partial = (packet.coverage || []).some(x => x.scan_truncated_or_limited);
    const first = available.map(x => x.oldest_observed_at_in_inspected_bytes).filter(Boolean).sort()[0];
    $("candidateHistoryCoverage").textContent = packet.history_status + " · "
      + String(packet.total_retained_in_projection) + " retained projected events · "
      + (day ? "Tanggal WIB " + day + " · " : "Semua tanggal · ")
      + (first ? "Terawal dalam sumber yang diperiksa: " + historyTimeWib(first) : "Belum ada rekaman")
      + (partial ? " · PARTIAL/TRUNCATED: lebih lama mungkin tidak tercakup" : " · retained sources only")
      + " · EVENT diurutkan lama→baru hanya untuk halaman yang telah dimuat"
      + " · Tanpa join Sonar→Generation berbasis simbol; HARGA T0 DATA_UNAVAILABLE.";
    // The 3-line main summary is always ALL-source projection, not a filtered
    // or paginated excerpt chosen in the Details modal.
    if (!append && source === "ALL") renderCompactHistory(packet);
    if (!append && source === "ALL") renderCrossDayHistory(packet);
  } catch (_) {
    if (workspaceState.requestVersion !== spec.requestVersion) return;
    if (!append) $("candidateHistoryRows").textContent = "HISTORY_NOT_VERIFIED / sumber tidak tersedia.";
    $("candidateHistoryCoverage").textContent = "Histori belum dapat dibuktikan, jangan infer READY atau harga lama.";
    $("candidateHistoryMoreBtn").hidden = true;
    if (!append && source === "ALL") {
      $("candidateHistoryMilestones").textContent = "Histori belum dapat diverifikasi.";
      $("candidateHistoryConclusion").textContent = "Data jurnal belum terverifikasi; tidak ada keputusan entry yang dihasilkan.";
      $("candidateCrossDayTimeline").textContent = "TIMELINE_UNAVAILABLE";
      $("candidateCrossDayHint").textContent = "Sumber tidak terverifikasi; tidak ada keputusan entry.";
    }
  }
}

function workspaceSelectionIdentityMatches(payload, expected, nowMs=Date.now(), requireExact=false) {
  // Symbol-only manual/discovery browsing is observational. READY/PAPER and
  // explicit Board tuple claims must never accept a partial identity.
  const keys = ["opportunity_id","generation_id","signal_id","plan_hash"];
  const hasExpectation = Boolean(expected && keys.some(key => expected[key]));
  if (requireExact && !hasExpectation) return false;
  if (!hasExpectation) return true;
  if (!keys.every(key => String(expected[key] || "").trim())) return false;
  if (!workspaceSourcesFresh(payload, nowMs)) return false;
  const current = payload?.candidate_detail?.identity || {};
  if (String(current.symbol || "").toUpperCase() !== String(payload?.symbol || "").toUpperCase()) return false;
  for (const key of keys) {
    if (String(current[key] || "") !== String(expected[key])) return false;
  }
  // target geometry is an independent PAPER plan source. The deep-detail
  // top-level identity can prefer a same-symbol Rotation candidate. Do not
  // render a different generation's SL/TP simply because that mixed identity
  // matched the Board link.
  const targets = payload?.candidate_detail?.extended_targets || {};
  if (targets.available === true) {
    if (!workspacePlanGeometryVerified(payload, nowMs)) return false;
    const plan = targets.plan_identity || {};
    for (const key of keys) {
      if (expected[key] && String(expected[key]) !== String(plan[key])) return false;
    }
  }
  return true;
}

async function loadWorkspaceSymbol(symbol, source="SEARCH", {updateUrl=true, expectedIdentity=null, requireExactIdentity=false}={}) {
  const normalized = normalizeCandidateSymbol(symbol);
  if (!normalized) {
    renderError("INVALID SYMBOL · gunakan format seperti MOVR atau MOVRUSDT.");
    return;
  }

  const requestVersion = ++workspaceState.requestVersion;
  workspaceState.detailForCopy = null;
  workspaceState.detailCopyVersion = -1;
  manualReviewReset();
  $("copyCandidateDetailBtn").disabled = true;
  $("openCandidateDetailBtn").disabled = true;
  $("candidateDetailCopyStatus").textContent = "VALIDATING";
  closeWorkspaceModal("candidateDetailModal");
  resetDiscoveryHistory();
  $("workspaceDetail").textContent = "Validating current source…";
  renderError("");
  $("cwValidation").textContent = "VALIDATING…";
  if (updateUrl) {
    const params = new URLSearchParams({symbol: normalized, source});
    if (requireExactIdentity) params.set("require_exact_identity", "1");
    for (const key of ["opportunity_id","generation_id","signal_id","plan_hash"]) {
      if (expectedIdentity?.[key]) params.set(key, String(expectedIdentity[key]));
    }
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
      $("openCandidateDetailBtn").disabled = true;
      workspaceState.symbol = normalized;
      $("armAlertBtn").disabled = true;
      resetAllCharts("Charts blocked · invalid/unsupported symbol.");
      return;
    }
    if (!workspaceSelectionIdentityMatches(payload, expectedIdentity, Date.now(), requireExactIdentity)) {
      // No stale plan numbers, alert CTA or chart context associated with the
      // original Board selection. A fresh manual search clears this identity.
      workspaceState.symbol = normalized;
      workspaceState.source = source;
      $("candidateSearchInput").value = normalized;
      $("workspaceTitle").textContent = normalized + " · Candidate Workspace";
      $("workspaceSubtitle").textContent = "Selected opportunity/generation is stale or does not match current BS.";
      $("cwSymbol").textContent = normalized;
      $("cwProvenance").textContent = "SELECTION STALE · EXACT IDENTITY MISMATCH";
      $("cwSource").textContent = "source " + source;
      $("cwValidation").textContent = "SELECTION STALE · FAIL CLOSED";
      $("cwBsCandidate").textContent = "—";
      $("cwCurrentPlan").textContent = "NOT VERIFIED";
      $("openCandidateDetailBtn").disabled = true;
      $("armAlertBtn").disabled = true;
      $("workspaceDetail").textContent = "Current BS identity or freshness does not verify the selected plan; search again for current evidence.";
      resetAllCharts("Charts blocked · selected generation changed.");
      renderError("SELECTED BS PLAN STALE · identity mismatch or old/missing BS snapshot. Search again for current data.");
      return;
    }
    renderWorkspace(payload, source);
    resetDiscoveryHistory(normalized, payload?.bs?.current_reconciliation_member, payload?.bs?.current_reconciliation_evaluated_at);
    void loadDiscoveryHistory();
    loadAllCharts(payload.symbol, requestVersion);
  } catch (err) {
    if (requestVersion !== workspaceState.requestVersion) return;
    renderError("CANDIDATE WORKSPACE UNAVAILABLE · fail closed.");
    $("cwValidation").textContent = "UNAVAILABLE";
    $("openCandidateDetailBtn").disabled = true;
    workspaceState.symbol = normalized;
    $("armAlertBtn").disabled = true;
    resetAllCharts("Charts unavailable · workspace fail closed.");
  }
}

$("candidateManualRefreshBtn").addEventListener("click",()=>{
  if(workspaceState.symbol)void loadWorkspaceSymbol(workspaceState.symbol,"MANUAL_REVIEW_REFRESH",
    {updateUrl:false});
});
$("candidateManualDetailBtn").addEventListener("click",()=>{
  if(!$("candidateManualDetailBtn").disabled &&
     !$("openCandidateDetailBtn").disabled) $("openCandidateDetailBtn").click();
});
$("candidateHistorySource").addEventListener("change", () => void loadDiscoveryHistory());
$("candidateHistoryDay").addEventListener("change", () => void loadDiscoveryHistory());
$("candidateHistoryDetailBtn").addEventListener("click", () => {
  if (!$("candidateHistoryDetailBtn").disabled) {
    historyModalReturnFocus = document.activeElement;
    openWorkspaceModal("candidateHistoryModal", '[data-modal-close="candidateHistoryModal"]');
  }
});
$("candidateHistoryMoreBtn").addEventListener("click", () => void loadDiscoveryHistory({append:true}));
$("reviewCandidateManualBtn").addEventListener("click", async () => {
  const symbol = workspaceState.symbol;
  if (!symbol) return;
  // Revalidate current details, never open an old plan from historical events.
  await loadWorkspaceSymbol(symbol, "MANUAL_REANALYSIS", {updateUrl:false});
  if (workspaceState.symbol === symbol && !$("openCandidateDetailBtn").disabled)
    $("openCandidateDetailBtn").click();
});

$("candidateSearchForm").addEventListener("submit", (event) => {
  event.preventDefault();
  const value = $("candidateSearchInput").value;
  void loadWorkspaceSymbol(value, "SEARCH", {updateUrl:true});
});


$("customPlanInput").addEventListener("input", () => invalidateCustomPlanImport("INPUT CHANGED · REVALIDATE"));
$("validateCustomPlanBtn").addEventListener("click", validateCustomPlanImport);
$("armCustomPlanBtn").addEventListener("click", () => void armValidatedCustomPlan());

$("alertForm").addEventListener("submit", event => void armAlertFromForm(event));
$("alertType").addEventListener("change", configureAlertForm);
$("alertCondition").addEventListener("change", configureAlertForm);
$("alertValue").addEventListener("input", renderAlertDraftPreview);
$("alertValue2").addEventListener("input", renderAlertDraftPreview);
$("alertExpiry").addEventListener("change", renderAlertDraftPreview);
$("alertRepeat").addEventListener("change", renderAlertDraftPreview);
$("alertRows").addEventListener("click", event => {
  const edit = event.target.closest("[data-alert-edit]");
  if (edit) {
    openEditCustomPlan(edit.dataset.alertEdit);
    return;
  }
  const cancel = event.target.closest("[data-alert-cancel]");
  if (cancel) {
    void cancelAlert(cancel.dataset.alertCancel);
    return;
  }
  const remove = event.target.closest("[data-alert-delete]");
  if (remove) deleteAlert(remove.dataset.alertDelete);
});

$("applyEditCustomJsonBtn").addEventListener("click", applyEditCustomPlanJson);
$("saveEditCustomPlanBtn").addEventListener("click", () => void saveEditedCustomPlan());
$("editCustomPlanJson").addEventListener("input", () => {
  $("editCustomPlanStatus").textContent = "JSON CHANGED · APPLY JSON BEFORE SAVE";
});

document.querySelectorAll("[data-modal-close]").forEach(button => {
  button.addEventListener("click", () => closeWorkspaceModal(button.dataset.modalClose));
});

$("openCandidateDetailBtn").addEventListener("click", () => {
  if ($("openCandidateDetailBtn").disabled) return;
  openWorkspaceModal("candidateDetailModal", ".workspace-modal-head [data-modal-close]");
});
$("copyCandidateDetailBtn").addEventListener("click", () => {
  void copyCandidateWorkspaceDetail();
});

$("openAlertModalBtn").addEventListener("click", () => {
  selectAlertTab(workspaceState.alerts.rows.length ? "saved" : "create");
  openWorkspaceModal("alertModal", "[data-alert-tab].is-active");
  void rehydrateActiveAlertsFromServer({syncLocal:true});
});

document.querySelectorAll("[data-alert-tab]").forEach(button => {
  button.addEventListener("click", () => selectAlertTab(button.dataset.alertTab));
});

enhanceUiSelects();

loadAlertRows();
markExpiredAlerts();
persistAlertRows();
configureAlertForm();
renderAlertRows();
scheduleAlertPolling();
scheduleAlertServerRehydrate();
void (async () => {
  await rehydrateActiveAlertsFromServer({syncLocal:true});
  await evaluateAlertEngine();
})();

const initialParams = new URLSearchParams(window.location.search);
const initialSymbol = initialParams.get("symbol");
const initialSource = initialParams.get("source") || "SEARCH";
if (initialSymbol) {
  const expectedIdentity = {};
  for (const key of ["opportunity_id","generation_id","signal_id","plan_hash"]) {
    const value = initialParams.get(key);
    if (value) expectedIdentity[key] = value;
  }
  const requireExactIdentity = initialParams.get("require_exact_identity") === "1";
  void loadWorkspaceSymbol(initialSymbol, initialSource, {updateUrl:true, expectedIdentity, requireExactIdentity});
} else {
  $("candidateSearchInput").focus();
}

document.querySelectorAll("[data-chart-tf-trigger]").forEach(trigger => {
  trigger.addEventListener("click", event => {
    event.stopPropagation();
    const slot = trigger.dataset.chartTfTrigger;
    const menu = document.querySelector('[data-chart-tf-menu="' + slot + '"]');
    if (!menu) return;
    const open = menu.hidden;
    closeChartTfMenus(slot);
    menu.hidden = !open;
    trigger.setAttribute("aria-expanded", open ? "true" : "false");
    trigger.closest(".chart-tf-control")?.classList.toggle("is-open", open);
  });
});

document.querySelectorAll("[data-chart-interval-option]").forEach(option => {
  option.addEventListener("click", () => {
    const slot = option.dataset.chartIntervalOption;
    const interval = String(option.dataset.value || "");
    setChartInterval(slot, interval);
    closeChartTfMenus();
  });
});

CHART_SLOTS.forEach(slot => syncChartTfControl(slot, workspaceState.charts[slot].interval));

document.querySelectorAll("[data-chart-refresh]").forEach(button => {
  button.addEventListener("click", () => {
    const slot = button.dataset.chartRefresh;
    if (!workspaceState.symbol || !workspaceState.charts[slot]) return;
    void loadChart(slot, workspaceState.symbol, workspaceState.requestVersion);
  });
});

// Lightweight Charts autoSize uses ResizeObserver; no redraw-on-resize is needed.
