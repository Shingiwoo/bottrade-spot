"""Read-only Quick Radar V2 for the EXISTING P8 Live Monitor.
Uses existing Web SpotKlineCache: no account API, new scheduler or READY owner.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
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


def _market(btc):
    b5, b15, b1h = (btc[x] for x in ("5m", "15m", "1h"))
    d15 = 100 * (float(b15[-1]["close"]) / float(b15[-2]["close"]) - 1)
    d1h = 100 * (float(b1h[-1]["close"]) / float(b1h[-2]["close"]) - 1)
    state = ("RISK_OFF" if d15 <= -1.5 else
             "BTC_LED_RECOVERY" if d15 > 0 and d1h > 0 else
             "RISK_OFF" if d15 < -0.5 else "MIXED_RANGE")
    return {"state": state, "confidence": "PARTIAL",
            "btc_15m_change_pct": _number(d15), "btc_1h_change_pct": _number(d1h),
            "eth_btc": "UNAVAILABLE", "btc_d": "UNAVAILABLE", "usdt_d": "UNAVAILABLE",
            "alt_breadth": "UNAVAILABLE", "btc_shock": d15 <= -1.5}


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
            "raw_recheck_candidate": bool(candidate),
            "risk_status": "UNVERIFIED_SPREAD_AND_ROOM",
            "can_buy": False, "canonical_ready": False,
            "trade_execution_enabled": False, "decision_authority": "NONE"}


def build_dual_radar(symbols_input, spot_kline_cache, *, now_ms=None):
    """GET/read-only Web observer. Never reads account, keys, user state, orders."""
    symbols = symbols_from_input(symbols_input)
    now_ms = int(datetime.now(timezone.utc).timestamp() * 1000) if now_ms is None else int(now_ms)
    key = (symbols, now_ms // 60000)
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
    market = _market(btc)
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
