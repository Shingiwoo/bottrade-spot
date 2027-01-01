/* Multi-Strategy Paper panel (read-only). No trading side effects. */
(function () {
  "use strict";
  const API = "/api/multi-strategy/summary";
  const $ = (id) => document.getElementById(id);
  let timer = null;
  let loadedOnce = false;
  let currentData = null;
  let selectedStrategy = "";

  function esc(value) {
    return String(value == null ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  }
  function isNum(v) { return typeof v === "number" && isFinite(v); }
  function fmtUsd(v, signed) {
    if (!isNum(v)) return "—";
    const sign = signed && v > 0 ? "+" : "";
    return sign + "$" + Math.abs(v).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).replace(/^/, v < 0 ? "-" : "");
  }
  function fmtPct(v, signed) {
    if (!isNum(v)) return "—";
    return (signed && v > 0 ? "+" : "") + v.toFixed(2) + "%";
  }
  function fmtPf(v, inf) {
    if (inf) return "∞";
    if (!isNum(v)) return "—";
    return v.toFixed(2);
  }
  function fmtPrice(v) {
    if (!isNum(v)) return "—";
    const a = Math.abs(v);
    if (a >= 100) return v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    if (a >= 1) return v.toFixed(4);
    return v.toFixed(6);
  }
  function fmtTime(v) {
    if (!v) return "—";
    return String(v).replace("T", " ").slice(0, 16);
  }
  function fmtTimeWib(v) {
    if (!v) return "—";
    const d = new Date(String(v));
    if (isNaN(d.getTime())) return fmtTime(v);
    try {
      return new Intl.DateTimeFormat("id-ID", {
        timeZone: "Asia/Jakarta", day: "2-digit", month: "short",
        year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false,
      }).format(d) + " WIB";
    } catch (e) { return fmtTime(v); }
  }
  function fmtDay(v) {
    if (!v) return "";
    return String(v).slice(5, 10);
  }
  function toneClass(v) {
    if (!isNum(v) || v === 0) return "ms-flat";
    return v > 0 ? "ms-pos" : "ms-neg";
  }
  function badge(health) {
    const h = health || {};
    const tone = ["green", "yellow", "red", "gray"].includes(h.tone) ? h.tone : "gray";
    const label = h.label || h.status || "Netral";
    return '<span class="ms-badge ' + tone + '">' + esc(label) + "</span>";
  }
  function curveColor(sid) {
    const s = String(sid || "").toUpperCase();
    if (s.indexOf("TREND") >= 0) return "#66d9ef";
    if (s.indexOf("CASCADE") >= 0) return "#f4a261";
    if (s.indexOf("BREAK") >= 0) return "#a78bfa";
    if (s.indexOf("3DRIVE") >= 0) return "#f472b6";
    return "#6ee7a8";
  }

  function strategyIds(data) {
    return (data.strategies || []).map((s) => String(s.strategy_id || "")).filter(Boolean);
  }

  function syncFilterOptions(data) {
    const sel = $("msStrategyFilter");
    if (!sel) return;
    const ids = strategyIds(data);
    const existing = Array.from(sel.options).slice(1).map((o) => o.value);
    const changed = ids.length !== existing.length || ids.some((id, i) => id !== existing[i]);
    if (changed) {
      sel.innerHTML = '<option value="">Semua Strategi</option>' +
        ids.map((id) => '<option value="' + esc(id) + '">' + esc(id) + "</option>").join("");
    }
    if (selectedStrategy && ids.indexOf(selectedStrategy) < 0) selectedStrategy = "";
    sel.value = selectedStrategy;
  }

  function renderInfo(data) {
    const box = $("msStrategyInfo");
    if (!box) return;
    if (!selectedStrategy) {
      box.hidden = true;
      box.innerHTML = "";
      return;
    }
    const s = (data.strategies || []).find((row) => row.strategy_id === selectedStrategy);
    if (!s) {
      box.hidden = true;
      box.innerHTML = "";
      return;
    }
    const p = s.params || {};
    const paramsText = Object.keys(p).length
      ? Object.keys(p).sort().map((k) => k + "=" + p[k]).join(" · ")
      : "—";
    const lc = s.last_cycle || {};
    const errs = Array.isArray(lc.errors) && lc.errors.length ? lc.errors.join("; ") : "tidak ada";
    box.hidden = false;
    box.innerHTML =
      '<div class="ms-info-grid">' +
      '<div><span>Strategi</span><strong>' + esc(s.strategy_id) + "</strong></div>" +
      '<div><span>Timeframe</span><strong>' + esc(s.timeframe || "—") + "</strong></div>" +
      '<div><span>Status</span><strong>' + (s.enabled === false ? "disabled" : "enabled") + "</strong></div>" +
      '<div><span>Forward mulai</span><strong>' + esc(fmtTime(s.forward_started_at)) + "</strong></div>" +
      '<div><span>Simbol dipantau</span><strong>' + esc(s.watched_symbols == null ? "—" : s.watched_symbols) + "</strong></div>" +
      '<div><span>Siklus terakhir</span><strong>' + esc(fmtTime(lc.at)) + "</strong></div>" +
      '<div><span>Event siklus</span><strong>' + esc(lc.events == null ? "—" : lc.events) + "</strong></div>" +
      '<div><span>Error siklus</span><strong>' + esc(errs) + "</strong></div>" +
      "</div>" +
      '<div class="ms-info-params"><span>Parameter:</span> <code>' + esc(paramsText) + "</code></div>";
  }

  function renderKpis(data) {
    const t = data.totals || {};
    $("kEquity").textContent = fmtUsd(t.equity_usd, false);
    $("kNetPnl").textContent = fmtUsd(t.net_pnl_usd, true) + " (" + fmtPct(t.net_pnl_pct, true) + ")";
    $("kNetPnl").className = toneClass(t.net_pnl_usd);
    $("kOpenPos").textContent = isNum(t.active_positions) ? String(t.active_positions) : "—";
    $("kClosed").textContent = isNum(t.closed_trades) ? String(t.closed_trades) : "—";
    $("kStrategies").textContent = String((data.strategies || []).length);
    $("kUpdated").textContent = fmtTime(data.source_summary_generated_at || data.generated_at);
  }

  function renderCompare(data) {
    const rows = data.strategies || [];
    const body = $("msCompareBody");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="11" class="ms-empty">Belum ada data strategi.</td></tr>';
      return;
    }
    body.innerHTML = rows.map((s) => {
      const net = s.net_pnl_usd;
      const selected = selectedStrategy && s.strategy_id === selectedStrategy;
      return "<tr class=\"ms-row-select" + (selected ? " selected" : "") + "\" data-sid=\"" + esc(s.strategy_id) + "\">" +
        '<td><div class="ms-symbol">' + esc(s.strategy_id) + '</div><div class="ms-strategy">' + (s.enabled === false ? "disabled" : "enabled") + "</div></td>" +
        "<td>" + esc(s.timeframe || "—") + "</td>" +
        '<td class="num">' + fmtUsd(s.equity_usd, false) + "</td>" +
        '<td class="num ' + toneClass(net) + '">' + fmtUsd(net, true) + "</td>" +
        '<td class="num ' + toneClass(s.net_pnl_pct) + '">' + fmtPct(s.net_pnl_pct, true) + "</td>" +
        '<td class="num">' + (isNum(s.win_rate_pct) ? s.win_rate_pct.toFixed(2) + "%" : "—") + "</td>" +
        '<td class="num">' + fmtPf(s.profit_factor, s.profit_factor_infinite) + "</td>" +
        '<td class="num">' + fmtPct(s.max_drawdown_pct, false) + "</td>" +
        '<td class="num">' + esc(s.active_positions == null ? "—" : s.active_positions) + "</td>" +
        '<td class="num">' + esc(s.closed_trades == null ? "—" : s.closed_trades) + "</td>" +
        "<td>" + badge(s.health) + "</td>" +
        "</tr>";
    }).join("");
  }

  function equitySvg(strategy) {
    const pts = (strategy.equity_curve || []).filter((p) => p && isNum(Number(p.equity)));
    const W = 620, H = 180, padL = 56, padR = 14, padT = 14, padB = 26;
    if (!pts.length) {
      return '<div class="ms-curve-empty">Belum ada data equity.</div>';
    }
    const vals = pts.map((p) => Number(p.equity));
    let min = Math.min.apply(null, vals);
    let max = Math.max.apply(null, vals);
    if (min === max) { const d = Math.max(Math.abs(min) * 0.01, 1); min -= d; max += d; }
    const span = max - min || 1;
    const x = (i) => pts.length === 1 ? (padL + W - padR) / 2 : padL + i * (W - padL - padR) / (pts.length - 1);
    const y = (v) => padT + (max - v) / span * (H - padT - padB);
    const color = curveColor(strategy.strategy_id);
    const gid = "msGrad_" + String(strategy.strategy_id || "s").replace(/[^A-Za-z0-9_-]/g, "_");
    const coords = pts.map((p, i) => [x(i), y(Number(p.equity))]);
    const line = coords.map((c, i) => (i ? "L" : "M") + c[0].toFixed(1) + " " + c[1].toFixed(1)).join(" ");
    const area = line + " L" + coords[coords.length - 1][0].toFixed(1) + " " + (H - padB).toFixed(1) +
      " L" + coords[0][0].toFixed(1) + " " + (H - padB).toFixed(1) + " Z";
    const mid = (max + min) / 2;
    const grid = [max, mid, min].map((v) =>
      '<line x1="' + padL + '" y1="' + y(v).toFixed(1) + '" x2="' + (W - padR) + '" y2="' + y(v).toFixed(1) +
      '" stroke="#253140" stroke-width="1" stroke-dasharray="3 4"/>' +
      '<text x="' + (padL - 6) + '" y="' + (y(v) + 3).toFixed(1) + '" fill="#8ea0b5" font-size="9" text-anchor="end">' + esc(fmtUsd(v, false)) + "</text>"
    ).join("");
    const last = coords[coords.length - 1];
    const firstT = fmtDay(pts[0].t), lastT = fmtDay(pts[pts.length - 1].t);
    const dot = '<circle cx="' + last[0].toFixed(1) + '" cy="' + last[1].toFixed(1) + '" r="3.2" fill="' + color + '"/>';
    return '<svg class="ms-curve-svg" viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="Equity curve ' + esc(strategy.strategy_id) + '">' +
      '<defs><linearGradient id="' + gid + '" x1="0" y1="0" x2="0" y2="1">' +
      '<stop offset="0%" stop-color="' + color + '" stop-opacity="0.28"/>' +
      '<stop offset="100%" stop-color="' + color + '" stop-opacity="0"/>' +
      "</linearGradient></defs>" +
      grid +
      '<path d="' + area + '" fill="url(#' + gid + ')"/>' +
      '<path d="' + line + '" fill="none" stroke="' + color + '" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>' +
      dot +
      '<text x="' + padL + '" y="' + (H - 7) + '" fill="#8ea0b5" font-size="9">' + esc(firstT) + "</text>" +
      '<text x="' + (W - padR) + '" y="' + (H - 7) + '" fill="#8ea0b5" font-size="9" text-anchor="end">' + esc(lastT) + "</text>" +
      "</svg>";
  }

  function renderCurves(data) {
    const box = $("msCurves");
    const rows = data.strategies || [];
    if (!rows.length) {
      box.innerHTML = '<div class="ms-empty">Belum ada strategi untuk ditampilkan.</div>';
      return;
    }
    box.innerHTML = rows.map((s) => {
      const pts = s.equity_curve || [];
      const eq = isNum(s.equity_usd) ? fmtUsd(s.equity_usd, false) : "—";
      return '<div class="ms-curve-card">' +
        '<div class="ms-curve-head"><strong>' + esc(s.strategy_id) + "</strong><span>Equity " + eq + " · " + esc((pts.length ? pts.length - 1 : 0)) + " trade</span></div>" +
        equitySvg(s) +
        '<div class="ms-curve-meta"><span>Max DD ' + fmtPct(s.max_drawdown_pct, false) + "</span><span>Net " + fmtUsd(s.net_pnl_usd, true) + " (" + fmtPct(s.net_pnl_pct, true) + ")</span></div>" +
        "</div>";
    }).join("");
  }

  function renderMonthly(data) {
    const rows = data.monthly_evaluation || [];
    const body = $("msMonthlyBody");
    const note = $("msMonthlyNote");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="8" class="ms-empty">Belum ada transaksi tertutup. Evaluasi bulanan akan muncul otomatis setelah trade pertama selesai.</td></tr>';
      if (note) note.textContent = "";
      return;
    }
    body.innerHTML = rows.map((m) => "<tr>" +
      "<td><strong>" + esc(m.month) + "</strong></td>" +
      '<td class="ms-strategy">' + esc(m.strategy_id) + "</td>" +
      '<td class="num ' + toneClass(m.net_pnl_usd) + '">' + fmtUsd(m.net_pnl_usd, true) + "</td>" +
      '<td class="num">' + (isNum(m.win_rate_pct) ? m.win_rate_pct.toFixed(2) + "%" : "—") + "</td>" +
      '<td class="num">' + fmtPf(m.profit_factor, m.profit_factor_infinite) + "</td>" +
      '<td class="num">' + esc(m.total_trades == null ? "—" : m.total_trades) + "</td>" +
      "<td>" + esc(fmtTimeWib(m.last_update_at)) + "</td>" +
      "<td>" + badge(m.health) + "</td>" +
      "</tr>").join("");
    if (note) {
      const strategies = data.strategies || [];
      const parts = strategies.map((s) => {
        const monthlyTotal = rows
          .filter((m) => m.strategy_id === s.strategy_id)
          .reduce((acc, m) => acc + (isNum(m.net_pnl_usd) ? m.net_pnl_usd : 0), 0);
        const unrealized = isNum(s.unrealized_pnl_usd) ? s.unrealized_pnl_usd : 0;
        return s.strategy_id + ": total bulanan (realisasi) " + fmtUsd(monthlyTotal, true) +
          " + unrealized " + fmtUsd(unrealized, true) +
          " = Net PnL ringkasan " + fmtUsd(s.net_pnl_usd, true);
      });
      note.textContent = parts.length
        ? "Rekonsiliasi: " + parts.join(" · ") + ". Selisih bulanan vs ringkasan berasal dari unrealized posisi terbuka."
        : "";
    }
  }

  function renderPositions(data) {
    const rows = data.open_positions || [];
    const body = $("msPositionsBody");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="11" class="ms-empty">Tidak ada posisi terbuka aktif.</td></tr>';
      return;
    }
    body.innerHTML = rows.map((p) => {
      const entry = p.entry_price;
      const initialStop = (isNum(entry) && isNum(p.risk_pct)) ? entry * (1 - p.risk_pct / 100) : null;
      const trailLocked = isNum(entry) && isNum(p.stop_price) && p.stop_price > entry;
      const trailTitle = trailLocked ? ' title="Stop trail sudah di atas Entry dan mengunci profit"' : '';
      return "<tr>" +
        '<td class="ms-strategy">' + esc(p.strategy_id) + "</td>" +
        '<td><span class="ms-symbol">' + esc(p.symbol) + '</span> <span class="ms-strategy">' + esc(p.timeframe || "") + "</span></td>" +
        '<td class="num">' + fmtPrice(entry) + "</td>" +
        '<td class="num">' + fmtPrice(initialStop) + "</td>" +
        '<td class="num' + (trailLocked ? " ms-pos" : "") + '"' + trailTitle + ">" + fmtPrice(p.stop_price) + "</td>" +
        '<td class="num">' + fmtPrice(p.highest_price) + "</td>" +
        '<td class="num">' + fmtPrice(p.last_price) + "</td>" +
        '<td class="num ' + toneClass(p.unrealized_pct) + '">' + fmtPct(p.unrealized_pct, true) + "</td>" +
        '<td class="num">' + fmtPct(p.risk_pct, false) + "</td>" +
        "<td>" + fmtTime(p.entry_at) + "</td>" +
        "<td>" + esc(p.reason || "—") + "</td>" +
        "</tr>";
    }).join("");
  }

  function renderTrades(data) {
    const rows = data.recent_trades || [];
    const body = $("msTradesBody");
    if (!rows.length) {
      body.innerHTML = '<tr><td colspan="8" class="ms-empty">Belum ada transaksi tertutup (trades.jsonl kosong atau belum tersedia).</td></tr>';
      return;
    }
    body.innerHTML = rows.map((t) => "<tr>" +
      "<td>" + fmtTime(t.exit_at) + "</td>" +
      '<td class="ms-strategy">' + esc(t.strategy_id) + "</td>" +
      '<td><span class="ms-symbol">' + esc(t.symbol) + '</span> <span class="ms-strategy">' + esc(t.timeframe || "") + "</span></td>" +
      '<td class="num">' + fmtPrice(t.entry_price) + "</td>" +
      '<td class="num">' + fmtPrice(t.exit_price) + "</td>" +
      '<td class="num ' + toneClass(t.net_return_pct) + '">' + fmtPct(t.net_return_pct, true) + "</td>" +
      '<td class="num ' + toneClass(t.pnl_usdt) + '">' + fmtUsd(t.pnl_usdt, true) + "</td>" +
      "<td>" + esc(t.exit_reason || "—") + "</td>" +
      "</tr>").join("");
  }

  function render(data) {
    currentData = data;
    syncFilterOptions(data);
    const strategies = data.strategies || [];
    const active = selectedStrategy
      ? strategies.filter((s) => s.strategy_id === selectedStrategy)
      : strategies;
    const filtered = selectedStrategy
      ? Object.assign({}, data, {
          strategies: active,
          monthly_evaluation: (data.monthly_evaluation || []).filter((m) => m.strategy_id === selectedStrategy),
          open_positions: (data.open_positions || []).filter((p) => p.strategy_id === selectedStrategy),
          recent_trades: (active[0] && active[0].recent_trades) || [],
        })
      : data;
    renderKpis(data);
    renderCompare(data);
    renderCurves(filtered);
    renderMonthly(filtered);
    renderPositions(filtered);
    renderTrades(filtered);
    renderInfo(data);
    const count = $("msFilterCount");
    if (count) {
      count.textContent = selectedStrategy
        ? "Menampilkan " + selectedStrategy + " · " + (filtered.recent_trades || []).length + " trade terbaru · " + (filtered.open_positions || []).length + " posisi terbuka"
        : "Menampilkan semua strategi · " + strategies.length + " strategi";
    }
    const warnings = data.warnings || [];
    const warnBox = $("msWarnings");
    if (warnings.length) {
      warnBox.hidden = false;
      warnBox.textContent = "Catatan data: " + warnings.join(" ");
    } else {
      warnBox.hidden = true;
      warnBox.textContent = "";
    }
    const q = data.data_quality || {};
    $("msStatus").textContent = "Sumber: " + (data.source_root || "—") +
      " · summary " + (q.summary_exists ? "OK" : "belum ada") +
      " · trades " + (q.trades_total_rows == null ? 0 : q.trades_total_rows) +
      " baris" + (q.trades_bad_lines ? " (" + q.trades_bad_lines + " baris rusak diabaikan)" : "") +
      " · read-only";
  }

  async function load(manual) {
    const status = $("msStatus");
    if (manual) status.textContent = "Memuat ulang ringkasan multi-strategy…";
    try {
      const resp = await fetch(API, { cache: "no-store", credentials: "same-origin" });
      if (!resp.ok) throw new Error("HTTP " + resp.status);
      const data = await resp.json();
      if (!data || typeof data !== "object" || !Array.isArray(data.strategies)) {
        throw new Error("format data tidak dikenali");
      }
      render(data);
      loadedOnce = true;
    } catch (err) {
      if (!loadedOnce) {
        status.textContent = "Gagal memuat data multi-strategy (" + String(err && err.message || err) + "). Halaman tetap aman; coba Refresh.";
        ["msCompareBody", "msMonthlyBody", "msPositionsBody", "msTradesBody"].forEach((id) => {
          const el = $(id);
          if (el) el.innerHTML = '<tr><td colspan="' + el.parentElement.querySelectorAll("thead th").length + '" class="ms-empty">Data belum dapat dimuat.</td></tr>';
        });
        $("msCurves").innerHTML = '<div class="ms-empty">Data belum dapat dimuat.</div>';
      } else {
        status.textContent = "Refresh terakhir gagal (" + String(err && err.message || err) + "); menampilkan data sebelumnya.";
      }
    }
  }

  function startTimer() {
    if (timer) clearInterval(timer);
    timer = setInterval(() => { if (!document.hidden) load(false); }, 60000);
  }

  document.addEventListener("DOMContentLoaded", () => {
    const btn = $("msRefresh");
    if (btn) btn.addEventListener("click", () => load(true));
    const sel = $("msStrategyFilter");
    if (sel) sel.addEventListener("change", () => {
      selectedStrategy = sel.value || "";
      if (currentData) render(currentData);
    });
    const compare = $("msCompareBody");
    if (compare) compare.addEventListener("click", (ev) => {
      const tr = ev.target && ev.target.closest ? ev.target.closest("tr[data-sid]") : null;
      if (!tr) return;
      const sid = tr.getAttribute("data-sid") || "";
      selectedStrategy = selectedStrategy === sid ? "" : sid;
      const sel2 = $("msStrategyFilter");
      if (sel2) sel2.value = selectedStrategy;
      if (currentData) render(currentData);
    });
    document.addEventListener("visibilitychange", () => { if (!document.hidden) load(false); });
    load(false);
    startTimer();
  });
})();
