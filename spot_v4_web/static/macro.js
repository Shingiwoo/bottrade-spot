/* BOTTRADE-SPOT: read-only M1/M2/M7 macro roadmap presentation. */
const $ = id => document.getElementById(id);
const fmt = v => {
  if (v === null || v === undefined || v === "") return "—";
  if (typeof v === "number" && Number.isFinite(v)) return new Intl.NumberFormat("id-ID", { maximumFractionDigits: 3 }).format(v);
  return String(v);
};
const numberOrDash = v => typeof v === "number" && Number.isFinite(v) ? fmt(v) : "—";
const dateWib = v => {
  const stamp = new Date(v || "");
  return Number.isFinite(stamp.getTime())
    ? new Intl.DateTimeFormat("id-ID", { day:"2-digit", month:"short", hour:"2-digit", minute:"2-digit", timeZone:"Asia/Jakarta" }).format(stamp) + " WIB"
    : "—";
};
function fill(id, value) { const e = $(id); if (e) e.textContent = value === null || value === undefined ? "—" : String(value); }
function appendText(parent, tag, text, cls="") {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  node.textContent = String(text === null || text === undefined ? "—" : text);
  parent.appendChild(node);
  return node;
}
function asText(value) {
  if (Array.isArray(value)) return value.map(asText).filter(x => x !== "—").join(" · ") || "—";
  if (value && typeof value === "object") return Object.values(value).map(asText).join(" · ");
  return value === null || value === undefined || value === "" ? "—" : String(value);
}
function renderToday(data) {
  const day = data?.daily_today || {};
  const snapshot = day.snapshot;
  // Publication is not evidence completeness: M1/Macro Daily can publish
  // a valid immutable 07 WIB snapshot with explicitly partial macro sources.
  const published=day.status==="PUBLISHED" && snapshot;
  const evidenceComplete=published && snapshot.source_complete===true;
  fill("macroTodayStatus",published
    ? "PUBLISHED · "+(evidenceComplete?"SOURCE_COMPLETE":"PARTIAL_SOURCE")
    : (day.status || "NOT_PUBLISHED"));
  if (!published) {
    fill("macroTodayMeta", "Snapshot harian 07.00 WIB belum terbit atau belum valid. Roadmap mingguan di atas tetap menjadi peta awal.");
    fill("macroTodayBase", "Menunggu sumber candle BTC yang sudah close.");
    fill("macroTodayBull", "Menunggu sumber.");
    fill("macroTodayBear", "Menunggu sumber.");
    fill("macroTodayPost", "Tidak ada evaluasi pasca-rilis harian yang terverifikasi.");
    return;
  }
  fill("macroTodayBase", snapshot.base);
  fill("macroTodayBull", snapshot.bull);
  fill("macroTodayBear", snapshot.bear);
  fill("macroTodayMeta",
    "Tanggal " + snapshot.date_wib + " · BTC D1 close $" + fmt(snapshot.last_closed_btc) +
    " · Cutoff: " + dateWib(snapshot.cutoff_utc) +
    " · Disimpan: " + dateWib(snapshot.captured_at_utc) +
    " · " + (snapshot.capture_timing === "ON_TIME" ? "Snapshot tepat waktu" : "Rekonstruksi terlambat dari candle tertutup") +
    (evidenceComplete
      ? " · Bukti sumber ditandai lengkap pada snapshot"
      : " · SUMBER PARSIAL: "+(
          Array.isArray(snapshot.source_limitations) && snapshot.source_limitations.length
            ? snapshot.source_limitations.join(", ")
            : "kelengkapan sumber tidak terattestasi"))+
      " · PUBLISHED bukan verifikasi semua faktor macro");
  const post = day.post_release || {};
  const events = Array.isArray(post.events) ? post.events : [];
  let summary = "Pasca-rilis: " + (post.status || "NO_NEW_OFFICIAL_EVENT") + ".";
  if (events.length) {
    summary += " Actual resmi: " + events.map(e =>
      (e.event_name || e.event_id || "Event") + " = " + fmt(e.actual) +
      " (" + (e.forecast_assessment || "belum dievaluasi") + ")").join(" · ") + ".";
  }
  if (post.status === "WAIT_MARKET_REACTION")
    summary += " Belum ada revisi M7; menunggu konfirmasi reaksi BTC, DXY, yield, dan flow.";
  if (post.status === "M7_REVISION_PUBLISHED")
    summary += " M7 " + (post.revision_status || "REVIEW") + " terverifikasi; detail pada bagian koreksi di bawah.";
  fill("macroTodayPost", summary);
}
function renderWallStreet(data) {
  const wrapper=data?.btc_wallstreet_session || {};
  const snap=wrapper.snapshot;
  fill("macroUsStatus",wrapper.status || "UNAVAILABLE");
  const num=n => typeof n==="number" && Number.isFinite(n) ? fmt(n) : "—";
  const usd=n => typeof n==="number" && Number.isFinite(n) ? "$"+fmt(n) : "—";
  const pct=n => typeof n==="number" && Number.isFinite(n)
    ? (n>0?"+":"")+n.toFixed(2)+"%" : "—";
  const ids=["macroUsBtcMorning","macroUsBtcOpen","macroUsBtcBefore","macroUsBtcLow",
    "macroUsBtcAtOpen","macroUsBtcClose","macroUsBtcSessionPct",
    "macroUsSpOpen","macroUsSpClose","macroUsSpPct",
    "macroUsNqOpen","macroUsNqClose","macroUsNqPct",
    "macroUsDxyOpen","macroUs10yOpen"];
  if (!snap || !["AVAILABLE","STALE"].includes(wrapper.status)) {
    for (const id of ids) fill(id,"—");
    fill("macroUsSession","Sesi pasar AS belum terverifikasi lengkap; tidak mengarang angka.");
    fill("macroUsInterpretation","UNAVAILABLE · tidak ada analisis pergerakan sebelum pembukaan AS.");
    return;
  }
  const session=snap.index_session || {};
  const sp=session.sp500 || {}, nq=session.nasdaq || {};
  fill("macroUsSession","Sesi: "+(snap.us_session_date || "—")+
    " · pembukaan "+dateWib(snap.wallstreet_open_utc)+
    " · penutupan "+dateWib(snap.wallstreet_close_utc)+
    (wrapper.status==="STALE"?" · STALE":" · VERIFIED HISTORICAL"));
  fill("macroUsBtcMorning",usd(snap.btc_04wib?.price_usdt));
  fill("macroUsBtcOpen",usd(snap.btc_at_us_open?.price_usdt));
  fill("macroUsBtcBefore",pct(snap.btc_preopen_change_pct));
  fill("macroUsBtcLow",usd(snap.btc_after_open_min?.price_usdt)+
    " ("+pct(snap.btc_after_open_min?.from_us_open_pct)+") · "+
    (snap.btc_after_open_min?.time_window_start_utc
      ? dateWib(snap.btc_after_open_min.time_window_start_utc) : "—"));
  fill("macroUsBtcAtOpen",usd(snap.btc_at_us_open?.price_usdt));
  fill("macroUsBtcClose",usd(snap.btc_at_us_close?.price_usdt));
  fill("macroUsBtcSessionPct",pct(snap.btc_cash_session_change_pct));
  fill("macroUsSpOpen",num(sp.market_open));
  fill("macroUsSpClose",num(sp.regular_close));
  fill("macroUsSpPct",pct(sp.regular_session_change_pct));
  fill("macroUsNqOpen",num(nq.market_open));
  fill("macroUsNqClose",num(nq.regular_close));
  fill("macroUsNqPct",pct(nq.regular_session_change_pct));
  fill("macroUsDxyOpen",snap.macro_at_open?.dxy?.status==="OPEN_SNAPSHOT_ONLY"
    ? num(snap.macro_at_open.dxy.value_at_us_open) : "UNAVAILABLE");
  fill("macroUs10yOpen",snap.macro_at_open?.us10y?.status==="OPEN_SNAPSHOT_ONLY"
    ? num(snap.macro_at_open.us10y.value_at_us_open)+"%" : "UNAVAILABLE");
  const weak=snap.btc_weak_before_us_open===true;
  const text=weak
    ? "BTC sudah turun "+pct(snap.btc_preopen_change_pct)+
      " sebelum pasar saham AS dibuka → setelah buka, low tambahan "+
      pct(snap.btc_after_open_min?.from_us_open_pct)+" dari BTC saat buka."
    : "BTC tidak menunjukkan penurunan sebelum pembukaan AS melebihi ambang observasi 0,5%.";
  fill("macroUsInterpretation",(wrapper.status==="STALE"?"DATA STALE · ":"")+
    text+" S&P 500 "+pct(sp.regular_session_change_pct)+
    " dan Nasdaq "+pct(nq.regular_session_change_pct)+
    " selama sesi AS (vs close sebelumnya). Ini urutan waktu, bukan bukti saham menyebabkan gerakan BTC.");
}
function renderMacroWeekend(data) {
  const q=data?.macro_weekend_update || {};
  const s=q.snapshot;
  fill("macroWeekendStatus",q.status || "UNAVAILABLE");
  const val=n => typeof n==="number" && Number.isFinite(n)?fmt(n):"—";
  const pmi=$("macroWeekendPmiRows"),events=$("macroWeekendEventRows");
  pmi?.replaceChildren();events?.replaceChildren();
  if (!s || !["AVAILABLE","STALE"].includes(q.status)) {
    for (const key of ["macroWeekendBtc","macroWeekendBear","macroWeekendBreakdown","macroWeekendActuals"])fill(key,"—");
    fill("macroWeekendDate","Paket review/preview yang terverifikasi belum tersedia.");
    fill("macroWeekendPath","UNAVAILABLE · baseline M1 asli tidak berubah.");
    fill("macroWeekendW43","Belum tersedia.");
    return;
  }
  const b=s.btc_snapshot || {};
  fill("macroWeekendDate","Review "+(s.week_review||"—")+" → Preview "+(s.next_week_preview||"—")+
    " · sumber BTC "+dateWib(b.observation_not_after_utc)+
    " · paket "+dateWib(s.created_at_utc)+
    (q.status==="STALE"?" · DATA HISTORIS / STALE ("+(q.reason||"SOURCE_OLD")+")":" · OBSERVASI BERLAKU"));
  fill("macroWeekendBtc","$"+val(b.spot_price_usdt));
  fill("macroWeekendBear","$"+val((b.support_key||[])[0]));
  const breakdown=b.breakdown_status||b.support_80684_breakdown_status||"";
  fill("macroWeekendBreakdown",
    ["TOUCHED_BELOW_INTRABAR_NOT_CONFIRMED_H1_AND_H4_CLOSE",
     "INTRABAR_BELOW_NOT_H1_AND_H4_CONFIRMED"].includes(breakdown)
      ? "BELUM CONFIRM 1H/4H" : breakdown||"UNAVAILABLE");
  fill("macroWeekendActuals",data?.baseline?.week_id===s.week_review
    ? String(data.actual_verified_count||0)+"/"+String(data.event_count||0)+" official"
    : "— · baseline pekan berbeda");
  const qsc=s.scenario_observation || {};
  fill("macroWeekendPath",(q.status==="STALE"?"DATA BTC STALE — ":"")+
    "BASE: "+(qsc.base||"—")+"  BULL: "+(qsc.bull||"—")+
    "  BEAR: "+(qsc.bear||"—")+
    "  Aturan: "+(qsc.invalidation||"—"));
  const c=s.review_macro || (s.week_review==="2026-10-19/2026-10-25" ? s.w43_macro : null) || {};
  fill("macroWeekendW43","Labor: "+(c.macro_cluster?.labor||"—")+
    " · Konsumen: "+(c.macro_cluster?.consumer||"—")+
    " · Inflasi: "+(c.macro_cluster?.inflation||"—")+
    " · Consistency: "+(c.macro_cluster?.consistency||"—")+
    ". Sentimen Michigan "+val(c.consumer_sentiment?.actual)+
    ", ekspektasi inflasi 1 tahun "+val(c.consumer_sentiment?.next_yr_inflation_pct)+"%.");
  const addRow=(table,items) => {
    if (!table)return;
    for(const values of items) {
      const tr=document.createElement("tr");
      for(const value of values) {
        const td=document.createElement("td");
        td.textContent=String(value ?? "—");tr.appendChild(td);
      }
      table.appendChild(tr);
    }
  };
  addRow(pmi,(c.pmis||[]).map(a=>[a.name,a.actual_reported,a.previous,
    a.consensus_reported??"UNAVAILABLE",a.status]));
  const calendar=s.preview_calendar ||
    (s.next_week_preview==="2026-10-26/2026-11-01" ? s.w44_calendar : null) || [];
  addRow(events,calendar.map(a=>[dateWib(a.wib),a.event,a.priority,a.source]));
}
function renderEtfFlow(data) {
  const flow = data?.institutional_flow || {};
  const item = flow.snapshot;
  const health = flow.source_check || {};
  const checkText = health.status === "DEGRADED"
    ? "Farside gagal diperiksa (" + (health.error_code || "SOURCE_ERROR") +
      ") · tetap menampilkan data perdagangan terakhir yang tervalidasi, BUKAN data live."
    : health.status === "HEALTHY"
      ? "Pemeriksaan sumber terakhir berhasil · tanggal perdagangan tetap mengikuti data Farside."
      : "Status pemeriksaan sumber terakhir belum diketahui; perhatikan tanggal data.";
  fill("macroEtfSourceHealth", checkText);
  fill("macroEtfStatus", flow.status || "UNAVAILABLE");
  const issuer = $("macroEtfIssuerRows"), history = $("macroEtfRecentRows");
  issuer.replaceChildren();
  history.replaceChildren();
  const windows = item?.period_comparison || {};
  const comparable = ["1d","5d","15d"].every(key =>
    windows[key] &&
    typeof windows[key].ibit_net_usdm === "number" && Number.isFinite(windows[key].ibit_net_usdm) &&
    typeof windows[key].all_etf_net_usdm === "number" && Number.isFinite(windows[key].all_etf_net_usdm));
  if (!item || !["AVAILABLE","STALE"].includes(flow.status) || !comparable) {
    for (const id of ["macroEtfTotal","macroEtfIbit","macroEtfOther","macroEtfClass",
                       "macroEtf5d","macroEtf15d","macroEtfIbit5d","macroEtfIbit15d"])
      fill(id, "—");
    fill("macroEtfDate", "Data Farside belum tersedia atau bukti tidak valid; tidak mengarang angka.");
    fill("macroEtfBtcConfirm", "Belum diverifikasi");
    fill("macroEtfCrosscheck", "Belum diverifikasi");
    fill("macroEtfInterpretation", "Status UNAVAILABLE: ETF flow belum dapat digunakan untuk evaluasi macro.");
    return;
  }
  const usd = value => typeof value === "number" && Number.isFinite(value)
    ? (value > 0 ? "+" : "") + fmt(value) + "M" : "—";
  const signed = (id, amount) => {
    fill(id, usd(amount));
    const cell = $(id);
    if (cell) {
      cell.classList.remove("etf-positive", "etf-negative");
      if (amount > 0) cell.classList.add("etf-positive");
      if (amount < 0) cell.classList.add("etf-negative");
    }
  };
  signed("macroEtfTotal", windows["1d"].all_etf_net_usdm);
  signed("macroEtfIbit", windows["1d"].ibit_net_usdm);
  signed("macroEtfOther", windows["1d"].non_ibit_net_usdm);
  signed("macroEtf5d", windows["5d"].all_etf_net_usdm);
  signed("macroEtfIbit5d", windows["5d"].ibit_net_usdm);
  signed("macroEtf15d", windows["15d"].all_etf_net_usdm);
  signed("macroEtfIbit15d", windows["15d"].ibit_net_usdm);
  fill("macroEtfClass", item.flow_class || "UNAVAILABLE");
  fill("macroEtfBtcConfirm", "Belum diverifikasi");
  fill("macroEtfCrosscheck", "Belum diverifikasi");
  fill("macroEtfDate", "Tanggal perdagangan: " + (item.as_of_trade_date || "—") +
    " · Source: Farside Investors · " + (item.data_age_calendar_days ?? "—") +
    " hari kalender lalu · " + (flow.status === "STALE" ? "DATA STALE" : "DATA RECENT") +
    " · Periode 15D: " + windows["15d"].start_trade_date + " s.d. " + windows["15d"].end_trade_date);
  let note = "";
  if (item.flow_class === "SELECTIVE_INFLOW")
    note = "IBIT positif tetapi ETF lain net outflow → SELECTIVE_INFLOW, belum broad accumulation.";
  else if (item.flow_class === "BROAD_INFLOW")
    note = "Total ETF positif dan di luar IBIT juga positif → BROAD_INFLOW (ETF only).";
  else if (item.flow_class === "BROAD_OUTFLOW")
    note = "ETF agregat negatif → BROAD_OUTFLOW. Belum otomatis BTC breakdown.";
  else
    note = "ETF aliran campuran → belum menunjukkan permintaan yang merata.";
  if (flow.status === "STALE") note = "DATA STALE — " + note;
  fill("macroEtfInterpretation", note + " Harga BTC, DXY/yield dan flow spot harus dikonfirmasi terpisah; tidak otomatis mengubah M1/M7.");
  const funds = item.issuer_net_usdm || {};
  for (const key of ["IBIT","FBTC","BITB","ARKB","BTCO","EZBC","BRRR","HODL","BTCW","MSBT","GBTC","BTC"]) {
    const tr = document.createElement("tr");
    appendText(tr, "td", key);
    appendText(tr, "td", usd(funds[key]));
    issuer.appendChild(tr);
  }
  const last = Array.isArray(item.history_15d) ? item.history_15d.slice(-5).reverse() : [];
  for (const value of last) {
    const tr = document.createElement("tr");
    appendText(tr, "td", value.date);
    appendText(tr, "td", usd(value.net_usdm));
    appendText(tr, "td", usd(value.ibit_usdm));
    history.appendChild(tr);
  }
}
function renderEtfHoldings(data) {
  const view=data?.etf_btc_holdings || {};
  const snap=view.snapshot;
  const rows=$("macroHoldingsRows");
  rows?.replaceChildren();
  fill("macroHoldingsStatus",view.status || "UNAVAILABLE");
  const btc=n => typeof n==="number" && Number.isFinite(n)
    ? fmt(n)+" BTC" : "—";
  const change=n => typeof n==="number" && Number.isFinite(n)
    ? (n>0?"+":"")+fmt(n)+" BTC" : "—";
  if (!snap || !["AVAILABLE","PARTIAL","STALE"].includes(view.status)) {
    for (const k of ["macroHoldingsIbit","macroHoldingsFbtc","macroHoldingsCoverage",
                      "macroHoldingsAll"]) fill(k,"—");
    fill("macroHoldingsFreshness","Belum tersedia sumber data holdings yang valid.");
    fill("macroHoldingsNotice","UNAVAILABLE — jangan menyalin angka screenshot sebagai data live.");
    if (rows) {const tr=document.createElement("tr"),td=document.createElement("td");
      td.colSpan=5;td.textContent="Data holdings belum tersedia.";
      tr.appendChild(td);rows.appendChild(tr);}
    return;
  }
  const items=Array.isArray(snap.rows)?snap.rows:[];
  const byTicker=key=>items.find(x=>x.ticker===key && typeof x.holdings_btc==="number");
  const ibit=byTicker("IBIT"),fbtc=byTicker("FBTC");
  fill("macroHoldingsIbit",ibit?btc(ibit.holdings_btc)+" · "+ibit.date:"—");
  fill("macroHoldingsFbtc",fbtc?btc(fbtc.holdings_btc)+" · "+fbtc.date:"—");
  fill("macroHoldingsCoverage",snap.coverage_count+"/"+snap.universe_count+" ETF AS");
  fill("macroHoldingsAll",snap.total_status==="COMPLETE_SAME_DATE"
    ? btc(snap.total_holdings_btc) : "UNAVAILABLE");
  fill("macroHoldingsFreshness","Sumber: kompilasi data penerbit · dibaca "+
    dateWib(snap.fetched_at_utc)+" · holdings bertanggal "+
    (snap.date_range?.earliest || "—")+" s.d. "+(snap.date_range?.latest || "—")+
    (view.status==="STALE"?" · STALE":""));
  // Present the existing immutable ETF universe, including unavailable
  // issuers. Missing evidence is never zero holdings or verified coverage.
  const universe=Array.isArray(snap.ticker_universe) && snap.ticker_universe.length===12
    && new Set(snap.ticker_universe).size===12
    ? snap.ticker_universe : items.map(item=>item.ticker);
  const indexed=new Map(items.filter(item=>item && typeof item.ticker==="string")
    .map(item=>[item.ticker,item]));
  for (const ticker of universe) {
    if (!rows)break;
    const item=indexed.get(ticker);
    const tr=document.createElement("tr");
    for (const label of [ticker,item?btc(item.holdings_btc):"—",
                         item?change(item.change_1d_btc):"—",
                         item?.date || "—",
                         item?(item.crosscheck || "NOT_CROSSCHECKED"):"SOURCE_UNAVAILABLE"]) {
      const td=document.createElement("td");td.textContent=label??"—";tr.appendChild(td);
    }
    rows.appendChild(tr);
  }
  const warning=snap.total_status!=="COMPLETE_SAME_DATE"
    ? "PARTIAL COVERAGE / MIXED DATES: hanya "+snap.coverage_count+" dari "+
      snap.universe_count+" ETF AS, tanggal penerbit berbeda. Total seluruh ETF tidak dihitung."
    : "Total seluruh ETF AS tersedia dari penerbit pada tanggal seragam.";
  fill("macroHoldingsNotice",(view.status==="STALE"?"DATA STALE — ":"")+warning+
    " Δ BTC 1D adalah perubahan holdings dari penyedia, BUKAN net flow USD / transaksi beli BTC. Tidak mengubah M1/M7 maupun sinyal trading.");
}
function renderEtfReaction(data) {
  const flow = data?.etf_btc_reaction || {};
  const snap = flow.snapshot;
  const table = $("macroReactionHistoricalRows");
  table.replaceChildren();
  fill("macroReactionStatus", flow.status || "UNAVAILABLE");
  const textValue = (id, value) => fill(id, value == null ? "—" : String(value));
  const pct = (v) => typeof v === "number" && Number.isFinite(v)
    ? (v > 0 ? "+" : "") + v.toFixed(2) + "%" : "—";
  const dollars = (v) => typeof v === "number" && Number.isFinite(v)
    ? "$" + fmt(v) : "—";
  const usd = (v) => typeof v === "number" && Number.isFinite(v)
    ? (v > 0 ? "+" : "") + fmt(v) : "—";
  for (const id of ["macroReactionIbitPattern","macroReactionTotalPattern",
    "macroReactionReference","macroReactionStart","macroReaction6h",
    "macroReaction24h","macroReaction48h","macroReaction72h"])
    textValue(id,"—");
  if (!snap || !["AVAILABLE","STALE"].includes(flow.status)) {
    for (const id of ["macroReactionCaseDate","macroReactionCaseFlow",
      "macroReactionCaseClose","macroReactionCaseHigh","macroReactionCaseLow",
      "macroReactionCaseDrawdown"]) fill(id,"—");
    fill("macroReactionCaseNote","Arsip belum tersedia.");
    fill("macroReactionArchiveSummary","Lihat arsip historis tersimpan (0 kasus)");
    $("macroReactionArchiveRows")?.replaceChildren();
    fill("macroReactionTime","Belum tersedia bukti observasi reaksi BTC.");
    fill("macroReactionNote","UNAVAILABLE: belum ada perbandingan source-backed; tidak ada sinyal.");
    const tr = document.createElement("tr"); const td = document.createElement("td");
    td.colSpan = 11; td.textContent = "Belum tersedia.";
    tr.appendChild(td); table.appendChild(tr);
    return;
  }
  textValue("macroReactionIbitPattern",snap.classification_latest?.ibit || "—");
  textValue("macroReactionTotalPattern",snap.classification_latest?.total || "—");
  textValue("macroReactionReference",dollars(snap.prospective?.reference_price_usdt));
  textValue("macroReactionStart",snap.prospective?.observation_started_utc
    ? dateWib(snap.prospective.observation_started_utc) : "—");
  fill("macroReactionTime","ETF tanggal perdagangan " + (snap.source_trade_date || "—") +
    " · BTC Binance spot · diperbarui " + dateWib(snap.computed_at_utc) +
    " · " + (flow.status === "STALE" ? "DATA STALE" : "VALIDATED"));
  for (const n of [6,24,48,72]) {
    const outcome=snap.prospective?.horizons?.[n+"h"];
    textValue("macroReaction"+n+"h",outcome?.status === "OBSERVED_CLOSED_1H"
      ? pct(outcome.return_pct) : outcome?.status || "—");
  }
  const history = Array.isArray(snap.historical_descriptive)
    ? snap.historical_descriptive.slice().reverse() : [];
  if (!history.length) {
    const tr=document.createElement("tr");const td=document.createElement("td");
    td.colSpan=11;td.textContent="BTC daily belum tersedia.";
    tr.appendChild(td);table.appendChild(tr);
  }
  for (const value of history) {
    const tr=document.createElement("tr");
    const cells=[
      value.trade_date,usd(value.ibit_usdm),value.ibit_pattern,
      usd(value.total_usdm),value.total_pattern,dollars(value.btc_close_utc),
      pct(value.btc_change_next?.["24h"]),pct(value.btc_change_next?.["48h"]),
      pct(value.btc_change_next?.["72h"]),pct(value.next_72h_high_pct),
      pct(value.next_72h_low_pct)
    ];
    for (const content of cells) {
      const td=document.createElement("td");
      td.textContent=content == null ? "—" : String(content);
      tr.appendChild(td);
    }
    table.appendChild(tr);
  }
  // Completed historical cases are retained independently from rolling 15D.
  const archive=Array.isArray(snap.historical_archive) ? snap.historical_archive : [];
  const featured=snap.featured_historical_case?.metrics || null;
  const baseFlow=featured ? usd(featured.ibit_usdm) + " / " + usd(featured.total_usdm) : "—";
  const highLabel=featured?.next_72h_high_usdt == null ? "—" :
    dollars(featured.next_72h_high_usdt) + " ("+pct(featured.next_72h_high_pct)+")";
  const lowLabel=featured?.next_72h_low_usdt == null ? "—" :
    dollars(featured.next_72h_low_usdt) + " ("+pct(featured.next_72h_low_pct)+")";
  textValue("macroReactionCaseDate",featured?.trade_date || "—");
  textValue("macroReactionCaseFlow",baseFlow);
  textValue("macroReactionCaseClose",dollars(featured?.btc_close_utc));
  textValue("macroReactionCaseHigh",highLabel);
  textValue("macroReactionCaseLow",lowLabel);
  textValue("macroReactionCaseDrawdown",pct(featured?.peak_to_later_trough_pct));
  fill("macroReactionCaseNote",featured
    ? "High: "+(featured.next_72h_high_day_utc || "—")+" UTC · Low: "+
      (featured.next_72h_low_day_utc || "—")+" UTC · perbandingan harga BTC dari penutupan UTC tanggal ETF. "+
      "Waktu publikasi Farside historis tidak tersedia; bukan return sesudah publikasi."
    : "Belum ada kejadian dengan 3 candle harian berikutnya yang selesai.");
  fill("macroReactionArchiveSummary","Lihat arsip historis tersimpan ("+archive.length+" kasus selesai)");
  const archiveTable=$("macroReactionArchiveRows");
  archiveTable?.replaceChildren();
  if (archiveTable && !archive.length) {
    const tr=document.createElement("tr"), td=document.createElement("td");
    td.colSpan=8;td.textContent="Belum ada kasus historis lengkap yang tersimpan.";
    tr.appendChild(td);archiveTable.appendChild(tr);
  }
  for (const record of archive) {
    if (!archiveTable || !record?.metrics) continue;
    const v=record.metrics,tr=document.createElement("tr");
    for (const val of [
      v.trade_date,usd(v.ibit_usdm),usd(v.total_usdm),dollars(v.btc_close_utc),
      dollars(v.next_72h_high_usdt),dollars(v.next_72h_low_usdt),
      pct(v.next_72h_high_pct),pct(v.next_72h_low_pct)
    ]) {
      const cell=document.createElement("td");cell.textContent=val ?? "—";tr.appendChild(cell);
    }
    archiveTable.appendChild(tr);
  }
  fill("macroReactionNote", "RETROSPECTIVE ≠ POST-PUBLICATION: tanggal perdagangan ETF berbeda dari timestamp laporan tersedia. " +
    "Pola agresif (>= US$250M/1 dari 2 hari) vs bertahap (3 dari 5 hari positif, tanpa hari >= US$250M) adalah heuristik riset, " +
    "bukan metode X Subs yang sudah diverifikasi. Tidak memberi authority trading.");
}
function renderEvents(rows) {
function macroDirectionLabel(value) {
  return {UP:"NAIK", DOWN:"TURUN", FLAT:"STABIL"}[String(value || "").toUpperCase()]
    || "ARAH BELUM TERSEDIA";
}
function macroEvaluationLabel(status) {
  return {
    DIRECTION_MATCH:"SESUAI", DIRECTION_MISMATCH:"MELESET",
    FORECAST_WITHIN_RANGE:"SESUAI", FORECAST_ABOVE_RANGE:"MELESET · di atas kisaran",
    FORECAST_BELOW_RANGE:"MELESET · di bawah kisaran",
    BELUM_BISA_DINILAI:"BELUM BISA DINILAI",
    WAIT_OFFICIAL:"MENUNGGU ACTUAL",
  }[status] || "BELUM BISA DINILAI";
}

  const table = $("macroEventRows");
  table.replaceChildren();
  if (!Array.isArray(rows) || !rows.length) {
    const tr = document.createElement("tr");
    const td = appendText(tr, "td", "Kalender Macro belum tersedia.");
    td.colSpan = 7;
    table.appendChild(tr);
    return;
  }
  rows.forEach(row => {
    const tr = document.createElement("tr");
    const f = row.forecast || {};
    const correction = row.correction || {};
    appendText(tr, "td", dateWib(row.release_time_wib));
    const name = document.createElement("td");
    appendText(name, "strong", row.event_name || row.event_id);
    appendText(name, "small", row.verification_status || "—");
    tr.appendChild(name);
    appendText(tr, "td", numberOrDash(f.previous));
    const consensus = document.createElement("td");
    appendText(consensus, "span", numberOrDash(f.consensus_reference));
    appendText(consensus, "small", f.exact_consensus_as_of_unverified
      ? "UNVERIFIED · waktu referensi belum terbukti sebelum rilis"
      : "Consensus terverifikasi");
    if (f.consensus_reference_publication_date) {
      appendText(consensus, "small", "As-of: " + String(f.consensus_reference_publication_date));
    }
    tr.appendChild(consensus);
    const forecast = document.createElement("td");
    const hasRange = f.low != null && f.high != null;
    appendText(forecast, "strong", macroDirectionLabel(f.expected_direction));
    appendText(forecast, "small", hasRange
      ? "Rentang: " + numberOrDash(f.low) + " – " + numberOrDash(f.high) + (f.unit ? " " + f.unit : "")
      : "Rentang: UNAVAILABLE");
    appendText(forecast, "small", "Confidence: " + String(f.confidence || "UNAVAILABLE"));
    if (f.forecast_created_at_utc) {
      appendText(forecast, "small", "Dibuat: " + dateWib(f.forecast_created_at_utc));
    }
    tr.appendChild(forecast);
    const reported = row.reported_actual?.status === "SECONDARY_REPORTED_NOT_OFFICIAL_M2"
      && row.reported_actual?.actual_verified === false
      && typeof row.reported_actual?.value === "number"
      ? row.reported_actual : null;
    appendText(tr, "td", correction.actual_verified === true ? fmt(correction.actual)
      : reported ? fmt(reported.value) + " · TERLAPOR"
      : correction.status === "SCHEDULED" ? "BELUM RILIS" : "WAIT_OFFICIAL",
      correction.actual_verified === true ? "good" : "warn");
    const status = document.createElement("td");
    appendText(status, "strong", correction.actual_verified === true ? "OFFICIAL ACTUAL"
      : reported ? "HASIL RILIS TERLAPOR · M2 BELUM VERIFIED"
      : correction.status === "SCHEDULED" ? "BELUM JADWAL RILIS" : "Menunggu hasil terverifikasi",
      correction.actual_verified === true ? "good" : "warn");
    if (correction.actual_verified === true) {
      const assessment = correction.forecast_assessment || {};
      appendText(status, "small", "Akurasi arah: " +
        macroEvaluationLabel(assessment.direction_status) +
        (assessment.actual_direction ? " · actual " +
         macroDirectionLabel(assessment.actual_direction) : ""));
      appendText(status, "small", "Akurasi rentang: " +
        macroEvaluationLabel(assessment.range_status || assessment.status));
      const assessmentLabels = {
        FORECAST_BELOW_RANGE: "Prediksi meleset: actual di bawah kisaran",
        FORECAST_ABOVE_RANGE: "Prediksi meleset: actual di atas kisaran",
        FORECAST_WITHIN_RANGE: "Prediksi masuk kisaran",
        UNVERIFIED_UNIT_MISMATCH: "Evaluasi ditunda: satuan angka berbeda",
        UNVERIFIED_NUMERIC_OR_RANGE: "Evaluasi ditunda: kisaran tidak valid",
        BELUM_BISA_DINILAI: "Forecast awal tidak tersedia/terverifikasi sebelum rilis"
      };
      if (assessmentLabels[assessment.status]) {
        appendText(status, "small", assessmentLabels[assessment.status] +
          (typeof assessment.miss_from_range === "number" && assessment.miss_from_range !== 0
            ? " · Selisih batas " + fmt(assessment.miss_from_range) : ""),
          assessment.status.startsWith("FORECAST_") && assessment.status !== "FORECAST_WITHIN_RANGE"
            ? "warn" : "good");
      }
      appendText(status, "small", "Surprise consensus M2: " + (correction.surprise_class || "UNAVAILABLE"));
      appendText(status, "small", "Sumber: " + (correction.source?.publisher || "—"));
      appendText(status, "small", "Diterima: " + dateWib(correction.observed_at));
    } else if (reported) {
      appendText(status, "small", "Sumber sekunder: Reuters & Trading Economics · 23 Okt 2026.");
      appendText(status, "small", reported.forecast_range_assessment === "WITHIN_FROZEN_M1_RANGE"
        ? "Hasil terlapor masuk kisaran forecast awal." : "Hasil terlapor di luar kisaran forecast awal.");
      appendText(status, "small", "Belum terverifikasi langsung dari penerbit S&P Global. M2 tetap WAIT_OFFICIAL (4/6).");
      appendText(status, "small", "Bukan official actual; akurasi arah dan rentang belum bisa dinilai.");
    } else {
      appendText(status, "small", "Prediksi awal tidak diubah.");
    }
    tr.appendChild(status);
    table.appendChild(tr);
  });
}
function renderDaily(rows) {
  const div = $("macroDaily");
  div.replaceChildren();
  if (!rows?.length) { appendText(div, "p", "Roadmap harian belum tersedia."); return; }
  rows.forEach(row => {
    const card = document.createElement("article");
    card.className = "day";
    appendText(card, "h3", row.day || "Hari");
    [["BASE", row.base], ["BULL", row.bull], ["BEAR", row.bear]].forEach(([label, value]) => {
      if (value == null) return;
      const p = document.createElement("p");
      appendText(p, "b", label + " → ");
      p.appendChild(document.createTextNode(asText(value)));
      card.appendChild(p);
    });
    div.appendChild(card);
  });
}
function renderRevision(data) {
  const el = $("macroRevision");
  el.replaceChildren();
  const revision = data.revision;
  if (!revision) {
    appendText(el, "strong", "Belum ada revisi M7 untuk minggu ini.");
    appendText(el, "p", "Actual resmi yang masuk akan tampil di tabel. Evaluasi KEEP / MINOR_REVISE / REBASE / FAILED membutuhkan bukti rilis dan reaksi pasar.");
    return;
  }
  appendText(el, "strong", "M7 " + revision.path_status + " · revisi #" + revision.revision_number);
  appendText(el, "p", asText(revision.reasoning_summary));
  appendText(el, "p", "Waktu: " + dateWib(revision.generated_at) + " · Alasan: " + fmt(revision.rebase_reason));
  if (revision.overrides && Object.keys(revision.overrides).length) {
    appendText(el, "p", "Koreksi jalur: " + Object.entries(revision.overrides).map(([key,val]) => key + " " + asText(val)).join(" · "));
  }
}
function render(data) {
  if (!data || data.model !== "SPOT_V4_MACRO_ROADMAP_PRESENTATION_V1"
      || data.decision_authority !== "NONE" || data.execution_effect !== "NONE"
      || data.ready_effect !== "NONE" || data.presentation_only !== true) {
    throw new Error("MACRO_READ_MODEL_INVALID");
  }
  const macroInactive = data.status === "STALE" || data.status === "OUTSIDE_BASELINE_WEEK";
  fill("macroStatus", macroInactive ? "NONAKTIF · " + data.status : data.status);
  const inactiveBanner = $("macroInactiveBanner");
  if (inactiveBanner) {
    inactiveBanner.hidden = !macroInactive;
    inactiveBanner.textContent = macroInactive
      ? "MACRO NONAKTIF — baseline " + (data.week_id || "—") + " di luar minggu berjalan. Konteks macro tidak dipakai untuk keputusan harian sampai unit macro dijadwalkan ulang."
      : "";
  }
  const base = data.baseline;
  if (!base) {
    fill("macroMessage", "Macro belum tersedia: " + (data.reason || "Tidak ada baseline untuk minggu ini."));
    fill("macroWeek", data.week_id || "—");
    fill("macroConfidence", "—");
    fill("baselineId", "—");
    fill("btcAtForecast", "—");
    fill("actualCount", "0");
    fill("eventsCount", "0 event");
    renderToday({daily_today: null});
    renderEtfFlow({institutional_flow: null});
    renderEvents([]);
    renderDaily([]);
    renderRevision({revision:null});
    return;
  }
  fill("macroWeek", base.week_id);
  fill("macroConfidence", "Confidence " + (base.confidence || "UNAVAILABLE"));
  fill("baselineId", base.baseline_id);
  const price = base.btc_snapshot?.btc_usdt_as_of_snapshot ?? base.btc_snapshot?.btc_usdt ?? base.btc_snapshot?.price;
  fill("btcAtForecast", price == null ? "—" : "$" + fmt(price));
  fill("actualCount", String(data.actual_verified_count || 0) + " / " + String(data.event_count || 0));
  fill("eventsCount", (data.event_count || 0) + " event");
  const evidence=base.completeness || {};
  const sourceGaps=[
    ["calendar","kalender"],["consensus","consensus"],
    ["historical_macro_series","seri historis"],["rates_dxy","rates/DXY"],
    ["liquidity","likuiditas"],["institutional_flow","ETF/institusi"],
    ["weekend","event akhir pekan"]
  ].filter(([key])=>!["VERIFIED","COMPLETE","AVAILABLE","CALENDAR_VERIFIED"].includes(evidence[key]));
  const missingText=sourceGaps.length
    ? " · Bukti belum lengkap: "+sourceGaps.slice(0,4).map(([key,label])=>label+"="+(evidence[key]||"UNAVAILABLE")).join("; ")+
      (sourceGaps.length>4?"; +"+(sourceGaps.length-4)+" lain":"")
    : "";
  fill("macroMessage",
    (base.source_complete===true
      ? "Sumber baseline M1 terverifikasi lengkap saat dibekukan."
      : "Sumber baseline M1 PARTIAL/UNATTESTED (bukan data live).")+
    " Gate: "+(evidence.source_gate||"UNVERIFIED")+
    " · Confidence: "+(base.confidence||"UNAVAILABLE")+
    " · Snapshot dibuat "+dateWib(base.generated_at_wib)+missingText+
    ". Refresh Web tidak memperbarui data pasar atau baseline M1.");
  // Show the frozen BTC BASE direction as declared, never infer it from price.
  const baseDirection = {UP:"NAIK", DOWN:"TURUN", SIDEWAYS:"SIDEWAYS"}[
    String(base.base_direction || "").toUpperCase()] || "UNAVAILABLE";
  fill("basePaths", "Arah BASE: " + baseDirection + " · " + asText(base.base_path));
  fill("bullPaths", asText(base.bull_path));
  fill("bearPaths", asText(base.bear_path));
  fill("bullSwitch", base.bull_switch == null ? "—" : "$" + fmt(base.bull_switch));
  fill("bearSwitch", base.bear_switch == null ? "—" : "$" + fmt(base.bear_switch));
  fill("supportResistance", "Support: " + asText(base.support) + " · Resistance: " + asText(base.resistance));
  renderToday(data);
  renderWallStreet(data);
  renderMacroWeekend(data);
  renderEtfFlow(data);
  renderEtfHoldings(data);
  renderEtfReaction(data);
  renderEvents(data.events);
  renderDaily(data.daily_paths);
  renderRevision(data);
}
let fetching = false;
async function refresh() {
  if (fetching) return;
  fetching = true;
  const button = $("refreshMacro");
  if (button) button.disabled = true;
  try {
    const response = await fetch("/api/v3/macro-roadmap", {cache:"no-store"});
    const data = await response.json();
    if (!response.ok) throw new Error(data.reason || "HTTP_" + response.status);
    render(data);
    fill("refreshTime", dateWib(data.read_at_utc || new Date().toISOString()));
  } catch (error) {
    fill("macroStatus", "UNAVAILABLE");
    fill("macroMessage", "Gagal membaca forecast Macro dari VPS: " + String(error?.message || error));
  } finally {
    fetching = false;
    if (button) button.disabled = false;
  }
}
$("refreshMacro")?.addEventListener("click", refresh);
refresh();
setInterval(refresh, 30000);
