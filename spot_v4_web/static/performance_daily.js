"use strict";
// Performance R3: private read-only calendar-day activity, sourced ONLY from R2.
// No local KPI calculation, no trading or historical EOD-status inference.
(() => {
  const daily = id => document.getElementById(id);
  const MODEL = "SPOT_V4_WEB_PERFORMANCE_DAILY_ACTIVITY_V1";
  const EVENT_LABELS = {
    SIGNAL_ISSUED: "Sinyal diterbitkan",
    PAPER_FILLED: "Entry PAPER terisi",
    TP1_QUALIFIED: "TP1 memenuhi kualifikasi",
    TP1_OBSERVED_UNQUALIFIED: "TP1 teramati, belum terverifikasi",
    INVALIDATED: "Sinyal diinvalidasi"
  };
  const LANE_LABELS = {
    FAST: "Scalping", MEDIUM: "Day Trading", SWING: "Swing Trading",
    UNCLASSIFIED: "Belum diklasifikasi"
  };
  const METRICS = [
    ["performanceDailyIssued", "signal_issued"],
    ["performanceDailyFilled", "paper_filled"],
    ["performanceDailyTp1", "tp1_qualified"],
    ["performanceDailyTp1Observed", "tp1_observed_unqualified"],
    ["performanceDailyInvalid", "invalidated"],
    ["performanceDailyUnique", "unique_signals_with_activity"]
  ];
  const COHORT = [
    ["performanceDailyCohortIssued", "issued_count"],
    ["performanceDailyCohortFilled", "filled_as_of_snapshot"],
    ["performanceDailyCohortTp1", "tp1_qualified_as_of_snapshot"],
    ["performanceDailyCohortTerminal", "currently_terminal"]
  ];
  let page = 1;
  let requestId = 0;
  let controller = null;
  let lastDate = null;
  let lastRequest = null;

  // formatToParts avoids host-locale-dependent en-CA "YYYY-MM-DD" assumptions.
  function todayWib(now = new Date()) {
    const parts = new Intl.DateTimeFormat("en-GB", {
      timeZone: "Asia/Jakarta", year: "numeric", month: "2-digit", day: "2-digit"
    }).formatToParts(now);
    const part = key => parts.find(p => p.type === key)?.value;
    return [part("year"), part("month"), part("day")].join("-");
  }

  function validDate(value) {
    if (typeof value !== "string" || !/^\d{4}-\d{2}-\d{2}$/.test(value)) return false;
    const parsed = new Date(value + "T00:00:00Z");
    return Number.isFinite(parsed.getTime()) && parsed.toISOString().slice(0, 10) === value;
  }

  function eventTime(value) {
    if (!value) return "—";
    const stamp = new Date(value);
    if (!Number.isFinite(stamp.getTime())) return "—";
    return new Intl.DateTimeFormat("id-ID", {
      timeZone: "Asia/Jakarta", hour: "2-digit", minute: "2-digit",
      second: "2-digit", hour12: false
    }).format(stamp) + " WIB";
  }

  function snapshotTime(value) {
    if (!value) return "—";
    const stamp = new Date(value);
    if (!Number.isFinite(stamp.getTime())) return "—";
    return new Intl.DateTimeFormat("id-ID", {
      timeZone: "Asia/Jakarta", day: "2-digit", month: "short",
      year: "numeric", hour: "2-digit", minute: "2-digit"
    }).format(stamp) + " WIB";
  }

  function intValue(value) {
    return typeof value === "number" && Number.isSafeInteger(value) && value >= 0
      ? String(value) : "—";
  }

  function node(tag, className, value) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (value !== undefined) element.textContent = String(value);
    return element;
  }

  function setText(id, value) {
    const element = daily(id);
    if (element) element.textContent = value;
  }

  function resetNumbers() {
    for (const [id] of [...METRICS, ...COHORT]) setText(id, "—");
    daily("performanceDailyTableRows").replaceChildren();
    daily("performanceDailyMobileRows").replaceChildren();
    setText("performanceDailyShown", "—");
    setText("performanceDailyPage", "Halaman —");
    daily("performanceDailyPrev").disabled = true;
    daily("performanceDailyNext").disabled = true;
  }

  function addEventRow(host, event) {
    const row = node("tr");
    const vals = [
      eventTime(event.event_at_wib),
      event.symbol ?? "—",
      LANE_LABELS[event.lane] || "Belum diklasifikasi",
      EVENT_LABELS[event.event_type] || "Kejadian tidak dikenal",
      event.public_signal_id ?? "—",
      event.lifecycle_state_current ?? "—"
    ];
    for (const val of vals) row.append(node("td", null, val));
    host.append(row);
  }

  function addEventCard(host, event) {
    const article = node("article", "performance-daily-event-card");
    const head = node("div", "performance-daily-event-head");
    head.append(
      node("strong", null, event.symbol ?? "—"),
      node("span", "performance-daily-event-type", EVENT_LABELS[event.event_type] || "Kejadian tidak dikenal")
    );
    const details = node("p", "performance-daily-event-meta",
      eventTime(event.event_at_wib) + " · " + (LANE_LABELS[event.lane] || "Belum diklasifikasi"));
    const id = node("small", "performance-daily-event-id", "ID: " + (event.public_signal_id ?? "—"));
    const state = node("small", "performance-daily-event-current", "Status snapshot: " + (event.lifecycle_state_current ?? "—"));
    article.append(head, details, id, state);
    host.append(article);
  }

  function render(report) {
    const summary = report.summary;
    const cohort = report.issued_cohort_current;
    for (const [id, field] of METRICS) setText(id, intValue(summary[field]));
    for (const [id, field] of COHORT) setText(id, intValue(cohort[field]));
    setText("performanceDailyCohortAsOf", "Perkembangan saat snapshot " +
      snapshotTime(cohort.as_of_source_evaluated_at) + " — BUKAN kondisi akhir tanggal terpilih.");

    const rows = daily("performanceDailyTableRows");
    const cards = daily("performanceDailyMobileRows");
    rows.replaceChildren();
    cards.replaceChildren();
    if (report.rows.length === 0) {
      const cell = node("td", "loading", "Tidak ada kejadian pada halaman ini dalam cakupan Signal Dev.");
      cell.colSpan = 6;
      const empty = node("tr"); empty.append(cell); rows.append(empty);
      cards.append(node("p", "performance-daily-empty", "Tidak ada kejadian pada halaman ini."));
    } else {
      for (const event of report.rows) {
        addEventRow(rows, event);
        addEventCard(cards, event);
      }
    }

    const paging = report.pagination;
    page = paging.page;
    setText("performanceDailyShown",
      paging.total + " kejadian · " + paging.from + "–" + paging.to + " ditampilkan");
    setText("performanceDailyPage", "Halaman " + paging.page + " / " + paging.pages);
    daily("performanceDailyPrev").disabled = paging.page <= 1;
    daily("performanceDailyNext").disabled = paging.page >= paging.pages;

    const warning = [];
    const uiStatus = String(report.ui?.status || "UNAVAILABLE");
    if (uiStatus !== "FRESH") warning.push("Sumber " + uiStatus + "; data bukan pembacaan real-time.");
    const watermark = report.activation_watermark;
    if (watermark && validDate(report.date_wib)) {
      const endDay = Date.parse(report.period?.end_utc_exclusive || "");
      const startSource = Date.parse(watermark);
      if (Number.isFinite(endDay) && Number.isFinite(startSource) && endDay <= startSource) {
        warning.push("Tanggal ini sebelum aktivasi Signal Dev. Angka 0 tidak mewakili riwayat sebelumnya.");
      }
    }
    const missing = report.data_quality?.tp1_qualified_without_timestamp_excluded_from_daily_events;
    if (typeof missing === "number" && missing > 0) {
      warning.push(missing + " TP1 berkualifikasi tidak memiliki timestamp valid pada sumber dan tidak dialokasikan ke tanggal.");
    }
    setText("performanceDailyCaveat", warning.join(" ") ||
      "Kejadian dihitung dari timestamp masing-masing; jumlah kejadian dapat melebihi jumlah sinyal unik.");
    setText("performanceDailyStatus",
      "Laporan " + report.date_wib + " WIB · " + uiStatus +
      " · sumber " + snapshotTime(report.ui?.source_evaluated_at));
  }

  async function refreshDaily({resetPage = false} = {}) {
    const input = daily("performanceDailyDate");
    const selected = input.value;
    if (resetPage || selected !== lastDate) page = 1;
    if (!validDate(selected) || selected > todayWib()) {
      requestId++;
      controller?.abort();
      lastRequest = null;
      lastDate = null;
      resetNumbers();
      setText("performanceDailyStatus", "Pilih tanggal kalender WIB yang valid dan tidak melebihi hari ini.");
      setText("performanceDailyCaveat", "Tanggal belum valid; tidak ada data yang ditampilkan.");
      return;
    }
    const key = selected + "|" + page;
    if (lastRequest === key && controller && !controller.signal.aborted) return;
    const replacingDate = selected !== lastDate;
    lastDate = selected;
    lastRequest = key;
    if (replacingDate || resetPage) resetNumbers();
    const serial = ++requestId;
    controller?.abort();
    const thisController = new AbortController();
    controller = thisController;
    setText("performanceDailyStatus", "Memuat kejadian tanggal " + selected + " WIB…");
    try {
      const query = new URLSearchParams({
        date: selected, page: String(page), page_size: "25"
      });
      const response = await fetch("/api/v2/performance/daily?" + query.toString(), {
        cache: "no-store", signal: thisController.signal
      });
      if (!response.ok) throw new Error(response.status === 503
        ? "Sumber canonical belum tersedia (503)." : "API laporan harian tidak tersedia (HTTP " + response.status + ").");
      const result = await response.json();
      if (serial !== requestId) return;
      if (result?.model !== MODEL || result?.date_wib !== selected ||
          result?.period?.timezone !== "Asia/Jakarta" ||
          result?.period?.mode !== "SINGLE_CALENDAR_DAY_WIB" ||
          !result?.summary || !result?.issued_cohort_current ||
          !Array.isArray(result?.rows) || !result?.pagination) {
        throw new Error("Kontrak sumber laporan harian tidak cocok.");
      }
      render(result);
    } catch (err) {
      if (serial !== requestId || err?.name === "AbortError") return;
      resetNumbers();
      setText("performanceDailyStatus", "Laporan " + selected + " WIB tidak tersedia.");
      setText("performanceDailyCaveat", err?.message || "Tidak dapat memuat sumber canonical. Bukan berarti aktivitasnya nol.");
    } finally {
      if (serial === requestId) {
        controller = null;
        lastRequest = null;
      }
    }
  }

  const date = daily("performanceDailyDate");
  if (!date) return;
  date.value = todayWib();
  date.max = todayWib();
  daily("performanceDailyApply").addEventListener("click", () => refreshDaily({resetPage:true}));
  date.addEventListener("change", () => refreshDaily({resetPage:true}));
  daily("performanceDailyToday").addEventListener("click", () => {
    date.value = todayWib();
    date.max = date.value;
    refreshDaily({resetPage:true});
  });
  daily("performanceDailyPrev").addEventListener("click", () => {
    page = Math.max(1, page - 1);
    refreshDaily();
  });
  daily("performanceDailyNext").addEventListener("click", () => {
    page += 1;
    refreshDaily();
  });
  // Existing Performance refresh timer owns the cadence; no new timer added.
  window.addEventListener("performance:refreshed", () => {
    if (!document.hidden) refreshDaily();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) {
      controller?.abort();
      controller = null;
      lastRequest = null;
    } else {
      date.max = todayWib();
      refreshDaily();
    }
  });
  window.addEventListener("pagehide", () => controller?.abort());
  refreshDaily();
})();
