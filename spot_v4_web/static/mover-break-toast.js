/* SonarV2 → Live Monitor notification.
 *
 * Shows a small toast popup in the top-right corner of the main page when a
 * coin in the Market Movers top list breaks resistance on one or more
 * timeframes.
 *
 * Presentation only: decision_authority=NONE, execution_effect=NONE.
 * Data comes from endpoints that already exist:
 *   /api/v2/market-movers/live  (rank + state)
 *   /api/v2/resistance-break/<symbol>  (break per timeframe)
 */
(function () {
  "use strict";

  var MODEL = "SPOT_V4_WEB_MOVER_BREAK_TOAST_V1";
  var MAX_SYMBOLS = 8;
  var MAX_TOASTS = 3;
  var REFRESH_MS = 60000;
  var HIDE_MS = 25000;
  var SEEN_KEY = "spotV4MoverBreakSeenV1";
  var SEEN_LIMIT = 50;

  var busy = false;

  /* Styling ditanam di JS supaya toast tetap tampil rapi walau app.css
   * lama masih tersimpan di cache browser (static di-serve immutable). */
  var STYLE_ID = "moverBreakToastStyles";
  var CSS =
    "#moverBreakToasts{position:fixed;top:18px;left:50%;transform:translateX(-50%);z-index:2147483000;" +
    "display:flex;flex-direction:column;align-items:center;gap:10px;width:min(400px,calc(100vw - 24px));" +
    "max-width:400px;pointer-events:none;font-family:system-ui,-apple-system,'Segoe UI',sans-serif}" +
    "#moverBreakToasts .mover-break-toast{pointer-events:auto;position:relative;width:100%;box-sizing:border-box;" +
    "background:#1e293b;border:1px solid rgba(255,255,255,.12);border-left:3px solid #3b82f6;border-radius:12px;" +
    "padding:14px 40px 14px 16px;box-shadow:0 10px 25px rgba(0,0,0,.45);color:#f8fafc;" +
    "font-size:13px;line-height:1.45;text-align:left;animation:moverBreakIn 220ms ease-out}" +
    "#moverBreakToasts .mover-break-toast.is-leaving{animation:moverBreakOut 180ms ease-in forwards}" +
    "#moverBreakToasts .mover-break-close{position:absolute;top:8px;right:8px;width:24px;height:24px;border:0;" +
    "border-radius:6px;background:transparent;color:#94a3b8;font-size:16px;line-height:1;cursor:pointer;padding:0}" +
    "#moverBreakToasts .mover-break-close:hover{background:rgba(255,255,255,.12);color:#fff}" +
    "#moverBreakToasts .mover-break-head{display:flex;align-items:baseline;gap:8px;flex-wrap:wrap}" +
    "#moverBreakToasts .mover-break-symbol{font-weight:700;font-size:14px;color:#f8fafc}" +
    "#moverBreakToasts .mover-break-tag{color:#7ce0cd;font-weight:600;font-size:12px}" +
    "#moverBreakToasts .mover-break-mover{color:#cbd5e1;font-size:12px;margin-top:3px}" +
    "#moverBreakToasts .mover-break-foot{color:#94a3b8;font-size:11px;margin-top:8px;padding-top:6px;" +
    "border-top:1px solid rgba(255,255,255,.08)}" +
    "@keyframes moverBreakIn{from{opacity:0;transform:translateY(-10px)}to{opacity:1;transform:translateY(0)}}" +
    "@keyframes moverBreakOut{from{opacity:1;transform:translateY(0)}to{opacity:0;transform:translateY(-10px)}}";

  function ensureStyles() {
    if (document.getElementById(STYLE_ID)) return;
    var style = document.createElement("style");
    style.id = STYLE_ID;
    style.appendChild(document.createTextNode(CSS));
    (document.head || document.documentElement).appendChild(style);
  }

  function esc(value) {
    return String(value === null || value === undefined ? "" : value)
      .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;").replace(/'/g, "&#039;");
  }

  function shortSymbol(symbol) {
    return String(symbol || "").replace(/USDT$/, "");
  }

  function loadSeen() {
    try {
      var raw = window.sessionStorage.getItem(SEEN_KEY);
      var parsed = raw ? JSON.parse(raw) : [];
      return Array.isArray(parsed) ? parsed.slice(-SEEN_LIMIT) : [];
    } catch (err) {
      return [];
    }
  }

  function saveSeen(list) {
    try {
      window.sessionStorage.setItem(SEEN_KEY, JSON.stringify(list.slice(-SEEN_LIMIT)));
    } catch (err) {
      /* fail-open: storage penuh atau diblokir tidak boleh menghentikan UI */
    }
  }

  function container() {
    ensureStyles();
    var node = document.getElementById("moverBreakToasts");
    if (node) return node;
    node = document.createElement("div");
    node.id = "moverBreakToasts";
    node.className = "mover-break-toasts";
    node.setAttribute("role", "status");
    node.setAttribute("aria-live", "polite");
    node.setAttribute("aria-label", "Notifikasi khusus resistance break");
    document.body.appendChild(node);
    return node;
  }

  function showToast(payload) {
    var root = container();
    while (root.children.length >= MAX_TOASTS) {
      root.removeChild(root.firstChild);
    }
    var card = document.createElement("div");
    card.className = "mover-break-toast";
    card.innerHTML =
      '<button type="button" class="mover-break-close" aria-label="Tutup notifikasi">×</button>' +
      '<div class="mover-break-head"><span class="mover-break-symbol">' + esc(shortSymbol(payload.symbol)) + "</span>" +
      '<span class="mover-break-tag">' + esc(payload.label) + "</span></div>" +
      '<div class="mover-break-mover">' + esc(payload.moverNote) + "</div>" +
      '<div class="mover-break-foot">' + esc(payload.model || MODEL) + " · informasi saja</div>";
    function dismissCard() {
      if (card.dataset.leaving === "1") return;
      card.dataset.leaving = "1";
      card.classList.add("is-leaving");
      window.setTimeout(function () {
        card.remove();
      }, 180);
    }
    card.querySelector(".mover-break-close").addEventListener("click", dismissCard);
    root.appendChild(card);
    window.setTimeout(dismissCard, HIDE_MS);
  }

  function moverNote(row, windowName) {
    var gainer = row["gainer_rank_" + windowName];
    var loser = row["loser_rank_" + windowName];
    var label = windowName.toUpperCase();
    if (typeof gainer === "number" && gainer <= 20) {
      return (gainer <= 10 ? "Masuk Top Gainer #" : "Top Gainer #") + gainer + " (" + label + ")";
    }
    if (typeof loser === "number" && loser <= 20) {
      return (loser <= 10 ? "Masuk Top Loser #" : "Top Loser #") + loser + " (" + label + ")";
    }
    return "Mover (" + label + ")";
  }

  function candidates(movers) {
    var windows = (movers && movers.windows) || {};
    var bySymbol = {};
    ["1h", "4h", "24h"].forEach(function (windowName) {
      var source = windows[windowName] || {};
      ["gainers", "losers"].forEach(function (side) {
        (source[side] || []).forEach(function (row) {
          var symbol = String((row && row.symbol) || "").toUpperCase();
          if (!symbol || bySymbol[symbol]) return;
          bySymbol[symbol] = moverNote(row, windowName);
        });
      });
    });
    return Object.keys(bySymbol).slice(0, MAX_SYMBOLS).map(function (symbol) {
      return { symbol: symbol, note: bySymbol[symbol] };
    });
  }

  function fetchJson(url) {
    return fetch(url, { cache: "no-store" }).then(function (res) {
      if (!res.ok) throw new Error("HTTP " + res.status);
      return res.json();
    });
  }

  function check() {
    if (busy || document.hidden) return Promise.resolve();
    busy = true;
    return fetchJson("/api/v2/market-movers/live?top_n=20")
      .then(function (data) {
        var list = candidates(data && data.market_movers);
        if (!list.length) return null;
        var seen = loadSeen();
        return list.reduce(function (chain, item) {
          return chain.then(function () {
            return fetchJson("/api/v2/resistance-break/" + encodeURIComponent(item.symbol))
              .then(function (breakData) {
                if (!breakData || Number(breakData.broken_count || 0) <= 0) return;
                var key = item.symbol + "|" + (breakData.broken_timeframes || []).join(",");
                if (seen.indexOf(key) >= 0) return;
                seen.push(key);
                saveSeen(seen);
                showToast({
                  symbol: item.symbol,
                  label: breakData.label,
                  moverNote: item.note,
                  model: breakData.model
                });
              })
              .catch(function () { /* satu coin gagal tidak menghentikan yang lain */ });
          });
        }, Promise.resolve());
      })
      .catch(function () { /* endpoint belum siap: tidak ada popup, halaman tetap jalan */ })
      .then(function () {
        busy = false;
      });
  }

  function start() {
    container();
    check();
    window.setInterval(check, REFRESH_MS);
    document.addEventListener("visibilitychange", function () {
      if (!document.hidden) check();
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }

  window.SPOT_MOVER_BREAK_TOAST = { model: MODEL, check: check };
})();
