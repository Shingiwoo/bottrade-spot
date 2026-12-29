const state = { payload: null, scope: "ALL", type: "ALL" };

const fmt = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 });

function esc(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;").replaceAll("'", "&#039;");
}
function compactUsd(value) {
  const n = Number(value); if (!Number.isFinite(n)) return "—";
  const a = Math.abs(n);
  if (a >= 1e9) return "$" + fmt.format(n / 1e9) + "B";
  if (a >= 1e6) return "$" + fmt.format(n / 1e6) + "M";
  if (a >= 1e3) return "$" + fmt.format(n / 1e3) + "K";
  return "$" + fmt.format(n);
}
function pct(value) {
  const n = Number(value); if (!Number.isFinite(n)) return "—";
  return (n >= 0 ? "+" : "") + fmt.format(n) + "%";
}
function ageLabel(value) {
  if (!value) return "—"; const t = Date.parse(value); if (!Number.isFinite(t)) return "—";
  const sec = Math.max(0, Math.floor((Date.now() - t) / 1000));
  if (sec < 60) return sec + "s"; if (sec < 3600) return Math.floor(sec / 60) + "m";
  if (sec < 86400) return Math.floor(sec / 3600) + "h"; return Math.floor(sec / 86400) + "d";
}
function ageSeconds(value) {
  if (!value) return null; const t = Date.parse(value); if (!Number.isFinite(t)) return null;
  return Math.max(0, Math.floor((Date.now() - t) / 1000));
}
function ageSecondsLabel(value) {
  const sec = ageSeconds(value); return sec === null ? "—" : sec + " dtk";
}
function fetchDelayLabel(row) {
  const observed = Date.parse(row?.observed_at || ""), fetched = Date.parse(row?.fetched_at || "");
  if (!Number.isFinite(observed) || !Number.isFinite(fetched)) return "";
  const sec = Math.max(0, Math.round((fetched - observed) / 1000));
  return "jeda " + sec + " dtk";
}
function timeLabel(value) {
  if (!value) return "—"; const d = new Date(value); if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleTimeString("id-ID", { hour:"2-digit", minute:"2-digit", second:"2-digit" });
}
function eventLabel(type) {
  const map = {
    MICRO_ACCELERATION:"MICRO ACCEL", PUMP:"PUMP", DUMP:"DUMP", WHALE_BUY_ACTIVITY:"WHALE BUY", WHALE_SELL_ACTIVITY:"WHALE SELL",
    SHORT_LIQUIDATION:"SHORT LIQ", LONG_LIQUIDATION:"LONG LIQ",
    SMART_MONEY_ONCHAIN:"SMART MONEY", BUY_WALL:"BUY WALL", SELL_WALL:"SELL WALL"
  };
  return map[type] || type || "—";
}
function directionClass(direction) {
  if (direction === "UP") return "v2-event-up";
  if (direction === "DOWN") return "v2-event-down";
  return "v2-event-mixed";
}
function leadLabel(value) {
  const n = Number(value); if (!Number.isFinite(n)) return '<span class="muted">no match</span>';
  const a = Math.abs(n);
  const display = a >= 3600 ? fmt.format(a / 3600) + "h" : a >= 60 ? fmt.format(a / 60) + "m" : fmt.format(a) + "s";
  if (n > 0) return '<span class="v2-lead">EXT +' + display + '</span>';
  if (n < 0) return '<span class="v2-lag">INT +' + display + '</span>';
  return '<span class="muted">same time</span>';
}
function moverNotes(mover) {
  if (!mover || !Array.isArray(mover.notes) || !mover.notes.length) return [];
  return mover.notes.filter(function(note){ return String(note || "").trim().length > 0; });
}
function moverCell(mover) {
  const notes = moverNotes(mover);
  if (!notes.length) {
    if (!mover) return '<span class="muted">—</span>';
    return '<span class="muted">luar Top 20</span>';
  }
  const positive = notes.some(function(note){ return /Gainer/i.test(note); });
  return '<span class="' + (positive ? 'v2-event-up' : 'v2-event-mixed') + '">' +
    notes.map(esc).join('<br>') + '</span>';
}
function relevant(row) {
  if (state.scope === "ALL") return true;
  const key = state.scope === "BS" ? "bs_relevance" : "bf_relevance";
  return ["HIGH","MEDIUM"].includes(String((row || {})[key] || "").toUpperCase());
}
function renderKpis(source) {
  const c = source.counts || {};
  document.getElementById("feedKpi").textContent = String(c.sources_fresh ?? 0) + "/" + String(c.sources_total ?? 0);
  document.getElementById("feedMeta").textContent = c.sources_no_messages ? String(c.sources_no_messages) + " source tanpa message" : "semua source ada event";
  document.getElementById("eventKpi").textContent = c.events_15m ?? 0;
  document.getElementById("coinKpi").textContent = c.symbols_15m ?? 0;
  document.getElementById("matchKpi").textContent = c.internal_matched ?? 0;
  document.getElementById("leadKpi").textContent = c.external_led_internal ?? 0;
}
function renderRadar(source) {
  const root = document.getElementById("radarGrid");
  const rows = (source.symbol_rollup || []).filter(relevant).filter(function(row){ return Number(row.events_15m || 0) > 0; }).slice(0,12);
  if (!rows.length) { root.innerHTML = '<div class="v2-empty">Belum ada event 15M untuk filter ini.</div>'; return; }
  root.innerHTML = rows.map(function(row){
    const cls = row.latest_direction === "UP" ? "v2-event-up" : row.latest_direction === "DOWN" ? "v2-event-down" : "v2-event-mixed";
    const sources = (row.source_keys_15m || []).join(" · ") || row.latest_source || "—";
    const microBits = [];
    if (row.latest_dominant_side) microBits.push(String(row.latest_dominant_side).replace(/S$/, "") + " " + fmt.format(Number(row.latest_dominant_pct)) + "%");
    if (Number.isFinite(Number(row.latest_alerts_this_hour))) microBits.push("alert " + row.latest_alerts_this_hour + "/h");
    const microLine = microBits.length
      ? '<div class="v2-radar-line"><span>Micro</span><strong>' + esc(microBits.join(" · ")) + '</strong></div>'
      : '';
    return '<article class="v2-radar-card">' +
      '<div class="v2-radar-top"><span class="v2-radar-symbol">' + esc(String(row.symbol || "").replace(/USDT$/, "")) +
      '</span><span class="v2-radar-event ' + cls + '">' + esc(eventLabel(row.latest_event_type)) + '</span></div>' +
      '<div class="v2-radar-line"><span>15M <strong>' + esc(row.events_15m ?? 0) + '</strong></span>' +
      '<span>Source <strong>' + esc(row.source_count_15m ?? 0) + '</strong></span>' +
      '<span>Umur <strong>' + esc(ageSecondsLabel(row.latest_observed_at)) + '</strong></span></div>' +
      '<div class="v2-radar-line"><span>Internal</span><strong>' + (row.internal_match ? "MATCH" : "—") +
      '</strong><span>' + leadLabel(row.external_lead_seconds_latest) + '</span></div>' +
      (function(){
        const notes = moverNotes(row.market_mover);
        return notes.length
          ? '<div class="v2-radar-line"><span>Mover</span><strong>' + esc(notes[0]) + '</strong></div>'
          : '';
      })() +
      microLine +
      '<div class="v2-radar-sources" title="' + esc(sources) + '">' + esc(sources) + '</div></article>';
  }).join("");
}
function renderSources(source) {
  const root = document.getElementById("sourceGrid"), rows = source.source_health || [];
  if (!rows.length) { root.innerHTML = '<div class="v2-empty">Source health belum tersedia.</div>'; return; }
  root.innerHTML = rows.map(function(row){
    let cls = "fresh"; if (row.status === "ERROR") cls = "error"; else if (row.status !== "FRESH") cls = "empty";
    const recovery = row.recovered_after_retry
      ? "recovered after " + String(row.fetch_attempts || 2) + " attempts" +
        (row.last_fetch_error ? " · " + row.last_fetch_error : "")
      : "";
    const healthDetail = row.error || recovery || "fetch ok";
    const attemptNote = row.recovered_after_retry ? " · retry x" + esc(row.fetch_attempts || 2) : "";
    return '<article class="v2-source-card" title="' + esc(healthDetail) + '"><div class="v2-source-head"><span class="v2-source-name" title="' +
      esc(row.source_name) + '">' + esc(row.source_name) + '</span><span class="v2-status ' + cls + '" title="' + esc(healthDetail) + '">' +
      esc(row.status) + '</span></div><small>' + esc(row.family) + ' · ' + esc(row.parsed_event_count ?? 0) +
      ' event' + attemptNote + '</small><small>latest ' + esc(ageLabel(row.latest_event_at)) + '</small></article>';
  }).join("");
  document.getElementById("sourceStamp").textContent = "updated " + ageLabel(source.evaluated_at) + " ago";
}
function renderEvents(source) {
  const body = document.getElementById("eventRows");
  let rows = (source.events || []).filter(relevant);
  if (state.type !== "ALL") rows = rows.filter(function(row){ return row.event_type === state.type; });
  rows = rows.slice(0,80);
  if (!rows.length) { body.innerHTML = '<tr><td colspan="11" class="loading">Tidak ada event untuk filter ini.</td></tr>'; return; }
  body.innerHTML = rows.map(function(row){
    const cls = directionClass(row.direction);
    const internal = row.internal_match ? esc(row.internal_family || "MATCH") + (row.internal_state ? " · " + esc(row.internal_state) : "") : "—";
    const flowBits = [];
    if (row.dominant_side) flowBits.push(String(row.dominant_side).replace(/S$/, "") + " " + fmt.format(Number(row.dominant_pct)) + "%");
    if (Number.isFinite(Number(row.alerts_this_hour))) flowBits.push("alert " + row.alerts_this_hour + "/h");
    const flowMeta = flowBits.length ? '<br><span class="muted">' + esc(flowBits.join(" · ")) + '</span>' : '';
    const flowNotional = row.notional_usdt ?? row.micro_volume_usdt;
    const delay = fetchDelayLabel(row);
    return '<tr><td title="' + esc(row.observed_at) + '">' + esc(timeLabel(row.observed_at)) + '</td>' +
      '<td><strong>' + esc(ageSecondsLabel(row.observed_at)) + '</strong>' +
      (delay ? '<br><span class="muted">' + esc(delay) + '</span>' : '') + '</td>' +
      '<td><strong>' + esc(String(row.symbol || "").replace(/USDT$/, "")) + '</strong></td>' +
      '<td class="' + cls + '">' + esc(eventLabel(row.event_type)) + '</td>' +
      '<td>' + esc(row.source_name) + '<br><span class="muted">' + esc(row.exchange || row.market_type || "—") + '</span>' + flowMeta + '</td>' +
      '<td>' + esc(pct(row.move_pct)) + '</td><td>' + esc(pct(row.oi_change_pct)) + '</td>' +
      '<td>' + esc(compactUsd(flowNotional)) + '</td><td>' + internal + '</td>' +
      '<td>' + moverCell(row.market_mover) + '</td>' +
      '<td>' + leadLabel(row.lead_lag_seconds) + '</td></tr>';
  }).join("");
}
const BREAK_LIMIT = 8;
function breakSymbols(source) {
  const rows = source.events || [];
  const seen = new Set(); const out = [];
  for (const row of rows) {
    if (!moverNotes(row.market_mover).length) continue;
    const sym = String(row.symbol || "").toUpperCase();
    if (!sym || seen.has(sym)) continue;
    seen.add(sym); out.push(sym);
    if (out.length >= BREAK_LIMIT) break;
  }
  return out;
}
function breakChip(row) {
  const tf = String(row.interval || "").toUpperCase();
  if (row.state === "UNAVAILABLE") return '<span class="v2-radar-event v2-event-mixed">' + esc(tf) + ' n/a</span>';
  if (row.state === "INSUFFICIENT_HISTORY") return '<span class="v2-radar-event v2-event-mixed">' + esc(tf) + ' data kurang</span>';
  if (row.breakout) {
    const move = Number.isFinite(Number(row.break_pct)) ? " +" + fmt.format(Number(row.break_pct)) + "%" : "";
    return '<span class="v2-radar-event v2-event-up">' + esc(tf + " BREAK" + move) + '</span>';
  }
  if (row.state === "NO_ACTIVE_RESISTANCE") return '<span class="v2-radar-event v2-event-up">' + esc(tf + " bebas resisten") + '</span>';
  return '<span class="v2-radar-event v2-event-down">' + esc(tf + " ") + '</span>';
}
async function renderBreaks(source) {
  const root = document.getElementById("breakGrid");
  const stamp = document.getElementById("breakStamp");
  const symbols = breakSymbols(source);
  if (!symbols.length) {
    root.innerHTML = '<div class="v2-empty">Belum ada coin mover yang punya event SonarV2.</div>';
    stamp.textContent = "0 coin dipantau";
    return;
  }
  const cards = [];
  for (const sym of symbols) {
    try {
      const res = await fetch("/api/v2/resistance-break/" + encodeURIComponent(sym), { cache: "no-store" });
      if (!res.ok) continue;
      const data = await res.json();
      const chips = (data.intervals || []).filter(function(row){ return row.state !== "BELOW_RESISTANCE"; }).map(breakChip).join(" ");
      const cls = Number(data.broken_count || 0) > 0 ? "v2-event-up" : "v2-event-mixed";
      cards.push('<article class="v2-radar-card">' +
        '<div class="v2-radar-top"><span class="v2-radar-symbol">' + esc(sym.replace(/USDT$/, "")) +
        '</span><span class="v2-radar-event ' + cls + '">' + esc(data.label || "—") + '</span></div>' +
        '<div class="v2-radar-line">' + (chips || '<span class="muted">belum ada break</span>') + '</div>' +
        '<div class="v2-radar-sources">indikator: ' + esc(data.indicator || "—") + '</div></article>');
    } catch (err) { /* fail-open: satu coin gagal tidak menghentikan yang lain */ }
  }
  root.innerHTML = cards.length ? cards.join("") : '<div class="v2-empty">Data resistance break belum tersedia.</div>';
  stamp.textContent = symbols.length + " coin dipantau";
}

function render(payload) {
  state.payload = payload; const source = payload.source || {};
  renderKpis(source); renderRadar(source); renderSources(source); renderEvents(source);
  renderBreaks(source);
  document.getElementById("servedAt").textContent = (payload.ui?.status || "—") + " · age " + Math.round(payload.ui?.source_age_seconds || 0) + "s";
  document.getElementById("refreshStatus").textContent = "Auto 30s · " + (payload.ui?.status || "UNKNOWN") + " · konteks & konfirmasi, bukan pemicu";
}
async function refresh() {
  try {
    const res = await fetch("/api/v2/external-intel", { cache:"no-store" });
    if (!res.ok) throw new Error("HTTP " + res.status);
    render(await res.json());
  } catch (err) {
    document.getElementById("refreshStatus").textContent = "External Intel unavailable · " + err.message;
    document.getElementById("radarGrid").innerHTML = '<div class="v2-empty v2-error">Data External Intel belum tersedia.</div>';
  }
}
document.querySelectorAll("[data-scope]").forEach(function(btn){
  btn.addEventListener("click", function(){
    state.scope = btn.dataset.scope;
    document.querySelectorAll("[data-scope]").forEach(function(x){ x.classList.toggle("active", x === btn); });
    if (state.payload) { renderRadar(state.payload.source || {}); renderEvents(state.payload.source || {}); }
  });
});
document.getElementById("typeFilter").addEventListener("change", function(event){
  state.type = event.target.value; if (state.payload) renderEvents(state.payload.source || {});
});
document.getElementById("refreshBtn").addEventListener("click", refresh);
refresh(); setInterval(refresh, 30000);
