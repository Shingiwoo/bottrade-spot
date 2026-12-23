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
