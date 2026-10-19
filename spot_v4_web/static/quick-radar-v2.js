/* P8 Quick Radar V2: market-only modal until user selects coin. GET-only. */
(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const esc = v => String(v ?? "").replaceAll("&", "&amp;").replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;").replaceAll('"', "&quot;").replaceAll("'", "&#39;");
  const number = (v,d=2) => Number.isFinite(v) ? Number(v).toLocaleString("id-ID",
    {minimumFractionDigits:d,maximumFractionDigits:d}) : "—";
  const stamp = ms => typeof ms === "number" && ms > 0 ?
    new Date(ms).toLocaleString("id-ID",{timeZone:"Asia/Jakarta",day:"2-digit",month:"short",
      hour:"2-digit",minute:"2-digit"}) + " WIB" : "—";
  const state = {busy:false, request:0};

  function card(row) {
    const m = row.metrics || {},status = String(row.status || "WAIT_DATA");
    const lane = status === "RECHECK_RISK_PENDING" ? "quick-radar-v2-pending" :
      status === "WATCH_COMPRESSION" ? "quick-radar-v2-watch" : "";
    const link = "/candidate?symbol=" + encodeURIComponent(row.symbol);
    return '<article class="quick-radar-v2-card '+lane+'"><div class="quick-radar-v2-card-head">' +
      '<a href="'+link+'">'+esc(row.symbol)+'</a><span>'+esc(status.replaceAll("_"," "))+'</span></div>' +
      '<div class="quick-radar-v2-stage">'+esc(row.stage)+' · <strong>'+
      esc(number(m.price,8))+'</strong></div><small>RS 3×5M '+esc(number(m.rs_3x5m_pp))+
      ' pp · Buyer '+esc(number(m.buyer_3x5m_pct,1))+'% · RVOL '+
      esc(number(m.rvol_5m,2))+'×</small><small>'+esc(row.risk_status)+
      ' · advisory only</small></article>';
  }

  function metric(label,main,delta,source,asof,detail) {
    return '<article class="quick-radar-v2-metric"><small>'+esc(label)+'</small>' +
      '<strong>'+esc(main)+'</strong><span>'+esc(delta)+'</span>' +
      '<small>'+esc(source)+'</small><small>'+esc(stamp(asof))+'</small>' +
      (detail?'<small>'+esc(detail)+'</small>':'')+'</article>';
  }

  function render(data) {
    if (!data || data.model !== "SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW"
      || data.ui?.decision_authority !== "NONE" || data.ui?.execution_effect !== "NONE"
      || data.ui?.can_buy !== false) throw new Error("Invalid read-only contract");
    const m = data.market_regime || {};
    byId("quickRadarRegime").textContent = "Market Regime: "+(m.state || "DATA_INSUFFICIENT")+
      " · "+(m.confidence || "PARTIAL")+" · bukan BUY";
    const btc = m.btc || {},eth = m.eth_btc || {},usdt = m.usdt_d || {},btcd = m.btc_d || {};
    byId("quickRadarMarketMetrics").innerHTML = [
      metric("BTC / USDT",Number.isFinite(btc.price_usdt)?"$"+number(btc.price_usdt,2):"UNAVAILABLE",
        "15M "+number(m.btc_15m_change_pct)+"% · 1H "+number(m.btc_1h_change_pct)+"%",
        btc.source || "BINANCE SPOT",btc.as_of_ms,
        "Buyer 5M "+number(btc.buyer_5m_pct,1)+"%"),
      metric("ETH / BTC",eth.available===true?number(eth.price,8):"UNAVAILABLE",
        eth.available===true?"15M "+number(eth.change_15m_pct)+"% · 1H "+number(eth.change_1h_pct)+"%":
          (eth.reason || "Data belum valid"),
        eth.source || "BINANCE SPOT",eth.sample_at_ms,
        eth.available===true?"Pasangan ETHBTC asli (Spot)":""),
      metric("USDT.D",usdt.available===true?number(usdt.pct,4)+"%":"UNAVAILABLE",
        usdt.available===true?"Δ 1H "+number(usdt.change_1h_pp,4)+" pp":(usdt.reason || "Data belum valid"),
        usdt.available===true?"Proxy CoinGecko · "+(usdt.source_mode || ""):(usdt.source || "MARKET CONTEXT"),
        usdt.sample_at_ms,usdt.available===true?
        "Pangsa market cap global; bukan TradingView USDT.D":""),
      metric("BTC.D",btcd.available===true?number(btcd.pct,4)+"%":"UNAVAILABLE",
        btcd.available===true?"":(btcd.reason || "Sumber belum terverifikasi"),
        btcd.source || "SOURCE NOT VERIFIED",btcd.sample_at_ms, "Tidak dipakai dalam keputusan")
    ].join("");
    const empty = (byId("quickRadarSymbols")?.value || "").trim()==="";
    for (const [id,rows] of [["quickRadarPre",data.pre_gainer_radar],
                             ["quickRadarActive",data.active_momentum_radar]]) {
      byId(id).innerHTML = empty ?
        '<p class="muted">Masukkan coin, lalu tekan Analisis / Recheck.</p>' :
        Array.isArray(rows)&&rows.length?rows.map(card).join("") :
        '<p class="muted">Belum ada kandidat pada radar ini.</p>';
    }
    byId("quickRadarStamp").textContent = "Update "+stamp(data.as_of_ms)+" · shadow";
  }

  async function refresh() {
    const dialog = byId("quickRadarDialog");
    if (!dialog?.open || state.busy) return;
    state.busy=true;
    const serial=++state.request,btn=byId("quickRadarRefresh");
    btn.disabled=true;
    try {
      const symbols=(byId("quickRadarSymbols")?.value || "").trim();
      const response=await fetch("/api/v2/quick-radar?symbols="+encodeURIComponent(symbols),
        {cache:"no-store",credentials:"same-origin"});
      if (!response.ok) throw new Error("HTTP "+response.status);
      if (serial!==state.request || !dialog.open) return;
      render(await response.json());
    } catch(e) {
      if (dialog.open) {
        byId("quickRadarRegime").textContent="Market Regime gagal: "+String(e.message || "Unknown")+" · bukan BUY";
        byId("quickRadarMarketMetrics").textContent="WAIT_DATA / sumber market belum valid";
        byId("quickRadarPre").textContent="WAIT_DATA";
        byId("quickRadarActive").textContent="WAIT_DATA";
        byId("quickRadarStamp").textContent="Data unavailable";
      }
    } finally {
      state.busy=false;btn.disabled=false;
    }
  }
  document.addEventListener("DOMContentLoaded",()=>{
    const dialog=byId("quickRadarDialog");
    if (!dialog) return;
    const open=byId("quickRadarOpen"),close=byId("quickRadarClose");
    open?.addEventListener("click",()=>{
      dialog.showModal();
      void refresh();
    });
    close?.addEventListener("click",()=>dialog.close());
    dialog.addEventListener("close",()=>{state.request++;});
    byId("quickRadarRefresh")?.addEventListener("click",()=>void refresh());
    byId("quickRadarSymbols")?.addEventListener("keydown",e=>{
      if(e.key==="Enter"){e.preventDefault();void refresh();}
    });
    setInterval(()=>{
      if(dialog.open && document.visibilityState==="visible")void refresh();
    },60000);
  },{once:true});
})();
