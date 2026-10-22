"""Read-only Quick Radar V2 for the EXISTING P8 Live Monitor.
Uses existing Web SpotKlineCache: no account API, new scheduler or READY owner.
"""
from __future__ import annotations

from .g1b_spot_rest_sender_telemetry_v1 import observed_public_urlopen

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
from pathlib import Path
from urllib.request import Request, urlopen
from math import isfinite
from statistics import mean
import re
import threading
import time

MODEL = "SPOT_V4_WEB_QUICK_RADAR_V2_SHADOW"
DEFAULT = ("ALTUSDT", "OSMOUSDT", "SENTUSDT", "ENAUSDT", "ERAUSDT", "AMPUSDT")
INTERVAL_MS = {"5m": 300000, "15m": 900000, "1h": 3600000, "4h": 14400000}
_LOCK = threading.RLock()
_CACHE = {"key": None, "at": 0.0, "value": None}


class QuickRadarUnavailable(ValueError):
    pass


def symbols_from_input(value: str) -> tuple[str, ...]:
    if str(value).strip() == "":
        return ()  # Explicit market-only mode; never preselect or scan coins.
    parts = [x.strip().upper() for x in str(value).split(",")]
    if not (1 <= len(parts) <= 8) or any(not x for x in parts):
        raise QuickRadarUnavailable("SYMBOL_COUNT_OUT_OF_RANGE")
    if any("/" in x and not re.fullmatch(r"[A-Z0-9]{3,18}/USDT", x) for x in parts):
        raise QuickRadarUnavailable("INVALID_SPOT_ALT_SYMBOL")
    names = [x.replace("/", "") for x in parts]
    names = [x if x.endswith("USDT") else x + "USDT" for x in names]
    if any(not re.fullmatch(r"[A-Z0-9]{3,18}USDT", x) or x == "BTCUSDT" for x in names):
        raise QuickRadarUnavailable("INVALID_SPOT_ALT_SYMBOL")
    if len(set(names)) != len(names):
        raise QuickRadarUnavailable("DUPLICATE_SYMBOL")
    return tuple(names)


def _closed(rows, tf, now_ms):
    if not isinstance(rows, list):
        raise QuickRadarUnavailable("INVALID_KLINES")
    arr = sorted(rows, key=lambda x: int(x["open_time_ms"]))
    if len({int(x["open_time_ms"]) for x in arr}) != len(arr):
        raise QuickRadarUnavailable("DUPLICATE_KLINE_TIMES")
    valid = [x for x in arr if int(x["close_time_ms"]) < now_ms]
    if len(valid) < {"5m": 27, "15m": 18, "1h": 8, "4h": 4}[tf]:
        raise QuickRadarUnavailable("INSUFFICIENT_CLOSED_BARS")
    if now_ms - int(valid[-1]["close_time_ms"]) > INTERVAL_MS[tf] * 2.25:
        raise QuickRadarUnavailable("STALE_SOURCE_" + tf)
    return valid


def _rs(alt, btc, bars):
    benchmark = {int(b["open_time_ms"]): b for b in btc}
    aligned = [(a, benchmark[int(a["open_time_ms"])]) for a in alt
               if int(a["open_time_ms"]) in benchmark]
    if (len(aligned) <= bars
        or int(aligned[-1][0]["open_time_ms"]) != int(btc[-1]["open_time_ms"])
        or int(aligned[-1][0]["open_time_ms"]) != int(alt[-1]["open_time_ms"])):
        raise QuickRadarUnavailable("RS_NOT_SYNCHRONIZED")
    x0, b0 = aligned[-bars-1]
    x1, b1 = aligned[-1]
    return 100.0 * ((float(x1["close"]) / float(x0["close"]) - 1)
                     - (float(b1["close"]) / float(b0["close"]) - 1))


def _number(value, precision=3):
    return round(value, precision) if value is not None and isfinite(value) else None


def _buyer(bars):
    qty = sum(float(x["quote_volume"]) for x in bars)
    return 100.0 * sum(float(x["taker_buy_quote_volume"]) for x in bars) / qty if qty > 0 else None



def fetch_eth_btc_klines():
    """Read-only fixed Binance Spot ETHBTC pair; no secret or user-controlled URL."""
    request = Request(
        "https://api.binance.com/api/v3/klines?symbol=ETHBTC&interval=15m&limit=65",
        headers={"User-Agent": "bottrade-spot-ui/1"})
    with observed_public_urlopen(request, timeout=7, opener=urlopen) as response:
        rows = json.load(response)
    if not isinstance(rows, list):
        raise QuickRadarUnavailable("ETHBTC_SOURCE_INVALID")
    out = []
    for row in rows:
        if not isinstance(row, list) or len(row) < 11:
            raise QuickRadarUnavailable("ETHBTC_CANDLE_INVALID")
        value = float(row[4])
        if not isfinite(value) or value <= 0:
            raise QuickRadarUnavailable("ETHBTC_PRICE_INVALID")
        out.append({"open_time_ms": int(row[0]),
                    "close_time_ms": int(row[6]), "close": value,
                    "high": float(row[2]), "low": float(row[3]),
                    "open": float(row[1]), "quote_volume": float(row[7]),
                    "taker_buy_quote_volume": float(row[10])})
    return out


def _eth_btc_context(fetcher, now_ms):
    unavailable = {"available": False, "status": "UNAVAILABLE",
                   "source": "BINANCE_SPOT_ETHBTC_KLINES", "reason": "SOURCE_NOT_CONFIGURED"}
    if fetcher is None:
        return unavailable
    try:
        rows = _closed(fetcher(), "15m", now_ms)
        x = rows[-1]
        p0 = float(rows[-2]["close"])
        p4 = float(rows[-5]["close"])
        price = float(x["close"])
        if min(price, p0, p4) <= 0:
            raise QuickRadarUnavailable("ETHBTC_ZERO_PRICE")
        return {"available": True, "status": "FRESH",
                "price": _number(price, 8), "change_15m_pct": _number(100 * (price / p0 - 1)),
                "change_1h_pct": _number(100 * (price / p4 - 1)),
                "sample_at_ms": int(x["close_time_ms"]),
                "source": "BINANCE_SPOT_ETHBTC_KLINES"}
    except (OSError, ValueError, TypeError, KeyError, IndexError, TimeoutError) as exc:
        return {**unavailable, "reason": "ETHBTC_SOURCE_ERROR_" + type(exc).__name__}


def _timestamp(value):
    if not isinstance(value, str):
        raise ValueError("INVALID_TIMESTAMP")
    dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("NAIVE_TIMESTAMP")
    return int(dt.timestamp() * 1000)


def _usdt_context(path, now_ms):
    unavailable = {"available": False, "status": "UNAVAILABLE",
                   "source": "UNIFIED_MARKET_CONTEXT", "reason": "SOURCE_NOT_CONFIGURED"}
    if path is None:
        return unavailable
    try:
        p = Path(path)
        if p.stat().st_size > 2500000:
            raise ValueError("SOURCE_TOO_LARGE")
        data = json.loads(p.read_text(encoding="utf-8"))
        if data.get("model") != "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1":
            raise ValueError("UNEXPECTED_MODEL")
        if data.get("decision_authority") != "NONE" or data.get("execution_effect") != "NONE":
            raise ValueError("UNEXPECTED_AUTHORITY")
        observed = _timestamp(data.get("observed_at"))
        if not 0 <= now_ms - observed <= 900000:
            raise ValueError("STALE_CONTEXT")
        for ctx in data.get("contexts", []):
            if not isinstance(ctx, dict):
                continue
            btc = ctx.get("btc")
            usdt = ctx.get("usdt_d")
            cutoffs = ctx.get("source_cutoffs")
            if not all(isinstance(z, dict) for z in (btc, usdt, cutoffs)):
                continue
            if (btc.get("btc_context_complete") is not True
                or usdt.get("usdt_d_available") is not True
                or usdt.get("usdt_d_context_complete") is not True
                or usdt.get("usdt_d_freshness") != "FRESH"
                or usdt.get("usdt_d_maturity") != "FULL"):
                continue
            if not usdt.get("usdt_d_source") or not usdt.get("usdt_d_source_mode"):
                continue
            btc_at = _timestamp(btc.get("btc_closed_bar_cutoff_at"))
            sample = _timestamp(usdt.get("usdt_d_sample_at"))
            if (btc_at != _timestamp(cutoffs.get("btc_closed_bar_cutoff_at"))
                or sample != _timestamp(cutoffs.get("usdt_d_sample_at"))
                or not 0 <= observed - btc_at <= 901000
                or not 0 <= observed - sample <= 900000
                or not 0 <= now_ms - sample <= 900000):
                continue
            pct = float(usdt["usdt_d_pct"])
            delta = float(usdt["usdt_d_delta_1h_pct_points"])
            if not (isfinite(pct) and 0 < pct < 100 and isfinite(delta)):
                continue
            source = str(usdt["usdt_d_source"])
            # CoinGecko market-cap share is a proxy for TradingView USDT.D, not
            # the identical time series. Never mislabel or silently substitute.
            return {"available": True, "status": "FRESH", "pct": _number(pct, 4),
                    "change_1h_pp": _number(delta, 4),
                    "sample_at_ms": sample,
                    "market_context_id": ctx.get("market_context_id"),
                    "source": source, "source_mode": usdt["usdt_d_source_mode"],
                    "is_proxy": "coingecko" in source.lower(),
                    "data_definition": "USDT_GLOBAL_MARKET_CAP_SHARE"}
        raise ValueError("VERIFIED_CONTEXT_NOT_FOUND")
    except (OSError, ValueError, TypeError, KeyError, IndexError) as exc:
        return {**unavailable, "reason": "USDT_CONTEXT_" + type(exc).__name__}


def _market(btc, *, eth_btc=None, usdt_d=None):
    b5, b15, b1h = (btc[x] for x in ("5m", "15m", "1h"))
    d15 = 100 * (float(b15[-1]["close"]) / float(b15[-2]["close"]) - 1)
    d1h = 100 * (float(b1h[-1]["close"]) / float(b1h[-2]["close"]) - 1)
    state = ("RISK_OFF" if d15 <= -1.5 else
             "BTC_LED_RECOVERY" if d15 > 0 and d1h > 0 else
             "RISK_OFF" if d15 < -0.5 else "MIXED_RANGE")
    b5last = b5[-1]
    return {"state": state, "confidence": "PARTIAL",
            "btc_15m_change_pct": _number(d15), "btc_1h_change_pct": _number(d1h),
            "btc": {"price_usdt": float(b5last["close"]),
                    "as_of_ms": int(b5last["close_time_ms"]),
                    "buyer_5m_pct": _number(_buyer(b5[-1:]), 1),
                    "source": "BINANCE_SPOT_BTCUSDT_KLINES"},
            "eth_btc": eth_btc or {"available": False, "status": "UNAVAILABLE"},
            "usdt_d": usdt_d or {"available": False, "status": "UNAVAILABLE"},
            "btc_d": {"available": False, "status": "UNAVAILABLE",
                      "reason": "NO_VERIFIED_BTC_DOMINANCE_SOURCE"},
            "alt_breadth": "UNAVAILABLE", "btc_shock": d15 <= -1.5}



def _basic_market(market):
    """Convert partial evidence to cautious Indonesian guidance, never BUY."""
    labels = {
        "RISK_OFF": ("Pasar berisiko", "BTC sedang melemah; perketat syarat long."),
        "BTC_LED_RECOVERY": ("BTC sedang pulih", "Pemulihan dipimpin BTC. Pilih altcoin yang lebih kuat relatif terhadap BTC."),
        "MIXED_RANGE": ("Pasar campuran", "Arah BTC belum konsisten. Tunggu konfirmasi masing-masing coin."),
    }
    label, meaning = labels.get(market["state"], ("Arah belum jelas", "Data belum cukup untuk menyimpulkan kondisi pasar."))
    eth, usdt = market.get("eth_btc", {}), market.get("usdt_d", {})
    if eth.get("available") is True:
        d = eth["change_1h_pct"]
        eth_direction = "ETH menguat terhadap BTC" if d > 0 else "ETH melemah terhadap BTC" if d < 0 else "ETH relatif stabil terhadap BTC"
    else:
        eth_direction = "ETH/BTC belum terverifikasi"
    if usdt.get("available") is True:
        d = usdt["change_1h_pp"]
        usdt_direction = ("Porsi kapitalisasi USDT turun: sedikit mendukung aset berisiko" if d < 0
                          else "Porsi kapitalisasi USDT naik: lebih berhati-hati" if d > 0
                          else "Porsi kapitalisasi USDT stabil")
    else:
        usdt_direction = "Pangsa USDT belum terverifikasi"
    return {"label": label, "meaning": meaning, "eth_direction": eth_direction,
            "usdt_direction": usdt_direction, "confidence_label": "Konfirmasi pasar belum lengkap",
            "action": "Evaluasi masing-masing coin; bukan sinyal BUY."}


def _basic_candidate(*, status, rs3, buyer3, rvol, trigger, low12):
    """Causal closed-candle explanation; no made-up entry, SL or targets."""
    label = {
        "WATCH_COMPRESSION": "Bersiap, belum kuat",
        "WATCH_REACCEL": "Menunggu dorongan baru",
        "WAIT_RS": "Tunggu kekuatan harga",
        "WAIT_FLOW": "Tunggu pembeli",
        "WAIT_VOLUME": "Tunggu volume",
        "WAIT_MARKET": "Pasar belum mendukung",
        "DO_NOT_CHASE": "Jangan kejar harga",
        "RECHECK_RISK_PENDING": "Periksa ulang risiko",
    }.get(status, "Belum ada konfirmasi")
    rs_text = "Lebih kuat dari BTC" if rs3 > 0 else "Lebih lemah dari BTC" if rs3 < 0 else "Seimbang dengan BTC"
    buyer_text = ("Pembeli dominan" if buyer3 is not None and buyer3 >= 55
                  else "Penjual lebih dominan" if buyer3 is not None and buyer3 < 50
                  else "Pembeli belum dominan")
    volume_text = "Volume di atas rata-rata" if rvol >= 1 else "Volume di bawah rata-rata"
    lead = {
        "WATCH_COMPRESSION": "Harga konsolidasi di dekat area pemicu",
        "DO_NOT_CHASE": "Harga sudah bergerak jauh dari basis sebelumnya",
        "RECHECK_RISK_PENDING": "Dorongan awal ada, tetapi spread dan target room belum dicek",
    }.get(status, "Sinyal entry belum lengkap")
    next_step = ("5M close di atas pemicu → retest bertahan → RS dan buyer membaik "
                 "serta volume mendukung → evaluasi entry")
    if status == "DO_NOT_CHASE":
        next_step = "Jangan mengejar; tunggu basis baru dan retest sehat dengan risiko/target layak."
    elif status == "WAIT_MARKET":
        next_step = "Tunggu BTC stabil; periksa ulang setelah candle 5M berikutnya."
    return {"decision": "BELUM_ENTRY", "label": label,
            "reason": ". ".join((lead, rs_text, buyer_text, volume_text)) + ".",
            "relative_strength": rs_text, "buyer_pressure": buyer_text,
            "volume_condition": volume_text, "next_step": next_step,
            "invalid_if": "5M close kembali di bawah pemicu atau retest jebol → batalkan evaluasi breakout.",
            "breakout_trigger_5m": _number(trigger, 8),
            "range_low_observed": _number(low12, 8),
            "entry": None, "stop_loss": None, "targets": [],
            "target_reason": "Entry, SL dan TP belum tersedia karena spread, stop struktural dan target room belum diverifikasi.",
            "can_buy": False}


def _one(symbol, source, btc, market):
    a5, a15 = source["5m"], source["15m"]
    latest = a5[-1]
    price = float(latest["close"])
    prior = a5[-13:-1]
    local = a5[-7:-1]
    base_high = max(float(x["high"]) for x in prior)
    base_low = min(float(x["low"]) for x in prior)
    high6 = max(float(x["high"]) for x in local)
    width = 100 * (base_high / base_low - 1)
    near = 100 * (base_high / price - 1)
    volume = float(latest["quote_volume"])
    avg = mean(float(x["quote_volume"]) for x in a5[-21:-1])
    rvol = volume / avg if avg > 0 else 0.0
    buy_now = _buyer(a5[-1:])
    buy3 = _buyer(a5[-3:])
    buy_prior = _buyer(a5[-6:-3])
    rs5 = _rs(a5, btc["5m"], 1)
    rs3 = _rs(a5, btc["5m"], 3)
    rs15 = _rs(a15, btc["15m"], 1)
    rs15_4 = _rs(a15, btc["15m"], 4)
    breakout = price > high6 and price > float(latest["open"]) and (
        price >= float(latest["low"]) + .55 * (float(latest["high"]) - float(latest["low"])))
    compressed = width <= 4.5
    near_base = -1.5 <= near <= 2.2
    changed = 100 * (price / float(a5[-2]["close"]) - 1)
    # A narrow 5M base after an existing 1H/4H expansion is NOT a fresh pre-gainer.
    # These are advisory stage heuristics, not canonical execution thresholds.
    gain4x1h = 100 * (float(source["1h"][-1]["close"]) /
                       float(source["1h"][-5]["close"]) - 1)
    gain2x4h = 100 * (float(source["4h"][-1]["close"]) /
                       float(source["4h"][-3]["close"]) - 1)
    past_expansion = gain4x1h > 8 or gain2x4h > 15
    extended = (changed > 4.5 or
                (len(a5) > 24 and 100 * (price / float(a5[-25]["close"]) - 1) > 11
                 and not compressed) or
                gain4x1h > 15 or gain2x4h > 25)
    if extended:
        stage = "POST_EXPANSION"
    elif compressed and near_base and not breakout and not past_expansion:
        stage = "PRE_GAINER"
    elif breakout and compressed and not past_expansion:
        stage = "EARLY_IGNITION"
    elif breakout:
        stage = "SECOND_LEG_REACCELERATION"
    elif price >= max(float(x["close"]) for x in prior) * .985:
        stage = "HEALTHY_PULLBACK"
    else:
        stage = "BASE_OR_CORRECTION"
    lane = "PRE_GAINER" if stage in ("PRE_GAINER", "EARLY_IGNITION") else "ACTIVE_SECOND_LEG"
    buyer_ok = buy_now is not None and buy3 is not None and buy_now >= 50 and buy3 >= 50
    forward_ok = rs3 > 0 and rs15_4 >= -.25
    volume_ok = volume >= 1500 and rvol >= .7
    candidate = breakout and buyer_ok and forward_ok and volume_ok and not extended and not market["btc_shock"]
    if stage == "PRE_GAINER":
        status = "WATCH_COMPRESSION"
    elif extended:
        status = "DO_NOT_CHASE"
    elif market["btc_shock"]:
        status = "WAIT_MARKET"
    elif not breakout:
        status = "WATCH_REACCEL"
    elif not forward_ok:
        status = "WAIT_RS"
    elif not buyer_ok:
        status = "WAIT_FLOW"
    elif not volume_ok:
        status = "WAIT_VOLUME"
    else:
        status = "RECHECK_RISK_PENDING"
    score = (20 if stage in ("PRE_GAINER", "EARLY_IGNITION") else 12)
    score += 12 if near_base else 0
    score += 10 if forward_ok else 0
    score += 8 if buy3 is not None and buy_prior is not None and buy3 > buy_prior + 4 else 0
    score += 8 if buyer_ok else 0
    score += 8 if volume_ok else 0
    score += 8 if breakout else 0
    score -= 20 if extended else 0
    if market["btc_shock"]:
        score -= 20
    return {"symbol": symbol, "stage": stage, "radar_lane": lane,
            "status": status, "discovery_score": max(0, min(100, score)),
            "last_closed_5m_at_ms": int(latest["close_time_ms"]),
            "metrics": {"price": price, "rs_5m_pp": _number(rs5),
                        "rs_3x5m_pp": _number(rs3), "rs_15m_pp": _number(rs15),
                        "rs_4x15m_pp": _number(rs15_4),
                        "buyer_5m_pct": _number(buy_now, 1),
                        "buyer_3x5m_pct": _number(buy3, 1),
                        "rvol_5m": _number(rvol, 2), "volume_quote_5m": _number(volume, 0),
                        "compression_width_pct": _number(width, 2),
                        "distance_to_trigger_pct": _number(near, 2),
                        "preceding_4x1h_gain_pct": _number(gain4x1h, 2),
                        "preceding_2x4h_gain_pct": _number(gain2x4h, 2)},
            "levels": {"trigger_5m": high6, "range_high": base_high, "range_low": base_low},
            "basic": _basic_candidate(status=status, rs3=rs3, buyer3=buy3,
                                      rvol=rvol, trigger=high6, low12=base_low),
            "raw_recheck_candidate": bool(candidate),
            "risk_status": "UNVERIFIED_SPREAD_AND_ROOM",
            "can_buy": False, "canonical_ready": False,
            "trade_execution_enabled": False, "decision_authority": "NONE"}


def build_dual_radar(symbols_input, spot_kline_cache, *, now_ms=None,
                     eth_btc_fetcher=None, market_context_path=None):
    """GET/read-only Web observer. Never reads account, keys, user state, orders."""
    symbols = symbols_from_input(symbols_input)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if now_ms is None else int(now_ms)
    key = (symbols, now_ms // 60000, eth_btc_fetcher is not None,
           str(market_context_path) if market_context_path else None)
    with _LOCK:
        if _CACHE["key"] == key and time.monotonic() - _CACHE["at"] < 55:
            return _CACHE["value"]
    requests = {(symbol, tf): None for symbol in (*symbols, "BTCUSDT")
                for tf in INTERVAL_MS}
    def fetch(item):
        symbol, tf = item
        packet = spot_kline_cache.snapshot(symbol, interval=tf, limit=120)
        return item, _closed(packet["candles"], tf, now_ms)
    with ThreadPoolExecutor(max_workers=6) as executor:
        for item, rows in executor.map(fetch, requests):
            requests[item] = rows
    btc = {tf: requests["BTCUSDT", tf] for tf in INTERVAL_MS}
    market = _market(btc,
                     eth_btc=_eth_btc_context(eth_btc_fetcher, now_ms),
                     usdt_d=_usdt_context(market_context_path, now_ms))
    market["basic"] = _basic_market(market)
    rows = [_one(symbol, {tf: requests[symbol, tf] for tf in INTERVAL_MS}, btc, market)
            for symbol in symbols]
    sort = lambda lane: sorted((x for x in rows if x["radar_lane"] == lane),
                               key=lambda x: (-x["discovery_score"], x["symbol"]))
    response = {"model": MODEL, "schema_version": "2.0.0", "as_of_ms": now_ms,
                "market_regime": market, "pre_gainer_radar": sort("PRE_GAINER"),
                "active_momentum_radar": sort("ACTIVE_SECOND_LEG"),
                "candidates": rows, "source": "EXISTING_WEB_BINANCE_SPOT_KLINE_CACHE",
                "historical_ticker_24h": "UNAVAILABLE", "spread": "UNAVAILABLE",
                "ui": {"status": "PARTIAL_RISK_SHADOW", "decision_authority": "NONE",
                       "execution_effect": "NONE", "presentation_only": True,
                       "can_buy": False, "canonical_ready": False, "trade_execution_enabled": False,
                       "scheduler_change": False, "telegram_change": False}}
    with _LOCK:
        _CACHE.update(key=key, value=response, at=time.monotonic())
    return response
