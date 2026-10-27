/* M5 read-only: inline Macro BTC summary. Full roadmap remains at /macro.
   Same-origin M1/M2/M7 GET contract; presentation only, no trading writers. */
(() => {
  "use strict";
  const panel = document.getElementById("macroSummaryDialog");
  const refresh = document.getElementById("macroSummaryRefreshBtn");
  if (!panel || !refresh) return;

  let timer = null;
  let revision = 0;
  const node = (id) => document.getElementById(id);
  const write = (id, value) => {
    const target = node(id);
    if (target) target.textContent = value == null || value === "" ? "—" : String(value);
  };
  const asText = (raw) => {
    if (Array.isArray(raw)) return raw.map(asText).filter(v => v !== "—").join(" · ") || "—";
    if (raw && typeof raw === "object") return Object.values(raw).map(asText).join(" · ") || "—";
    return raw == null || raw === "" ? "—" : String(raw);
  };
  const formatNumber = (value) => typeof value === "number" && Number.isFinite(value)
    ? new Intl.NumberFormat("id-ID", {maximumFractionDigits: 3}).format(value) : "—";
  const formatWib = (value) => {
    const d = new Date(value || "");
    if (!Number.isFinite(d.getTime())) return "Waktu belum tersedia";
    return new Intl.DateTimeFormat("id-ID", {
      timeZone: "Asia/Jakarta", weekday: "short", day: "numeric",
      month: "short", hour: "2-digit", minute: "2-digit"
    }).format(d) + " WIB";
  };
  const add = (parent, tag, value, className) => {
    const el = document.createElement(tag);
    el.textContent = value == null ? "—" : String(value);
    if (className) el.className = className;
    parent.appendChild(el);
    return el;
  };
  function renderToday(data) {
    const day = data?.daily_today || {};
    const snapshot = day.snapshot;
    if (!snapshot || day.status !== "PUBLISHED") {
      write("macroSummaryDailyStatus", "Belum tersedia · " + (day.status || "NOT_PUBLISHED"));
      write("macroSummaryDailyBase", "Menunggu snapshot pukul 07.00 WIB.");
      write("macroSummaryDailyBull", "Menunggu sumber.");
      write("macroSummaryDailyBear", "Menunggu sumber.");
      write("macroSummaryDailyMeta", "Skenario mingguan tetap berlaku sebagai peta awal.");
      write("macroSummaryDailyPost", "Belum ada evaluasi pasca-rilis harian.");
      return;
    }
    write("macroSummaryDailyStatus", snapshot.date_wib + " · " +
      (snapshot.capture_timing === "ON_TIME" ? "Snapshot 07.00 WIB" : "Rekonstruksi dari candle 07.00 WIB"));
    write("macroSummaryDailyBase", asText(snapshot.base));
    write("macroSummaryDailyBull", asText(snapshot.bull));
    write("macroSummaryDailyBear", asText(snapshot.bear));
    write("macroSummaryDailyMeta", "BTC D1 close $" + formatNumber(snapshot.last_closed_btc) +
      " · cutoff " + formatWib(snapshot.cutoff_utc) + " · DXY/yield/flow belum diverifikasi.");
    const post = day.post_release || {};
    const actuals = Array.isArray(post.events) ? post.events : [];
    let status = "Pasca-rilis: " + asText(post.status || "NO_NEW_OFFICIAL_EVENT") + ".";
    if (actuals.length) {
      status += " " + actuals.map(e => (e.event_name || e.event_id || "Event") +
        " actual " + formatNumber(e.actual)).join(" · ") + ".";
    }
    if (post.status === "WAIT_MARKET_REACTION") status += " Menunggu M3 dan M7 untuk revisi jalur.";
    if (post.status === "M7_REVISION_PUBLISHED") status += " Koreksi M7 " + asText(post.revision_status) + ".";
    write("macroSummaryDailyPost", status);
  }
  function renderMacroWeekend(data) {
    const w=data?.macro_weekend_update || {},s=w.snapshot;
    const price=n=>typeof n==="number" && Number.isFinite(n)?"$"+formatNumber(n):"—";
    if (!s || !["AVAILABLE","STALE"].includes(w.status)){
      write("macroSummaryWeekendDate","Paket review/preview belum tersedia.");
      for (const id of ["macroSummaryWeekendBtc","macroSummaryWeekendBear",
                        "macroSummaryWeekendActuals","macroSummaryWeekendFomc"])write(id,"—");
      write("macroSummaryWeekendNote","UNAVAILABLE · M1 tetap asli.");
      return;
    }
    write("macroSummaryWeekendDate","Review "+(s.week_review||"—")+
      " → Preview "+(s.next_week_preview||"—")+
      (w.status==="STALE"?" · DATA HISTORIS / STALE":""));
    write("macroSummaryWeekendBtc",price(s.btc_snapshot?.spot_price_usdt));
    write("macroSummaryWeekendBear",price((s.btc_snapshot?.support_key||[])[0]));
    write("macroSummaryWeekendActuals",data?.baseline?.week_id===s.week_review
      ? String(data.actual_verified_count||0)+"/"+String(data.event_count||0)
      : "— · beda pekan");
    const calendar=s.preview_calendar ||
      (s.next_week_preview==="2026-10-26/2026-11-01" ? s.w44_calendar : null) || [];
    const fomc=calendar.find(event=>/FOMC/i.test(event.event||""));
    const high=calendar.filter(event=>/GDP|PCE/i.test(event.event||""));
    write("macroSummaryWeekendFomc",fomc?formatWib(fomc.wib):"—");
    write("macroSummaryWeekendNote",
      (high.length?high.map(event=>event.event+": "+formatWib(event.wib)).join(" · ")
        :"Kalender GDP/PCE belum terverifikasi")+
      ". PMI sekunder bukan M2 resmi. "+
      (w.status==="STALE"?"Ini arsip, bukan informasi live. ":"")+
      "Tidak mengubah M1/M7. Detail di /macro.");
  }
  function renderWallStreet(data) {
    const flow=data?.btc_wallstreet_session || {};
    const snap=flow.snapshot;
    const pct=v => typeof v==="number" && Number.isFinite(v)
      ? (v>0?"+":"")+v.toFixed(2)+"%" : "—";
    if (!snap || !["AVAILABLE","STALE"].includes(flow.status)) {
      for (const id of ["macroSummaryUsBtcPre","macroSummaryUsSp",
                        "macroSummaryUsNq","macroSummaryUsBtcAfter"]) write(id,"—");
      write("macroSummaryUsSession","Data sesi saham AS belum lengkap.");
      write("macroSummaryUsNote","UNAVAILABLE · tidak dapat menyimpulkan urutan pergerakan.");
      return;
    }
    write("macroSummaryUsSession","Sesi "+snap.us_session_date+
      " · buka "+formatWib(snap.wallstreet_open_utc)+
      (flow.status==="STALE"?" · STALE":""));
    write("macroSummaryUsBtcPre",pct(snap.btc_preopen_change_pct));
    write("macroSummaryUsSp",pct(snap.index_session?.sp500?.regular_session_change_pct));
    write("macroSummaryUsNq",pct(snap.index_session?.nasdaq?.regular_session_change_pct));
    write("macroSummaryUsBtcAfter",pct(snap.btc_after_open_min?.from_us_open_pct));
    write("macroSummaryUsNote",snap.btc_weak_before_us_open
      ? "BTC melemah sebelum cash open AS; saham/futures lain mungkin sudah bergerak. Bukan sinyal entry."
      : "Belum ada pelemahan BTC pra-pembukaan AS sesuai ambang riset. Bukan sinyal entry.");
  }
  function renderEtfFlow(data) {
    const flow = data?.institutional_flow || {};
    const item = flow.snapshot;
    const health = flow.source_check || {};
    write("macroSummaryEtfHealth", health.status === "DEGRADED"
      ? "Farside sedang gagal diperiksa (" + (health.error_code || "SOURCE_ERROR") +
        "); nilai di bawah adalah data terakhir valid, bukan live."
      : health.status === "HEALTHY"
        ? "Pemeriksaan sumber berhasil; angka sesuai tanggal perdagangan."
        : "Status pemeriksaan sumber belum terverifikasi; cek tanggal perdagangan.");
    const windows = item?.period_comparison || {};
    const comparable = ["1d","5d","15d"].every(key =>
      windows[key] &&
      typeof windows[key].ibit_net_usdm === "number" && Number.isFinite(windows[key].ibit_net_usdm) &&
      typeof windows[key].all_etf_net_usdm === "number" && Number.isFinite(windows[key].all_etf_net_usdm));
    if (!item || !["AVAILABLE","STALE"].includes(flow.status) || !comparable) {
      write("macroSummaryEtfDate", "Data Farside belum tersedia atau perbandingan tidak lengkap.");
      for (const id of ["macroSummaryEtfTotal","macroSummaryEtfIbit",
                         "macroSummaryEtfTotal5d","macroSummaryEtfIbit5d",
                         "macroSummaryEtfTotal15d","macroSummaryEtfIbit15d",
                         "macroSummaryEtfOther"]) write(id, "—");
      write("macroSummaryEtfStatus", "ETF UNAVAILABLE; jangan menarik kesimpulan.");
      return;
    }
    const usd = v => typeof v === "number" && Number.isFinite(v)
      ? (v > 0 ? "+" : "") + formatNumber(v) + "M" : "—";
    write("macroSummaryEtfDate", "Data: " + item.as_of_trade_date +
      " · Farside · " + (flow.status === "STALE" ? "STALE" : "RECENT") +
      " · 15D: " + windows["15d"].start_trade_date + "–" + windows["15d"].end_trade_date);
    const signed = (id, amount) => {
      write(id, usd(amount));
      const cell = node(id);
      if (cell) {
        cell.classList.remove("etf-positive", "etf-negative");
        if (amount > 0) cell.classList.add("etf-positive");
        if (amount < 0) cell.classList.add("etf-negative");
      }
    };
    signed("macroSummaryEtfTotal", windows["1d"].all_etf_net_usdm);
    signed("macroSummaryEtfIbit", windows["1d"].ibit_net_usdm);
    signed("macroSummaryEtfTotal5d", windows["5d"].all_etf_net_usdm);
    signed("macroSummaryEtfIbit5d", windows["5d"].ibit_net_usdm);
    signed("macroSummaryEtfTotal15d", windows["15d"].all_etf_net_usdm);
    signed("macroSummaryEtfIbit15d", windows["15d"].ibit_net_usdm);
    signed("macroSummaryEtfOther", windows["1d"].non_ibit_net_usdm);
    write("macroSummaryEtfStatus", (flow.status === "STALE" ? "STALE · " : "") +
      (item.flow_class || "UNAVAILABLE") +
      " · BlackRock 15D " + usd(windows["15d"].ibit_net_usdm) +
      " vs semua ETF 15D " + usd(windows["15d"].all_etf_net_usdm) +
      " · BTC belum konfirmasi; bukan sinyal entry.");
  }
  function renderEtfHoldings(data) {
    const view=data?.etf_btc_holdings || {};
    const snap=view.snapshot;
    const btc=n => typeof n==="number" && Number.isFinite(n)
      ? formatNumber(n)+" BTC" : "—";
    if (!snap || !["AVAILABLE","PARTIAL","STALE"].includes(view.status)) {
      write("macroSummaryHoldingsDate","BTC Holdings belum tersedia.");
      for (const id of ["macroSummaryHoldingsIbit","macroSummaryHoldingsFbtc",
                        "macroSummaryHoldingsCoverage"]) write(id,"—");
      write("macroSummaryHoldingsStatus","UNAVAILABLE · tidak sama dengan net flow USD.");
      return;
    }
    const rows=Array.isArray(snap.rows)?snap.rows:[];
    const find=t=>rows.find(x=>x.ticker===t && typeof x.holdings_btc==="number");
    const ibit=find("IBIT"),fbtc=find("FBTC");
    write("macroSummaryHoldingsIbit",ibit?btc(ibit.holdings_btc):"—");
    write("macroSummaryHoldingsFbtc",fbtc?btc(fbtc.holdings_btc):"—");
    write("macroSummaryHoldingsCoverage",snap.coverage_count+"/"+snap.universe_count);
    write("macroSummaryHoldingsDate","Holdings tanggal: "+
      (snap.date_range?.earliest || "—")+" – "+(snap.date_range?.latest || "—")+
      (view.status==="STALE"?" · STALE":""));
    write("macroSummaryHoldingsStatus",snap.total_status==="COMPLETE_SAME_DATE"
      ? "Total ETF AS: "+btc(snap.total_holdings_btc)
      : "Total ETF AS: UNAVAILABLE (penerbit/tanggal belum lengkap). Rincian di /macro.");
  }
  function renderEtfReaction(data) {
    const x=data?.etf_btc_reaction || {};
    const s=x.snapshot;
    if (!s || !["AVAILABLE","STALE"].includes(x.status)) {
      write("macroSummaryReactionDate","Reaksi ETF belum tersedia.");
      write("macroSummaryReactionIbit","—");
      write("macroSummaryReactionTotal","—");
      write("macroSummaryReaction6h","—");
      write("macroSummaryReactionOther","Data source-backed belum tersedia.");
      return;
    }
    const fmtPct=v => typeof v==="number" && Number.isFinite(v)
      ? (v>0?"+":"")+v.toFixed(2)+"%" : "—";
    const outcome=n => {
      const data=s.prospective?.horizons?.[n+"h"];
      return data?.status==="OBSERVED_CLOSED_1H" ? fmtPct(data.return_pct)
        : data?.status || "—";
    };
    write("macroSummaryReactionDate","Flow: "+s.source_trade_date+
      " · Tracker sejak "+formatWib(s.prospective?.observation_started_utc)+
      (x.status==="STALE"?" · STALE":""));
    write("macroSummaryReactionIbit",s.classification_latest?.ibit || "—");
    write("macroSummaryReactionTotal",s.classification_latest?.total || "—");
    write("macroSummaryReaction6h",outcome(6));
    write("macroSummaryReactionOther","24 jam: "+outcome(24)+" · 48 jam: "+outcome(48)+
      " · 72 jam: "+outcome(72)+" · POST TRACKER OBSERVATION; bukan jam publikasi ETF.");
  }
  function renderEvents(data) {
    const list = node("macroSummaryEvents");
    list.replaceChildren();
    const now = Date.now();
    const events = (Array.isArray(data.events) ? data.events : []).filter(x => x && x.release_time_wib);
    // Preserve both pending and recent official releases; do not infer actual from forecast.
    const past = events.filter(x => Date.parse(x.release_time_wib) < now);
    const future = events.filter(x => Date.parse(x.release_time_wib) >= now);
    const recent = past.slice(-2);
    const coming = future.slice(0, 3);
    const chosen = [...recent, ...coming].slice(0, 5);
    if (!chosen.length) {
      add(list, "li", "Kalender event belum tersedia.", "macro-mini-empty");
      return;
    }
    chosen.forEach((row) => {
      const li = document.createElement("li");
      const heading = add(li, "strong", row.event_name || row.event_id);
      heading.className = "macro-mini-event-name";
      add(li, "span", formatWib(row.release_time_wib), "macro-mini-event-time");
      const f = row.forecast || {};
      add(li, "small", "Prediksi awal: " + formatNumber(f.low) + "–" +
        formatNumber(f.high) + (f.unit ? " " + f.unit : ""), "macro-mini-event-forecast");
      const actual = row.correction || {};
      const report=row.reported_actual?.status === "SECONDARY_REPORTED_NOT_OFFICIAL_M2"
        && row.reported_actual?.actual_verified === false
        && typeof row.reported_actual?.value === "number" ? row.reported_actual : null;
      const label = actual.actual_verified === true
        ? "Actual resmi: " + asText(actual.actual) + " · " + asText(actual.surprise_class)
        : report ? "Rilis terlapor: " + asText(report.value) + " · M2 WAIT_OFFICIAL"
        : "Actual: WAIT_OFFICIAL";
      add(li, "small", label,
        actual.actual_verified === true ? "macro-mini-verified" : "macro-mini-pending");
      const assessment = actual.forecast_assessment || {};
      if (assessment.status === "FORECAST_BELOW_RANGE" || assessment.status === "FORECAST_ABOVE_RANGE") {
        add(li, "small", "Prediksi meleset dari kisaran · " +
          (assessment.status === "FORECAST_BELOW_RANGE" ? "di bawah" : "di atas") +
          " · selisih batas: " + formatNumber(assessment.miss_from_range), "macro-mini-forecast-miss");
      } else if (assessment.status === "FORECAST_WITHIN_RANGE") {
        add(li, "small", "Prediksi masuk kisaran awal.", "macro-mini-verified");
      }
      list.appendChild(li);
    });
  }
  function render(data) {
    if (data?.model !== "SPOT_V4_MACRO_ROADMAP_PRESENTATION_V1" ||
        data?.decision_authority !== "NONE" ||
        data?.ready_effect !== "NONE" ||
        data?.execution_effect !== "NONE" ||
        data?.presentation_only !== true) {
      throw new Error("MODEL_MACRO_TIDAK_VALID");
    }
    write("macroSummaryStatus", data.status || "UNAVAILABLE");
    const baseline = data.baseline;
    if (!baseline) {
      renderMacroWeekend(data);
      renderWallStreet(data);
      renderEtfFlow(data);
      renderEtfHoldings(data);
      renderEtfReaction(data);
      renderToday(data);
      write("macroSummaryWeek", data.week_id || "—");
      write("macroSummaryConfidence", "—");
      write("macroSummaryBtc", "—");
      write("macroSummaryBullSwitch", "—");
      write("macroSummaryBearSwitch", "—");
      write("macroSummaryBase", "Baseline belum tersedia.");
      write("macroSummaryBull", "Menunggu sumber.");
      write("macroSummaryBear", "Menunggu sumber.");
      write("macroSummaryUpdated", data.reason || "Baseline belum valid.");
      write("macroSummaryRevision", "Belum ada koreksi valid.");
      write("macroSummaryActualCount", "0 actual terverifikasi");
      node("macroSummaryEvents").replaceChildren();
      return;
    }
    write("macroSummaryWeek", baseline.week_id);
    write("macroSummaryConfidence", "Confidence " + (baseline.confidence || "UNAVAILABLE"));
    const snapshot = baseline.btc_snapshot || {};
    const btc = snapshot.btc_usdt_as_of_snapshot ?? snapshot.btc_usdt ?? snapshot.price;
    write("macroSummaryBtc", btc == null ? "—" : "$" + formatNumber(btc));
    write("macroSummaryBullSwitch", baseline.bull_switch == null
      ? "—" : "$" + formatNumber(baseline.bull_switch));
    write("macroSummaryBearSwitch", baseline.bear_switch == null
      ? "—" : "$" + formatNumber(baseline.bear_switch));
    write("macroSummaryBase", asText(baseline.base_path));
    write("macroSummaryBull", asText(baseline.bull_path));
    write("macroSummaryBear", asText(baseline.bear_path));
    write("macroSummaryActualCount", String(data.actual_verified_count || 0) +
      "/" + String(data.event_count || 0) + " actual terverifikasi");
    write("macroSummaryUpdated", "Dibaca: " + formatWib(data.read_at_utc));
    const rev = data.revision;
    write("macroSummaryRevision", rev
      ? (String(rev.path_status || "REVIEW") + " · " +
         asText(rev.rebase_reason || rev.reasoning_summary || "Revisi M7 tersedia"))
      : "Belum ada koreksi M7 untuk minggu ini. Forecast awal tetap disimpan.");
    renderToday(data);
    renderMacroWeekend(data);
    renderWallStreet(data);
    renderEtfFlow(data);
    renderEtfHoldings(data);
    renderEtfReaction(data);
    renderEvents(data);
  }

  async function load() {
    const current = ++revision;
    refresh.disabled = true;
    write("macroSummaryUpdated", "Membaca sumber Macro…");
    try {
      const result = await fetch("/api/v3/macro-roadmap", {cache: "no-store"});
      if (!result.ok) throw new Error("HTTP_" + result.status);
      const data = await result.json();
      if (current !== revision || !panel.isConnected) return;
      render(data);
    } catch (err) {
      if (current !== revision || !panel.isConnected) return;
      write("macroSummaryStatus", "UNAVAILABLE");
      write("macroSummaryUpdated", "Data Macro belum dapat dibaca: " +
        String(err?.message || err));
    } finally {
      if (current === revision) refresh.disabled = false;
    }
  }

  refresh.addEventListener("click", () => { void load(); });
  // Keep data dynamic without requiring a modal trigger; avoid hidden-tab polling.
  void load();
  timer = setInterval(() => {
    if (!document.hidden && panel.isConnected) void load();
  }, 60000);
})();
