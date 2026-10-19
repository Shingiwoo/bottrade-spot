/* GET-only P8 Quick Radar V2 presentation; NEVER writes canonical state. */
(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const esc = value => String(value ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;")
    .replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
  const n = (x, digits=2) => typeof x === "number" && Number.isFinite(x) ? x.toFixed(digits) : "—";
  const state = {busy:false, stopped:false};
  const DEFAULT_SYMBOLS = "ALT,OSMO,SENT,ENA,ERA,AMP";

  function card(row) {
    const m = row.metrics || {};
    const status = String(row.status || "WAIT_DATA");
    const klass = status === "RECHECK_RISK_PENDING" ? "quick-radar-v2-pending" :
      status === "WATCH_COMPRESSION" ? "quick-radar-v2-watch" : "quick-radar-v2-muted";
    const link = "/candidate?symbol=" + encodeURIComponent(String(row.symbol || "").toUpperCase());
    const label = [
      "RS3×5M " + n(m.rs_3x5m_pp) + "pp",
      "buyer " + n(m.buyer_3x5m_pct,1) + "%",
      "RVOL " + n(m.rvol_5m,2) + "×"
    ].join(" · ");
    return '<article class="quick-radar-v2-card ' + klass + '">' +
      '<div class="quick-radar-v2-card-head"><a href="' + link + '">' +
      esc(row.symbol) + '</a><span>' + esc(status.replaceAll("_"," ")) + '</span></div>' +
      '<div class="quick-radar-v2-stage">' + esc(row.stage) +
      ' · <strong>' + esc(n(m.price,8)) + '</strong></div>' +
      '<small>' + esc(label) + '</small>' +
      '<small>Risk ' + esc(row.risk_status || "UNVERIFIED") +
      ' · advisory only</small></article>';
  }

  function render(data) {
    if (!data || data.model !== "SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW"
        || data.ui?.decision_authority !== "NONE"
        || data.ui?.execution_effect !== "NONE"
        || data.ui?.can_buy !== false) {
      throw new Error("Invalid observation contract");
    }
    const regime = data.market_regime || {};
    byId("quickRadarRegime").textContent = "Market Regime: " +
      (regime.state || "DATA_INSUFFICIENT") + " · " +
      (regime.confidence || "PARTIAL") +
      " · USDT.D " + (regime.usdt_d || "UNAVAILABLE") +
      " · ETH/BTC " + (regime.eth_btc || "UNAVAILABLE") +
      " · bukan BUY";
    const lanes = [["quickRadarPre",data.pre_gainer_radar],["quickRadarActive",data.active_momentum_radar]];
    for (const [target,rows] of lanes) {
      byId(target).innerHTML = Array.isArray(rows) && rows.length ?
        rows.map(card).join("") :
        '<p class="muted">Tidak ada kandidat lane ini pada snapshot valid sekarang.</p>';
    }
    byId("quickRadarStamp").textContent = "Snapshot: " +
      new Date(data.as_of_ms || Date.now()).toLocaleTimeString("id-ID") + " · shadow";
  }

  async function refresh() {
    if (state.stopped || state.busy || !byId("quickRadarPre")) return;
    state.busy = true;
    const btn = byId("quickRadarRefresh");
    const symbols = (byId("quickRadarSymbols")?.value || DEFAULT_SYMBOLS).trim();
    if (btn) btn.disabled = true;
    try {
      const res = await fetch("/api/v2/quick-radar?symbols=" + encodeURIComponent(symbols),
        {cache:"no-store", credentials:"same-origin"});
      if (!res.ok) throw new Error("HTTP " + res.status);
      render(await res.json());
    } catch (err) {
      const msg = "Quick Radar belum tersedia: " + String(err.message || "Unknown");
      byId("quickRadarRegime").textContent = msg + " · tanpa sinyal BUY";
      byId("quickRadarPre").textContent = "WAIT_DATA / NO CURRENT EVIDENCE";
      byId("quickRadarActive").textContent = "WAIT_DATA / NO CURRENT EVIDENCE";
      byId("quickRadarStamp").textContent = "Data unavailable";
    } finally {
      state.busy = false;
      if (btn) btn.disabled = false;
    }
  }
  document.addEventListener("DOMContentLoaded", () => {
    if (!byId("quickRadarPre")) return;
    byId("quickRadarRefresh")?.addEventListener("click", () => void refresh());
    void refresh();
    setInterval(() => {
      if (document.visibilityState === "visible") void refresh();
    }, 60000);
  }, {once:true});
})();
