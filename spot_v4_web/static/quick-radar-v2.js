/* P8 read-only Quick Radar: accessible Basic/Advanced modal. No orders. */
(() => {
  "use strict";
  const byId = id => document.getElementById(id);
  const esc = x => String(x ?? "").replaceAll("&","&amp;").replaceAll("<","&lt;")
    .replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
  const n = (x,d=2) => Number.isFinite(x) ? Number(x).toLocaleString("id-ID",
    {minimumFractionDigits:d,maximumFractionDigits:d}) : "—";
  const price = x => n(x,x>=1?2:x>=0.1?6:8);
  const stamp = ms => Number.isFinite(ms) && ms>0 ?
    new Date(ms).toLocaleString("id-ID",{timeZone:"Asia/Jakarta",day:"2-digit",month:"short",
      hour:"2-digit",minute:"2-digit"}) + " WIB" : "—";
  const state = {busy:false,request:0,mode:"basic",packet:null};

  function metric(label,main,delta,source,asof,detail) {
    return '<article class="quick-radar-v2-metric"><small>'+esc(label)+'</small>'+
      '<strong>'+esc(main)+'</strong><span>'+esc(delta)+'</span>'+
      '<small>'+esc(source)+'</small><small>'+esc(stamp(asof))+'</small>'+
      (detail?'<small>'+esc(detail)+'</small>':'')+'</article>';
  }
  function basicMetric(label,main,meaning,asof) {
    return '<article class="quick-radar-v2-metric quick-radar-v2-basic-metric">'+
      '<small>'+esc(label)+'</small><strong>'+esc(main)+'</strong>'+
      '<span>'+esc(meaning)+'</span><small>'+esc(stamp(asof))+'</small></article>';
  }
  function advancedCard(row) {
    const m=row.metrics||{},st=String(row.status||"WAIT_DATA");
    const link="/candidate?symbol="+encodeURIComponent(String(row.symbol||""));
    const edge=st==="RECHECK_RISK_PENDING"?"quick-radar-v2-pending":
      st==="WATCH_COMPRESSION"?"quick-radar-v2-watch":"";
    return '<article class="quick-radar-v2-card '+edge+'"><div class="quick-radar-v2-card-head">'+
      '<a href="'+link+'">'+esc(row.symbol)+'</a><span>'+esc(st.replaceAll("_"," "))+'</span></div>'+
      '<div class="quick-radar-v2-stage">'+esc(row.stage)+' · <strong>'+esc(n(m.price,8))+
      '</strong></div><small>RS 3×5M '+esc(n(m.rs_3x5m_pp))+' pp · Buyer '+
      esc(n(m.buyer_3x5m_pct,1))+'% · RVOL '+esc(n(m.rvol_5m,2))+
      '×</small><small>'+esc(row.risk_status)+' · advisory only</small></article>';
  }
  function basicCard(row) {
    const b=row.basic||{},m=row.metrics||{},st=b.decision||"BELUM_ENTRY";
    const link="/candidate?symbol="+encodeURIComponent(String(row.symbol||""));
    return '<article class="quick-radar-v2-card quick-radar-v2-basic-card">'+
      '<div class="quick-radar-v2-card-head"><a href="'+link+'">'+esc(row.symbol)+
      '</a><span class="quick-radar-v2-decision">'+esc(st==="BELUM_ENTRY"?"Belum entry":st)+'</span></div>'+
      '<div class="quick-radar-v2-stage">Harga <strong>'+esc(price(m.price))+'</strong> · '+
      esc(b.label||"Menunggu konfirmasi")+'</div>'+
      '<p><strong>Kenapa?</strong> '+esc(b.reason||"Data belum cukup.")+'</p>'+
      '<p><strong>Apa yang ditunggu?</strong> '+esc(b.next_step||"Tunggu sinyal yang valid.")+'</p>'+
      '<p class="quick-radar-v2-trigger">Pemicu 5M (belum entry): <strong>'+
      esc(price(b.breakout_trigger_5m))+'</strong></p>'+
      '<details><summary>Kapan skenario batal?</summary><p>'+esc(b.invalid_if||"Belum tersedia")+
      '</p></details><small>'+esc(b.target_reason||"Entry, SL dan TP belum terverifikasi.")+
      '</small></article>';
  }
  function marketCards(m,advanced) {
    const btc=m.btc||{},eth=m.eth_btc||{},usdt=m.usdt_d||{},btcd=m.btc_d||{};
    const b=m.basic||{};
    if (!advanced) {
      const v15=m.btc_15m_change_pct,v1=m.btc_1h_change_pct;
      const btcText=Number.isFinite(v15)&&Number.isFinite(v1)&&v15>0.2&&v1>0?
        "Mulai menguat":Number.isFinite(v15)&&v15< -0.2?"Sedang melemah":"Arah jangka pendek belum kuat";
      return [
        basicMetric("BTC",Number.isFinite(btc.price_usdt)?"$"+n(btc.price_usdt):"Data belum ada",
          btcText,btc.as_of_ms),
        basicMetric("ETH/BTC",eth.available===true?n(eth.price,8):"Belum tersedia",
          b.eth_direction||"Data belum diverifikasi",eth.sample_at_ms),
        basicMetric("USDT.D · proxy CoinGecko",usdt.available===true?n(usdt.pct,4)+"%":"Belum tersedia",
          b.usdt_direction||"Data belum diverifikasi",usdt.sample_at_ms),
        basicMetric("BTC.D",btcd.available===true?n(btcd.pct,4)+"%":"Belum tersedia",
          "Sumber belum terverifikasi; tidak dipakai untuk keputusan",btcd.sample_at_ms)
      ].join("");
    }
    return [
      metric("BTC / USDT",Number.isFinite(btc.price_usdt)?"$"+n(btc.price_usdt,2):"UNAVAILABLE",
        "15M "+n(m.btc_15m_change_pct)+"% · 1H "+n(m.btc_1h_change_pct)+"%",
        btc.source||"BINANCE SPOT",btc.as_of_ms,"Buyer 5M "+n(btc.buyer_5m_pct,1)+"%"),
      metric("ETH / BTC",eth.available===true?n(eth.price,8):"UNAVAILABLE",
        eth.available===true?"15M "+n(eth.change_15m_pct)+"% · 1H "+n(eth.change_1h_pct)+"%":
        (eth.reason||"Data belum valid"),eth.source||"BINANCE SPOT",eth.sample_at_ms,
        eth.available===true?"Pasangan ETHBTC asli (Spot)":""),
      metric("USDT.D",usdt.available===true?n(usdt.pct,4)+"%":"UNAVAILABLE",
        usdt.available===true?"Δ 1H "+n(usdt.change_1h_pp,4)+" pp":(usdt.reason||"Data belum valid"),
        usdt.available===true?"Proxy CoinGecko · "+(usdt.source_mode||""):(usdt.source||"MARKET CONTEXT"),
        usdt.sample_at_ms,usdt.available===true?"Pangsa market cap global; bukan TradingView USDT.D":""),
      metric("BTC.D",btcd.available===true?n(btcd.pct,4)+"%":"UNAVAILABLE",
        btcd.available===true?"":(btcd.reason||"Sumber belum terverifikasi"),
        btcd.source||"SOURCE NOT VERIFIED",btcd.sample_at_ms,"Tidak dipakai dalam keputusan")
    ].join("");
  }
  function render(data) {
    if (!data||data.model!=="SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW"||
        data.ui?.decision_authority!=="NONE"||data.ui?.execution_effect!=="NONE"||
        data.ui?.can_buy!==false) throw new Error("Kontrak data tidak valid");
    state.packet=data;
    const basic=state.mode==="basic",m=data.market_regime||{},b=m.basic||{};
    const first=byId("quickRadarModeBasic"),second=byId("quickRadarModeAdvanced");
    first.setAttribute("aria-pressed",String(basic));
    second.setAttribute("aria-pressed",String(!basic));
    first.classList.toggle("primary",basic);first.classList.toggle("secondary",!basic);
    second.classList.toggle("primary",!basic);second.classList.toggle("secondary",basic);
    byId("quickRadarBasicSummary").hidden=!basic;
    byId("quickRadarBasicRiskNote").hidden=!basic;
    byId("quickRadarRegime").textContent=basic?
      ("Kondisi pasar: "+(b.label||"Arah belum jelas")+" · "+(b.confidence_label||"Belum lengkap")):
      ("Market Regime: "+(m.state||"DATA_INSUFFICIENT")+" · "+(m.confidence||"PARTIAL")+" · bukan BUY");
    byId("quickRadarBasicSummary").textContent=(b.meaning||"Periksa data pasar.")+
      " "+(b.action||"Ini bukan sinyal BUY.");
    byId("quickRadarMarketMetrics").innerHTML=marketCards(m,!basic);
    const empty=Array.isArray(data.candidates)&&data.candidates.length===0;
    for(const [id,rows] of [["quickRadarPre",data.pre_gainer_radar],
                             ["quickRadarActive",data.active_momentum_radar]]) {
      byId(id).innerHTML=empty?
        '<p class="muted">Belum ada coin. Isi simbol lalu tekan Analisis / Recheck.</p>':
        Array.isArray(rows)&&rows.length?
          rows.map(basic?basicCard:advancedCard).join(""):
          '<p class="muted">Belum ada kandidat pada kelompok ini.</p>';
    }
    byId("quickRadarStamp").textContent="Update "+stamp(data.as_of_ms)+" · read-only";
  }
  function setMode(mode) {
    if(mode!=="basic"&&mode!=="advanced")return;
    state.mode=mode;
    if(state.packet)render(state.packet);
    else {
      const b=mode==="basic";
      byId("quickRadarModeBasic").setAttribute("aria-pressed",String(b));
      byId("quickRadarModeAdvanced").setAttribute("aria-pressed",String(!b));
    }
  }
  async function refresh() {
    const dialog=byId("quickRadarDialog");
    if (!dialog?.open||state.busy)return;
    state.busy=true;
    const serial=++state.request,btn=byId("quickRadarRefresh");
    btn.disabled=true;
    try {
      const symbols=(byId("quickRadarSymbols")?.value||"").trim();
      const resp=await fetch("/api/v2/quick-radar?symbols="+encodeURIComponent(symbols),
        {cache:"no-store",credentials:"same-origin"});
      if(!resp.ok)throw new Error("HTTP "+resp.status);
      const packet=await resp.json();
      if(serial!==state.request||!dialog.open)return;
      render(packet);
    } catch(e) {
      if(serial===state.request&&dialog.open) {
        state.packet=null;
        byId("quickRadarRegime").textContent="Data pasar belum tersedia; bukan sinyal BUY";
        byId("quickRadarBasicSummary").textContent=String(e.message||"Gagal mengambil data.");
        byId("quickRadarMarketMetrics").textContent="Periksa sumber data.";
        byId("quickRadarPre").textContent="Tunggu data valid";
        byId("quickRadarActive").textContent="Tunggu data valid";
        byId("quickRadarStamp").textContent="Data belum tersedia";
      }
    } finally {
      state.busy=false;
      btn.disabled=false;
    }
  }
  document.addEventListener("DOMContentLoaded",()=>{
    const dialog=byId("quickRadarDialog");
    if(!dialog)return;
    byId("quickRadarOpen")?.addEventListener("click",()=>{dialog.showModal();void refresh();});
    byId("quickRadarClose")?.addEventListener("click",()=>dialog.close());
    dialog.addEventListener("close",()=>{state.request++;});
    byId("quickRadarModeBasic")?.addEventListener("click",()=>setMode("basic"));
    byId("quickRadarModeAdvanced")?.addEventListener("click",()=>setMode("advanced"));
    byId("quickRadarRefresh")?.addEventListener("click",()=>void refresh());
    byId("quickRadarSymbols")?.addEventListener("keydown",e=>{
      if(e.key==="Enter"){e.preventDefault();void refresh();}
    });
    setInterval(()=>{
      if(dialog.open&&document.visibilityState==="visible")void refresh();
    },60000);
  },{once:true});
})();
