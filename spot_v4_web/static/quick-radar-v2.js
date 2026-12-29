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
  const state = {busy:false,request:0,mode:"basic",packet:null,lastSaved:null};
  const HISTORY_KEY = "spot_v4_quick_radar_history_v1";
  const HISTORY_MAX = 30;
  const dateWib = ms => Number.isFinite(ms) && ms>0 ?
    new Intl.DateTimeFormat("en-CA",{timeZone:"Asia/Jakarta",year:"numeric",
      month:"2-digit",day:"2-digit"}).format(new Date(ms)) : "";
  function loadHistory(){
    try{
      const raw=localStorage.getItem(HISTORY_KEY);
      const arr=raw?JSON.parse(raw):[];
      return Array.isArray(arr)?arr.filter(x=>x&&Array.isArray(x.symbols)):[];
    }catch(_){return [];}
  }
  function historyEntry(data, symbols){
    const rows=Array.isArray(data?.candidates)?data.candidates:[];
    if(!rows.length||!symbols.length)return null;
    return {at_ms:data.as_of_ms||Date.now(),date:dateWib(data.as_of_ms||Date.now()),
      symbols:symbols.slice(0,8),market_state:data?.market_regime?.state||"—",
      rows:rows.map(r=>({symbol:String(r.symbol||""),status:String(r.status||""),
        stage:String(r.stage||""),decision:String(r?.basic?.decision||"BELUM_ENTRY")}))};
  }
  function recordHistory(entry){
    if(!entry)return;
    try{
      const same=x=>x.date===entry.date&&x.symbols.join(",")===entry.symbols.join(",");
      const list=loadHistory().filter(x=>!same(x));
      list.unshift(entry);
      localStorage.setItem(HISTORY_KEY,JSON.stringify(list.slice(0,HISTORY_MAX)));
    }catch(_){}
    state.lastSaved=entry;
    renderHistory();
  }
  function renderHistory(){
    const box=byId("quickRadarHistory");
    if(!box)return;
    const list=loadHistory();
    if(!list.length){box.textContent="Belum ada riwayat.";return;}
    box.innerHTML=list.slice(0,12).map((entry,idx)=>{
      const rows=Array.isArray(entry.rows)?entry.rows:[];
      const counts={};
      rows.forEach(r=>{counts[r.status]=(counts[r.status]||0)+1;});
      const summary=Object.entries(counts).map(([k,v])=>k+" "+v).join(" · ");
      const prev=list.find((x,i)=>i>idx&&x.symbols.join(",")===entry.symbols.join(","));
      let diff="";
      if(prev){
        const before={};(prev.rows||[]).forEach(r=>{before[r.symbol]=r.status;});
        const changes=rows.filter(r=>before[r.symbol]&&before[r.symbol]!==r.status)
          .map(r=>r.symbol+" "+before[r.symbol]+" → "+r.status);
        diff=changes.length?"Perubahan vs sebelumnya: "+changes.join(", "):"Sama dengan analisa sebelumnya";
      }
      const detail=rows.map(r=>r.symbol.replace(/USDT$/,"")+" "+r.status).join(" · ");
      return '<article class="quick-radar-v2-history-row"><div><strong>'+esc(stamp(entry.at_ms))+
        '</strong><span>'+esc(entry.symbols.length+" koin · "+(summary||"—"))+
        '</span></div><small>'+esc(detail)+'</small>'+
        (diff?'<small class="quick-radar-v2-history-diff">'+esc(diff)+'</small>':'')+'</article>';
    }).join("");
  }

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
  async function refresh(save=false) {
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
      if(save){
        const list=symbols.split(",").map(x=>x.trim().toUpperCase()).filter(Boolean)
          .map(x=>x.replace("/","")).map(x=>x.endsWith("USDT")?x:x+"USDT");
        recordHistory(historyEntry(packet,list));
      }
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
  async function analyzeTop10() {
    const dialog=byId("quickRadarDialog");
    if(!dialog?.open||state.busy)return;
    const btn=byId("quickRadarTop10");
    if(btn)btn.disabled=true;
    try{
      const resp=await fetch("/api/v3/live-root",{cache:"no-store",credentials:"same-origin"});
      if(!resp.ok)throw new Error("HTTP "+resp.status);
      const root=await resp.json();
      const rows=Array.isArray(root?.rotation_candidates)?root.rotation_candidates.slice():[];
      rows.sort((a,b)=>(Number(a?.rotation_rank)||999)-(Number(b?.rotation_rank)||999));
      const symbols=rows.map(r=>String(r?.symbol||"").toUpperCase())
        .filter(s=>/^[A-Z0-9]+USDT$/.test(s)&&s!=="BTCUSDT")
        .filter((s,i,a)=>a.indexOf(s)===i).slice(0,8);
      if(!symbols.length)throw new Error("daftar rotasi belum tersedia");
      const input=byId("quickRadarSymbols");
      if(input)input.value=symbols.join(",");
      await refresh(true);
    }catch(e){
      const stampEl=byId("quickRadarStamp");
      if(stampEl)stampEl.textContent="Top-10 rotasi belum tersedia: "+String(e?.message||e);
    }finally{
      if(btn)btn.disabled=false;
    }
  }
  document.addEventListener("DOMContentLoaded",()=>{
    const dialog=byId("quickRadarDialog");
    if(!dialog)return;
    renderHistory();
    byId("quickRadarOpen")?.addEventListener("click",()=>{dialog.showModal();void refresh();});
    byId("quickRadarClose")?.addEventListener("click",()=>dialog.close());
    dialog.addEventListener("close",()=>{state.request++;});
    byId("quickRadarModeBasic")?.addEventListener("click",()=>setMode("basic"));
    byId("quickRadarModeAdvanced")?.addEventListener("click",()=>setMode("advanced"));
    byId("quickRadarRefresh")?.addEventListener("click",()=>void refresh(true));
    byId("quickRadarTop10")?.addEventListener("click",()=>void analyzeTop10());
    byId("quickRadarSymbols")?.addEventListener("keydown",e=>{
      if(e.key==="Enter"){e.preventDefault();void refresh(true);}
    });
    setInterval(()=>{
      if(dialog.open&&document.visibilityState==="visible")void refresh();
    },60000);
  },{once:true});
})();
