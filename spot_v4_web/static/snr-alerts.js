(() => {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v == null ? "" : v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const isNum = (v) => typeof v === "number" && Number.isFinite(v);
  const num = (v) => {
    if (v === null || v === undefined || v === "") return "—";
    const n = Number(v);
    if (!Number.isFinite(n)) return "—";
    return n.toLocaleString("en-US", { maximumFractionDigits: 4 });
  };
  const pct = (v, digits) => {
    if (v === null || v === undefined || v === "") return "—";
    const n = Number(v);
    if (!Number.isFinite(n)) return "—";
    const d = digits === undefined ? 2 : digits;
    return n.toFixed(d) + "%";
  };
  const price = (v) => {
    if (v === null || v === undefined || v === "") return "—";
    const n = Number(v);
    if (!Number.isFinite(n)) return "—";
    if (n >= 1000) return n.toFixed(2);
    if (n >= 1) return n.toFixed(4);
    return n.toPrecision(5);
  };
  const fmtTime = (value) => {
    if (!value) return "—";
    const text = String(value);
    const d = new Date(text);
    if (!Number.isNaN(d.getTime())) {
      // Panel shows WIB (UTC+7) for all times.
      const wib = new Date(d.getTime() + 7 * 3600 * 1000);
      const iso = wib.toISOString();
      return iso.slice(0, 16).replace("T", " ") + " WIB";
    }
    return text.replace("T", " ").replace("Z", " UTC");
  };
  const statusTone = (s) => {
    if (s === "PROFIT_VALID") return "green";
    if (s === "FALSE_SIGNAL") return "red";
    if (s === "TRACKING") return "blue";
    if (s === "EXPIRED_FLAT") return "gray";
    return "gray";
  };

  let current = null;
  let watchBusy = false;

  function renderSymbols(data) {
    const box = $("snrSymbols");
    const fixed = Array.isArray(data.config_symbols) && data.config_symbols.length
      ? data.config_symbols
      : (Array.isArray(data.fixed_symbols) ? data.fixed_symbols : []);
    const extra = (Array.isArray(data.extra_tracking_symbols) ? data.extra_tracking_symbols : [])
      .filter((s) => fixed.indexOf(s) < 0);
    const max = Number(data.watchlist_max_symbols) || 20;
    const countEl = $("snrWatchCount");
    if (countEl) countEl.textContent = fixed.length + "/" + max + " koin";
    if (!fixed.length && !extra.length) {
      box.innerHTML = '<span class="snr-empty">Daftar koin belum tersedia.</span>';
      return;
    }
    const canRemove = fixed.length > (Number(data.watchlist_min_symbols) || 1);
    box.innerHTML = fixed.map((s) =>
      '<span class="snr-chip fixed">' + esc(s) +
      '<button type="button" class="snr-chip-remove" data-symbol="' + esc(s) + '"' +
      ' aria-label="Hapus ' + esc(s) + '" title="Hapus ' + esc(s) + '"' +
      (canRemove && !watchBusy ? "" : " disabled") + ">×</button></span>"
    ).join("") +
      extra.map((s) => '<span class="snr-chip extra" title="Simbol tambahan masih TRACKING">' + esc(s) + " +</span>").join("");
    const extraEl = $("snrExtra");
    if (extra.length) {
      extraEl.hidden = false;
      extraEl.textContent = "Simbol tambahan yang masih dilacak karena ada alert TRACKING: " + extra.join(", ");
    } else {
      extraEl.hidden = true;
      extraEl.textContent = "";
    }
  }

  function dirCard(direction, stats) {
    const s = stats || {};
    const up = direction === "UP";
    const arrow = up ? "▲" : "▼";
    const name = up ? "UP · Breakout" : "DOWN · Breakdown";
    const decided = Number(s.decided) || 0;
    const decidedPct = decided ? (Number(s.profit_valid_decided_pct) || 0).toFixed(2) + "%" : "—";
    return '<div class="snr-dir-card ' + (up ? "up" : "down") + '">' +
      "<h4>" + arrow + " " + name + "</h4>" +
      '<div class="snr-metrics">' +
      '<div class="snr-metric"><span>Total Sinyal</span><strong>' + num(s.total_signals) + "</strong></div>" +
      '<div class="snr-metric"><span>PROFIT_VALID (semua sinyal)</span><strong class="snr-pos">' + num(s.profit_valid) + " (" + pct(s.profit_valid_pct) + ")</strong></div>" +
      '<div class="snr-metric"><span>PROFIT_VALID (dari yg selesai)</span><strong class="snr-pos">' + num(s.profit_valid) + " (" + decidedPct + ")" + "</strong></div>" +
      '<div class="snr-metric"><span>FALSE_SIGNAL (semua sinyal)</span><strong class="snr-neg">' + num(s.false_signal) + " (" + pct(s.false_signal_pct) + ")</strong></div>" +
      '<div class="snr-metric"><span>Rata-rata MFE %</span><strong>' + (isNum(Number(s.avg_mfe_pct)) ? Number(s.avg_mfe_pct).toFixed(2) + "%" : "—") + "</strong></div>" +
      '<div class="snr-metric"><span>Rata-rata MAE %</span><strong>' + (isNum(Number(s.avg_mae_pct)) ? Number(s.avg_mae_pct).toFixed(2) + "%" : "—") + "</strong></div>" +
      '<div class="snr-metric"><span>Selesai / TRACKING</span><strong>' + num(s.resolved) + " / " + num(s.tracking) + "</strong></div>" +
      "</div>" +
      '<div class="snr-dir-foot">EXPIRED_FLAT: ' + num(s.expired_flat) + " · Diputuskan (PROFIT+FALSE): " + num(s.decided) + " · Total grup: " + num(s.total_signals) + "</div>" +
      "</div>";
  }

  function renderCards(data) {
    const box = $("snrCards");
    const timeframes = Array.isArray(data.timeframes) ? data.timeframes : [];
    const byTf = (data.stats && data.stats.by_timeframe) || {};
    if (!timeframes.length) {
      box.innerHTML = '<div class="snr-empty">Belum ada timeframe untuk ditampilkan.</div>';
      return;
    }
    box.innerHTML = timeframes.map((tf) => {
      const block = byTf[tf] || {};
      const all = block.all || {};
      const up = block.UP || {};
      const down = block.DOWN || {};
      return '<div class="snr-tf-block">' +
        '<div class="snr-tf-head"><h3>' + esc(tf) + "</h3><span>Total " + num(all.total_signals) +
        " · Profit " + num(all.profit_valid) + " (" + pct(all.profit_valid_pct) + " dari semua, " +
        (Number(all.decided) ? (Number(all.profit_valid_decided_pct) || 0).toFixed(2) + "% dari yg selesai" : "—") + ")" +
        " · False " + num(all.false_signal) + " (" + pct(all.false_signal_pct) + " dari semua)" + "</span></div>" +
        '<div class="snr-dir-cards">' + dirCard("UP", up) + dirCard("DOWN", down) + "</div>" +
        "</div>";
    }).join("");
  }

  function filteredAlerts() {
    const rows = (current && Array.isArray(current.alerts)) ? current.alerts : [];
    const tf = $("fTimeframe").value;
    const dir = $("fDirection").value;
    const status = $("fStatus").value;
    return rows.filter((a) => {
      if (tf && a.timeframe !== tf) return false;
      if (dir && a.direction !== dir) return false;
      if (status && a.status !== status) return false;
      return true;
    });
  }

  function renderTable() {
    const rows = filteredAlerts();
    const body = $("snrBody");
    $("fCount").textContent = rows.length + " dari " + ((current && current.alerts) ? current.alerts.length : 0) + " notifikasi";
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="12" class="snr-empty">Belum ada notifikasi yang cocok dengan filter.</td></tr>';
      return;
    }
    body.innerHTML = rows.map((a) => {
      const up = a.direction === "UP";
      const dirClass = up ? "snr-dir-up" : "snr-dir-down";
      const arrow = a.arrow || (up ? "▲" : "▼");
      const label = a.label || (up ? "BREAKOUT" : "BREAKDOWN");
      const mfe = Number(a.mfe_pct || 0);
      const mae = Number(a.mae_pct || 0);
      const mfeCls = mfe > 0 ? "snr-pos" : (mfe < 0 ? "snr-neg" : "snr-flat");
      const maeCls = mae < 0 ? "snr-neg" : "snr-flat";
      const tg = a.telegram_sent
        ? '<span class="snr-badge green">Terkirim</span>'
        : '<span class="snr-badge gray">Tidak</span>';
      return "<tr>" +
        "<td>" + esc(fmtTime(a.resolved_bar_open_time || a.bar_open_time)) + "</td>" +
        '<td><span class="snr-symbol">' + esc(a.symbol) + "</span></td>" +
        "<td>" + esc(a.timeframe) + "</td>" +
        '<td><span class="' + dirClass + '">' + esc(arrow) + " " + esc(label) + "</span></td>" +
        '<td class="num">' + esc(price(a.entry_price)) + "</td>" +
        '<td class="num">' + esc(price(a.cur_upper_tl)) + "</td>" +
        '<td class="num">' + esc(price(a.cur_lower_tl)) + "</td>" +
        '<td><span class="snr-badge ' + statusTone(a.status) + '">' + esc(a.status) + "</span></td>" +
        '<td class="num ' + mfeCls + '">' + mfe.toFixed(2) + "%</td>" +
        '<td class="num ' + maeCls + '">' + mae.toFixed(2) + "%</td>" +
        '<td class="num">' + esc(String(a.bars_evaluated == null ? 0 : a.bars_evaluated)) + "/" + esc(String(a.max_bars || 24)) + "</td>" +
        "<td>" + tg + "</td>" +
        "</tr>";
    }).join("");
  }

  function render(data) {
    current = data;
    const overall = (data.stats && data.stats.overall) || {};
    $("kTotal").textContent = num(overall.total_signals);
    $("kProfit").textContent = num(overall.profit_valid) + " (" + pct(overall.profit_valid_pct) + ")";
    $("kProfitDecided").textContent = num(overall.decided)
      ? num(overall.profit_valid) + " (" + pct(overall.profit_valid_decided_pct) + ")"
      : "—";
    $("kFalse").textContent = num(overall.false_signal) + " (" + pct(overall.false_signal_pct) + ")";
    $("kTracking").textContent = num(overall.tracking);
    $("kExpired").textContent = num(overall.expired_flat);
    $("kUpdated").textContent = data.source_generated_at ? fmtTime(data.source_generated_at) : "—";
    $("kDataChanged").textContent = data.data_changed_at ? fmtTime(data.data_changed_at) : "—";
    const warnings = Array.isArray(data.warnings) ? data.warnings : [];
    const warnEl = $("snrWarnings");
    if (warnings.length) {
      warnEl.hidden = false;
      warnEl.textContent = warnings.join(" ");
    } else {
      warnEl.hidden = true;
      warnEl.textContent = "";
    }
    const lc = data.last_cycle || {};
    const cycleInfo = lc.cycle_at ? " · siklus " + fmtTime(lc.cycle_at) : "";
    $("snrStatus").textContent = "Status: " + (data.status || "—") + cycleInfo +
      " · " + (data.timeframes || []).length + " timeframe · " + (data.fixed_symbols || []).length + " koin tetap";
    renderSymbols(data);
    renderCards(data);
    renderTable();
  }

  async function load() {
    try {
      const res = await fetch("/api/snr-alerts/summary", { cache: "no-store", credentials: "same-origin" });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      render(data);
    } catch (err) {
      $("snrStatus").textContent = "Gagal memuat ringkasan SnR: " + (err && err.message ? err.message : "error");
    }
  }

  function setWatchMsg(text, isError) {
    const el = $("snrWatchMsg");
    if (!el) return;
    el.textContent = text || "";
    el.classList.toggle("snr-watch-error", Boolean(isError));
  }

  async function changeWatchlist(action, symbol) {
    if (watchBusy) return;
    watchBusy = true;
    const addBtn = $("snrWatchAdd");
    if (addBtn) addBtn.disabled = true;
    setWatchMsg(action === "add" ? "Menambah koin…" : "Menghapus koin…", false);
    try {
      const res = await fetch("/api/snr-alerts/watchlist", {
        method: "POST",
        credentials: "same-origin",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, symbol }),
      });
      let data = {};
      try { data = await res.json(); } catch (_e) { data = {}; }
      if (!res.ok) throw new Error(data.message || data.detail || ("HTTP " + res.status));
      setWatchMsg(
        action === "add" ? "Koin " + symbol + " ditambahkan." : "Koin " + symbol + " dihapus.",
        false
      );
      if (action === "add" && $("snrWatchInput")) $("snrWatchInput").value = "";
      watchBusy = false;
      await load();
    } catch (err) {
      setWatchMsg(err && err.message ? err.message : "Gagal mengubah daftar koin.", true);
    } finally {
      watchBusy = false;
      if (addBtn) addBtn.disabled = false;
      if (current) renderSymbols(current);
    }
  }

  function bind() {
    $("snrRefresh").addEventListener("click", load);
    const watchForm = $("snrWatchForm");
    if (watchForm) {
      watchForm.addEventListener("submit", (ev) => {
        ev.preventDefault();
        const input = $("snrWatchInput");
        const symbol = String((input && input.value) || "").trim().toUpperCase();
        if (!symbol) {
          setWatchMsg("Isi simbol dulu, mis. ADAUSDT.", true);
          return;
        }
        changeWatchlist("add", symbol);
      });
    }
    const symbolsBox = $("snrSymbols");
    if (symbolsBox) {
      symbolsBox.addEventListener("click", (ev) => {
        const btn = ev.target && ev.target.closest ? ev.target.closest(".snr-chip-remove") : null;
        if (!btn || btn.disabled) return;
        const symbol = btn.getAttribute("data-symbol") || "";
        if (symbol) changeWatchlist("remove", symbol);
      });
    }
    ["fTimeframe", "fDirection", "fStatus"].forEach((id) => $(id).addEventListener("change", renderTable));
    $("fReset").addEventListener("click", () => {
      $("fTimeframe").value = "";
      $("fDirection").value = "";
      $("fStatus").value = "";
      renderTable();
    });
    setInterval(() => {
      if (document.visibilityState === "visible") load();
    }, 60000);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", () => { bind(); load(); });
  } else {
    bind();
    load();
  }
})();
