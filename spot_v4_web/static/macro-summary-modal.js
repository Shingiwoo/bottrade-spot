/* M5 read-only: small live-monitor modal. Full forecast remains at /macro.
   Exactly the same same-origin M1/M2/M7 GET contract; no writers or trading. */
(() => {
  "use strict";
  const dialog = document.getElementById("macroSummaryDialog");
  const trigger = document.getElementById("macroSummaryBtn");
  const close = document.getElementById("macroSummaryCloseBtn");
  const refresh = document.getElementById("macroSummaryRefreshBtn");
  if (!dialog || !trigger || !close || !refresh) return;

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
  function renderEtfFlow(data) {
    const flow = data?.institutional_flow || {};
    const item = flow.snapshot;
    if (!item || !["AVAILABLE","STALE"].includes(flow.status)) {
      write("macroSummaryEtfDate", "Data Farside belum tersedia.");
      write("macroSummaryEtfTotal", "—");
      write("macroSummaryEtfIbit", "—");
      write("macroSummaryEtfOther", "—");
      write("macroSummaryEtfStatus", "ETF UNAVAILABLE; jangan menarik kesimpulan.");
      return;
    }
    const usd = v => typeof v === "number" && Number.isFinite(v)
      ? (v > 0 ? "+" : "") + formatNumber(v) + "M" : "—";
    write("macroSummaryEtfDate", "Data: " + item.as_of_trade_date +
      " · Farside · " + (flow.status === "STALE" ? "STALE" : "RECENT"));
    write("macroSummaryEtfTotal", usd(item.total_net_usdm));
    write("macroSummaryEtfIbit", usd(item.ibit_net_usdm));
    write("macroSummaryEtfOther", usd(item.non_ibit_net_usdm));
    write("macroSummaryEtfStatus", (item.flow_class || "UNAVAILABLE") +
      " · 5D " + usd(item.net_5d_usdm) + " · 15D " + usd(item.net_15d_usdm) +
      " · Harga BTC belum konfirmasi; bukan sinyal entry.");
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
      const label = actual.actual_verified === true
        ? "Actual resmi: " + asText(actual.actual) + " · " + asText(actual.surprise_class)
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
      renderEtfFlow(data);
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
    renderEtfFlow(data);
    renderEvents(data);
  }

  async function load() {
    if (!dialog.open) return;
    const current = ++revision;
    refresh.disabled = true;
    write("macroSummaryUpdated", "Membaca sumber Macro…");
    try {
      const result = await fetch("/api/v3/macro-roadmap", {cache: "no-store"});
      if (!result.ok) throw new Error("HTTP_" + result.status);
      const data = await result.json();
      if (!dialog.open || current !== revision) return;
      render(data);
    } catch (err) {
      if (!dialog.open || current !== revision) return;
      write("macroSummaryStatus", "UNAVAILABLE");
      write("macroSummaryUpdated", "Data Macro belum dapat dibaca: " +
        String(err?.message || err));
    } finally {
      if (dialog.open && current === revision) refresh.disabled = false;
    }
  }
  trigger.addEventListener("click", () => {
    if (dialog.open) return;
    dialog.showModal();
    void load();
    if (timer === null) timer = setInterval(() => {
      if (dialog.open && !document.hidden) void load();
    }, 30000);
  });
  close.addEventListener("click", () => dialog.close());
  refresh.addEventListener("click", () => { void load(); });
  dialog.addEventListener("click", (event) => {
    if (event.target === dialog) dialog.close();
  });
  dialog.addEventListener("close", () => {
    revision++;
    if (timer !== null) clearInterval(timer);
    timer = null;
    refresh.disabled = false;
    trigger.focus();
  });
})();
