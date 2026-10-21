#!/usr/bin/env python3
from __future__ import annotations

"""Build the canonical SOP V2 analysis data packet from live/public data.

Primary market data: Binance public Spot + USD-M Futures.
Public dominance context: CoinGecko global endpoint when available.
Unified BS/VPS context: supplemental read-only context from the deployed Web adapter.
Macro, fresh catalyst, and exact Astro/BaZi claims are intentionally marked for
external verification rather than inferred.
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
import importlib.util
import json
import math
from pathlib import Path
import sys
import time
from typing import Any, Callable, Mapping
from urllib.parse import urlencode
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = ROOT / "screener_v33" / "spot_v4" / "sop_analysis_data_packet_v2.py"
FLOW_MODEL_PATH = (
    ROOT / "screener_v33" / "spot_v4" / "binance_spot_taker_flow_evidence_v1.py"
)
CLOSED_15M_MODEL_PATH = (
    ROOT / "screener_v33" / "spot_v4" / "macro_m9b_btc_closed_15m_flow_v1.py"
)

DEFAULT_RESEARCH_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research")
DEFAULT_DISCOVERY = Path("/home/market-intelligence-research/fresh_rotation_top10_latest.json")
DEFAULT_WEB_ADAPTER = Path(
    "/home/coin_screener_v4_0_0_rc1_1/presentation/current/spot_v4_web/adapter.py"
)

BINANCE_SPOT = "https://api.binance.com"
BINANCE_FUTURES = "https://fapi.binance.com"
COINGECKO = "https://api.coingecko.com"
USER_AGENT = "bottrade-spot-sop-analysis-data-packet-v2/2.2"
HTTP_TIMEOUT_SECONDS = 8
TRANSIENT_SNAPSHOT_REASON = "CONSUMER_SNAPSHOT_IN_PROGRESS"
TRANSIENT_SNAPSHOT_ATTEMPTS = 10
TRANSIENT_SNAPSHOT_DELAY_SECONDS = 2.0
WIB = timezone(timedelta(hours=7))

TIMEFRAMES = ("1d", "12h", "8h", "6h", "4h", "1h", "15m", "5m")
TF_LIMITS = {
    "1d": 60,
    "12h": 80,
    "8h": 80,
    "6h": 80,
    "4h": 100,
    "1h": 100,
    "15m": 120,
    "5m": 120,
}


def _load_module(path: Path, name: str):
    if not path.is_file():
        raise RuntimeError(f"SOP_DATA_PACKET_MODULE_NOT_FOUND:{path}")
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"SOP_DATA_PACKET_MODULE_LOAD_FAILED:{name}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


MODEL = _load_module(MODEL_PATH, "spot_v4_sop_analysis_data_packet_v2_model")
FLOW_MODEL = _load_module(
    FLOW_MODEL_PATH,
    "spot_v4_binance_spot_taker_flow_evidence_v1_model",
)
CLOSED_15M_MODEL = _load_module(
    CLOSED_15M_MODEL_PATH,
    "spot_v4_m9b_btc_closed_15m_flow_v1_model",
)


def _http_json(base: str, path: str, params: Mapping[str, Any] | None = None) -> Any:
    query = urlencode({k: v for k, v in (params or {}).items() if v is not None})
    url = f"{base}{path}" + (f"?{query}" if query else "")
    req = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urlopen(req, timeout=HTTP_TIMEOUT_SECONDS) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _spot(path: str, **params: Any) -> Any:
    return _http_json(BINANCE_SPOT, path, params)


def _futures(path: str, **params: Any) -> Any:
    return _http_json(BINANCE_FUTURES, path, params)


def _coingecko(path: str, **params: Any) -> Any:
    return _http_json(COINGECKO, path, params)


def _load_adapter_snapshot(
    *,
    research_root: Path,
    discovery_path: Path,
    web_adapter_path: Path,
) -> Mapping[str, Any] | None:
    if not web_adapter_path.is_file():
        return None
    module = _load_module(web_adapter_path, "spot_v4_web_adapter_for_sop_data_packet_v2")
    snapshot_fn = getattr(module, "snapshot", None)
    if not callable(snapshot_fn):
        return None
    unavailable = getattr(module, "Unavailable", Exception)
    for attempt in range(TRANSIENT_SNAPSHOT_ATTEMPTS):
        try:
            value = snapshot_fn(research_root, discovery_path)
            return value if isinstance(value, Mapping) else None
        except unavailable as exc:
            if str(exc) != TRANSIENT_SNAPSHOT_REASON:
                raise
            if attempt >= TRANSIENT_SNAPSHOT_ATTEMPTS - 1:
                raise
            time.sleep(TRANSIENT_SNAPSHOT_DELAY_SECONDS)
    return None


def _bar(row: list[Any]) -> dict[str, Any]:
    return {
        "open_time": int(row[0]),
        "open": float(row[1]),
        "high": float(row[2]),
        "low": float(row[3]),
        "close": float(row[4]),
        "base_volume": float(row[5]),
        "close_time": int(row[6]),
        "quote_volume": float(row[7]),
        "trade_count": int(row[8]),
        "taker_buy_base": float(row[9]),
        "taker_buy_quote": float(row[10]),
    }


def _spot_klines(symbol: str, interval: str, limit: int) -> list[dict[str, Any]]:
    rows = _spot("/api/v3/klines", symbol=symbol, interval=interval, limit=limit)
    return [_bar(row) for row in rows]


def _futures_klines(symbol: str, interval: str, limit: int) -> list[dict[str, Any]]:
    rows = _futures("/fapi/v1/klines", symbol=symbol, interval=interval, limit=limit)
    return [_bar(row) for row in rows]


def _ema(values: list[float], period: int) -> float | None:
    if not values:
        return None
    k = 2.0 / (period + 1.0)
    out = values[0]
    for value in values[1:]:
        out = value * k + out * (1.0 - k)
    return out


def _rsi(values: list[float], period: int = 14) -> float | None:
    if len(values) < period + 1:
        return None
    gains = 0.0
    losses = 0.0
    for idx in range(len(values) - period, len(values)):
        delta = values[idx] - values[idx - 1]
        if delta >= 0:
            gains += delta
        else:
            losses -= delta
    if losses == 0:
        return 100.0
    rs = (gains / period) / (losses / period)
    return 100.0 - (100.0 / (1.0 + rs))


def _atr(bars: list[dict[str, Any]], period: int = 14) -> float | None:
    if len(bars) < period + 1:
        return None
    trs: list[float] = []
    for idx in range(1, len(bars)):
        row = bars[idx]
        prev = bars[idx - 1]
        trs.append(
            max(
                row["high"] - row["low"],
                abs(row["high"] - prev["close"]),
                abs(row["low"] - prev["close"]),
            )
        )
    use = trs[-period:]
    return sum(use) / len(use) if use else None


def _pct(start: float | None, end: float | None) -> float | None:
    if start in (None, 0) or end is None:
        return None
    return (end / start - 1.0) * 100.0


def _return_n_bars(bars: list[dict[str, Any]], n: int) -> float | None:
    if len(bars) <= n:
        return None
    return _pct(bars[-n - 1]["close"], bars[-1]["close"])


def _sum(rows: list[dict[str, Any]], key: str) -> float:
    return sum(float(row.get(key) or 0.0) for row in rows)


def _volume_ratio(bars: list[dict[str, Any]], recent: int, prior: int) -> float | None:
    if len(bars) < recent + prior:
        return None
    current = _sum(bars[-recent:], "quote_volume")
    previous_rows = bars[-recent - prior : -recent]
    previous = _sum(previous_rows, "quote_volume")
    if previous <= 0:
        return None
    return current / (previous / prior * recent)


def _taker_buy_ratio(bars: list[dict[str, Any]], n: int) -> float | None:
    rows = bars[-n:] if len(bars) >= n else bars
    total = _sum(rows, "quote_volume")
    if total <= 0:
        return None
    return _sum(rows, "taker_buy_quote") / total


def _tf_payload(interval: str, bars: list[dict[str, Any]]) -> dict[str, Any]:
    closes = [row["close"] for row in bars]
    current = bars[-1]["close"]
    lookback20 = bars[-20:] if len(bars) >= 20 else bars
    prior20 = bars[-40:-20] if len(bars) >= 40 else bars[:-20]
    prior_high = max((x["high"] for x in prior20), default=None)
    prior_low = min((x["low"] for x in prior20), default=None)
    current_high = max((x["high"] for x in lookback20), default=current)
    current_low = min((x["low"] for x in lookback20), default=current)
    ema13 = _ema(closes[-80:], 13)
    ema21 = _ema(closes[-80:], 21)
    ema50 = _ema(closes[-100:], 50)
    return {
        "status": "COMPLETE",
        "interval": interval,
        "bar_count": len(bars),
        "last_bar": bars[-1],
        "bars": bars[-60:],
        "indicators": {
            "ema13": ema13,
            "ema21": ema21,
            "ema50": ema50,
            "rsi14": _rsi(closes, 14),
            "atr14": _atr(bars, 14),
            "price_vs_ema13_pct": _pct(ema13, current) if ema13 else None,
            "price_vs_ema21_pct": _pct(ema21, current) if ema21 else None,
            "price_vs_ema50_pct": _pct(ema50, current) if ema50 else None,
        },
        "structure_inputs": {
            "current_20bar_high": current_high,
            "current_20bar_low": current_low,
            "prior_20bar_high": prior_high,
            "prior_20bar_low": prior_low,
            "higher_high_input": prior_high is not None and current_high > prior_high,
            "higher_low_input": prior_low is not None and current_low > prior_low,
            "lower_high_input": prior_high is not None and current_high < prior_high,
            "lower_low_input": prior_low is not None and current_low < prior_low,
            "close_above_prior_20bar_high": prior_high is not None and current > prior_high,
            "close_below_prior_20bar_low": prior_low is not None and current < prior_low,
        },
        "flow_inputs": {
            "quote_volume_last_bar": bars[-1]["quote_volume"],
            "taker_buy_ratio_last_bar": (
                bars[-1]["taker_buy_quote"] / bars[-1]["quote_volume"]
                if bars[-1]["quote_volume"] > 0
                else None
            ),
            "rvol_last4_vs_prior12": _volume_ratio(bars, 4, 12),
        },
    }


def _positive_quote_budget(value: Any) -> Decimal:
    """A user-supplied quote-asset budget; never assume a trade size."""
    try:
        if isinstance(value, bool) or value is None:
            raise ValueError("EXPLICIT_QUOTE_BUDGET_REQUIRED")
        budget = Decimal(str(value))
        if not budget.is_finite() or budget <= 0 or budget > Decimal("1000000000"):
            raise ValueError("QUOTE_BUDGET_NOT_FINITE_POSITIVE_OR_EXCEEDS_AUDIT_CAP")
        return budget
    except (InvalidOperation, TypeError, OverflowError) as exc:
        raise ValueError("QUOTE_BUDGET_INVALID") from exc


def _visible_depth_buy_budget_research(raw: Mapping[str, Any], budget: Any) -> dict[str, Any]:
    """Bounded 100-level ASK sweep *snapshot* only, never a fill simulation.

    No extra request, fees, exchange filters, user balance, order, or current
    market assertion. The price levels are cancelable immediately after capture.
    """
    amount = _positive_quote_budget(budget)
    blocked = {
        "model": "SPOT_V4_P2A_VISIBLE_ASK_BUDGET_RESEARCH_V1",
        "quote_budget": str(amount),
        "market_order_execution_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "snapshot_is_not_live_event_clock": True,
        "depth_coverage": "TOP_100_PRICE_LEVELS_PER_SIDE_MAX",
        "visible_liquidity_is_cancelable": True,
        "order_filters_not_verified": True,
        "fee_rate_not_verified": True,
        "net_rr_after_fees_slippage_not_verified": True,
        "order_filling_not_guaranteed": True,
    }
    if not isinstance(raw, Mapping):
        return {**blocked, "status": "WAIT_DEPTH_SOURCE_UNVERIFIED"}
    uid = raw.get("lastUpdateId")
    bids, asks = raw.get("bids"), raw.get("asks")
    if (type(uid) is not int or uid <= 0 or not isinstance(bids, list)
        or not isinstance(asks, list)
        or not 1 <= len(bids) <= 100 or not 1 <= len(asks) <= 100):
        return {**blocked, "status": "WAIT_DEPTH_SOURCE_UNVERIFIED"}

    def decode(rows: list[Any], *, descending: bool) -> list[tuple[Decimal, Decimal]] | None:
        result = []
        prev = None
        for level in rows:
            if not isinstance(level, (list, tuple)) or len(level) != 2:
                return None
            try:
                price, qty = Decimal(str(level[0])), Decimal(str(level[1]))
            except (InvalidOperation, TypeError, ValueError, OverflowError):
                return None
            if (not price.is_finite() or not qty.is_finite()
                or price <= 0 or qty <= 0
                or price > Decimal("1e30") or qty > Decimal("1e30")):
                return None
            if prev is not None and ((price >= prev) if descending else (price <= prev)):
                return None
            prev = price
            result.append((price, qty))
        return result

    b = decode(bids, descending=True)
    a = decode(asks, descending=False)
    if not b or not a or b[0][0] >= a[0][0]:
        return {**blocked, "status": "WAIT_DEPTH_LEVELS_UNVERIFIED"}
    left = amount
    acquired = Decimal("0")
    spent = Decimal("0")
    levels = 0
    for price, size in a:
        available_quote = price * size
        spend = min(available_quote, left)
        if spend <= 0:
            break
        spent += spend
        acquired += spend / price
        left -= spend
        levels += 1
        if left <= 0:
            break
    covered = left <= 0
    if not covered or acquired <= 0:
        return {
            **blocked, "status": "WAIT_VISIBLE_ASK_L100_INSUFFICIENT",
            "visible_budget_covered": False,
            "visible_ask_quote_notional": str(sum(p*q for p,q in a)),
            "visible_ask_levels": len(a),
            "quote_budget_not_covered": str(max(left, Decimal("0"))),
        }
    vwap = spent / acquired
    gross_slippage = (vwap / a[0][0] - Decimal("1")) * Decimal("100")
    return {
        **blocked, "status": "VISIBLE_L100_BUDGET_COVERED_RESEARCH_ONLY",
        "visible_budget_covered": True,
        "best_ask_snapshot": str(a[0][0]),
        "modeled_base_quantity_without_filters": str(acquired),
        "modeled_buy_vwap_without_fees": str(vwap),
        "modeled_gross_ask_sweep_pct": str(gross_slippage),
        "visible_ask_levels_consumed": levels,
        "visible_ask_levels": len(a),
        "exchange_last_update_id": uid,
        "exchange_last_update_id_is_timestamp": False,
        "trade_authorized": False,
    }


def _orderbook_summary(symbol: str, *, quote_budget: Decimal | None = None) -> dict[str, Any]:
    book = _spot("/api/v3/depth", symbol=symbol, limit=100)
    # This is LOCAL retrieval time, never Binance exchange execution
    # time. lastUpdateId is a sequence number, NOT a timestamp.
    captured_utc = datetime.now(UTC).isoformat()
    update_id = book.get("lastUpdateId")
    bids = [[float(x[0]), float(x[1])] for x in book.get("bids", [])]
    asks = [[float(x[0]), float(x[1])] for x in book.get("asks", [])]
    if not bids or not asks:
        return {
            "status": "UNAVAILABLE", "reason": "EMPTY_ORDER_BOOK",
            **({"visible_buy_budget_research": _visible_depth_buy_budget_research(book, quote_budget)}
               if quote_budget is not None else {}),
        }
    best_bid = bids[0][0]
    best_ask = asks[0][0]
    mid = (best_bid + best_ask) / 2.0

    def notional(side: list[list[float]], pct: float, bid: bool) -> float:
        if bid:
            use = [x for x in side if x[0] >= mid * (1.0 - pct)]
        else:
            use = [x for x in side if x[0] <= mid * (1.0 + pct)]
        return sum(price * qty for price, qty in use)

    depths: dict[str, Any] = {}
    for label, pct in (("0.25pct", 0.0025), ("0.5pct", 0.005), ("1pct", 0.01)):
        bid_n = notional(bids, pct, True)
        ask_n = notional(asks, pct, False)
        total = bid_n + ask_n
        depths[label] = {
            "bid_notional": bid_n,
            "ask_notional": ask_n,
            "bid_share": bid_n / total if total else None,
        }
    simulation = (
        _visible_depth_buy_budget_research(book, quote_budget)
        if quote_budget is not None else None
    )
    return {
        **({"visible_buy_budget_research": simulation} if simulation else {}),
        "status": "COMPLETE",
        "source_id": "BINANCE_SPOT_BTCUSDT_DEPTH_L100" if symbol == "BTCUSDT" else "BINANCE_SPOT_DEPTH_L100",
        "observed_at_utc": captured_utc,
        "timestamp_origin": "LOCAL_CLIENT_RESPONSE_RECEIVED_AT_NOT_EXCHANGE_EVENT_TIME",
        "exchange_last_update_id": update_id,
        "exchange_last_update_id_kind": "ORDER_BOOK_SEQUENCE_NOT_TIMESTAMP",
        "source_endpoint": "/api/v3/depth",
        "requested_depth_limit": 100,
        "best_bid": best_bid,
        "best_ask": best_ask,
        "spread_pct": (best_ask - best_bid) / mid * 100.0 if mid else None,
        "depth": depths,
    }


def _premium_funding_snapshot(raw: Mapping[str, Any] | None) -> dict[str, Any]:
    """Normalize Binance USD-M premiumIndex without losing native clock.

    premiumIndex.time is the mark/funding *quote snapshot* timestamp, not
    the previous funding payment's settlement timestamp. nextFundingTime
    is forward-looking. Rate 0.0 is a legitimate numeric observation.
    """
    premium = raw if isinstance(raw, Mapping) else {}
    exchange_time = premium.get("time")
    if isinstance(exchange_time, bool) or not isinstance(exchange_time, (int, str)):
        exchange_time = None
    else:
        try:
            exchange_time = int(exchange_time)
            if exchange_time < 946684800000:
                exchange_time = None
        except (ValueError, TypeError, OverflowError):
            exchange_time = None

    def amount(field: str) -> float | None:
        value = premium.get(field)
        if value is None or value == "":
            return None
        try:
            return float(value)
        except (TypeError, ValueError, OverflowError):
            return None

    rate = amount("lastFundingRate")
    return {
        "status": "COMPLETE" if premium else "UNAVAILABLE",
        "mark_price": amount("markPrice"),
        "index_price": amount("indexPrice"),
        "last_funding_rate": rate,
        "last_funding_rate_pct": rate * 100 if rate is not None else None,
        "next_funding_time": premium.get("nextFundingTime"),
        "premium_snapshot_exchange_time_ms": exchange_time,
        "premium_snapshot_time_source": (
            "BINANCE_USDM_PREMIUM_INDEX.time" if exchange_time is not None else None
        ),
        "last_funding_settlement_time_ms": None,
        "last_funding_settlement_observed": False,
    }


def _safe(errors: list[dict[str, Any]], tag: str, fn: Callable[[], Any], default: Any) -> Any:
    try:
        return fn()
    except Exception as exc:
        errors.append(
            {
                "source": tag,
                "error_type": type(exc).__name__,
                "error": str(exc)[:500],
            }
        )
        return default


def _market_asset_summary(symbol: str, bars_1h: list[dict[str, Any]]) -> dict[str, Any]:
    current = bars_1h[-1]["close"]
    return {
        "symbol": symbol,
        "price": current,
        "return_1h_pct": _return_n_bars(bars_1h, 1),
        "return_4h_pct": _return_n_bars(bars_1h, 4),
        "return_24h_pct": _return_n_bars(bars_1h, 24),
        "high_24h": max((x["high"] for x in bars_1h[-24:]), default=None),
        "low_24h": min((x["low"] for x in bars_1h[-24:]), default=None),
        "ema13_1h": _ema([x["close"] for x in bars_1h[-60:]], 13),
        "ema21_1h": _ema([x["close"] for x in bars_1h[-60:]], 21),
        "rsi14_1h": _rsi([x["close"] for x in bars_1h], 14),
    }


def _dominance_context(errors: list[dict[str, Any]]) -> dict[str, Any]:
    payload = _safe(errors, "coingecko.global", lambda: _coingecko("/api/v3/global"), {})
    data = payload.get("data") if isinstance(payload, Mapping) else None
    if not isinstance(data, Mapping):
        return {
            "status": "UNAVAILABLE",
            "btc_d_pct": None,
            "usdt_d_pct": None,
            "source": "COINGECKO_GLOBAL",
        }
    pct_map = data.get("market_cap_percentage")
    pct_map = pct_map if isinstance(pct_map, Mapping) else {}
    return {
        "status": "COMPLETE",
        "btc_d_pct": pct_map.get("btc"),
        "eth_d_pct": pct_map.get("eth"),
        "usdt_d_pct": pct_map.get("usdt"),
        "total_market_cap_usd": (
            data.get("total_market_cap", {}).get("usd")
            if isinstance(data.get("total_market_cap"), Mapping)
            else None
        ),
        "market_cap_change_24h_pct": data.get("market_cap_change_percentage_24h_usd"),
        "active_cryptocurrencies": data.get("active_cryptocurrencies"),
        "source": "COINGECKO_GLOBAL",
    }


def _oi_summary(history: list[Mapping[str, Any]]) -> dict[str, Any]:
    rows = [
        {
            "timestamp": int(row["timestamp"]),
            "open_interest": float(row["sumOpenInterest"]),
            "open_interest_value": float(row["sumOpenInterestValue"]),
        }
        for row in history
        if isinstance(row, Mapping)
        and row.get("sumOpenInterest") is not None
        and row.get("sumOpenInterestValue") is not None
    ]
    if not rows:
        return {"status": "UNAVAILABLE"}

    def change(hours: int) -> float | None:
        idx = max(0, len(rows) - 1 - hours)
        return _pct(rows[idx]["open_interest_value"], rows[-1]["open_interest_value"])

    min_row = min(rows, key=lambda x: x["open_interest_value"])
    return {
        "status": "COMPLETE",
        "current_open_interest": rows[-1]["open_interest"],
        "current_open_interest_value": rows[-1]["open_interest_value"],
        "change_1h_pct": change(1),
        "change_8h_pct": change(8),
        "change_24h_pct": change(24),
        "history_72h": rows,
        "oi_since_base_inputs": {
            "status": "REQUIRES_REASONING",
            "lowest_72h_open_interest_value": min_row["open_interest_value"],
            "lowest_72h_timestamp": min_row["timestamp"],
            "current_vs_lowest_72h_pct": _pct(
                min_row["open_interest_value"], rows[-1]["open_interest_value"]
            ),
            "canonical_price_base_anchor": None,
            "note": "72h OI low is evidence only; assistant must align OI with validated price base.",
        },
    }


def _latest_ratio(rows: Any, long_key: str = "longShortRatio") -> dict[str, Any]:
    if not isinstance(rows, list) or not rows:
        return {"status": "UNAVAILABLE"}
    row = rows[-1]
    if not isinstance(row, Mapping):
        return {"status": "UNAVAILABLE"}
    return {
        "status": "COMPLETE",
        "timestamp": row.get("timestamp"),
        "long_short_ratio": float(row[long_key]) if row.get(long_key) is not None else None,
        "long_account": float(row["longAccount"]) if row.get("longAccount") is not None else None,
        "short_account": float(row["shortAccount"]) if row.get("shortAccount") is not None else None,
    }


def _fib_inputs(bars_15m: list[dict[str, Any]]) -> dict[str, Any]:
    rows = bars_15m[-96:] if len(bars_15m) >= 96 else bars_15m
    low_row = min(rows, key=lambda x: x["low"])
    high_row = max(rows, key=lambda x: x["high"])
    low = low_row["low"]
    high = high_row["high"]
    width = high - low
    retr = {}
    for ratio in (0.236, 0.382, 0.5, 0.618, 0.786):
        retr[str(ratio)] = {
            "bullish_retracement_from_high": high - width * ratio,
            "bearish_retracement_from_low": low + width * ratio,
        }
    ext = {}
    for ratio in (1.272, 1.414, 1.618, 2.0):
        ext[str(ratio)] = {
            "bullish_extension": low + width * ratio,
            "bearish_extension": high - width * ratio,
        }
    pivot = low_row if low_row["open_time"] > high_row["open_time"] else high_row
    pivot_kind = "LOW" if pivot is low_row else "HIGH"
    pivot_time = datetime.fromtimestamp(pivot["open_time"] / 1000.0, tz=UTC)
    fib_time = {
        str(n): {
            "utc": (pivot_time + timedelta(minutes=15 * n)).isoformat(),
            "wib": (pivot_time + timedelta(minutes=15 * n)).astimezone(WIB).isoformat(),
        }
        for n in (5, 8, 13, 21)
    }
    return {
        "status": "COMPLETE",
        "direction_not_inferred": True,
        "swing_24h": {
            "low": low,
            "low_time": low_row["open_time"],
            "high": high,
            "high_time": high_row["open_time"],
            "range_pct": _pct(low, high),
        },
        "retracements": retr,
        "extensions": ext,
        "fib_time": {
            "mechanical_pivot_kind": pivot_kind,
            "mechanical_pivot_time": pivot["open_time"],
            "windows": fib_time,
            "note": "Fib Time is activation/turning-point input, not direction.",
        },
    }


def collect_live_data(
    symbol: str,
    web_snapshot: Mapping[str, Any] | None,
    *,
    visible_buy_quote_budget: Decimal | None = None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    errors: list[dict[str, Any]] = []
    symbol = symbol.upper()

    tech_bars: dict[str, list[dict[str, Any]]] = {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {
            pool.submit(_spot_klines, symbol, tf, TF_LIMITS[tf]): tf
            for tf in TIMEFRAMES
        }
        for future in as_completed(futures):
            tf = futures[future]
            try:
                tech_bars[tf] = future.result()
            except Exception as exc:
                errors.append(
                    {
                        "source": f"binance.spot.klines.{symbol}.{tf}",
                        "error_type": type(exc).__name__,
                        "error": str(exc)[:500],
                    }
                )
                tech_bars[tf] = []

    if not tech_bars.get("1h") or not tech_bars.get("15m") or not tech_bars.get("5m"):
        raise RuntimeError("SOP_DATA_PACKET_CORE_SPOT_KLINES_UNAVAILABLE")

    flow_decision_at = datetime.now(UTC)
    spot_taker_flow = FLOW_MODEL.build_symbol_evidence(
        symbol=symbol,
        bars_5m=tech_bars["5m"],
        decision_at=flow_decision_at,
        observed_at=flow_decision_at,
        source_snapshot_id=(
            f"SOP_ANALYSIS_DATA_PACKET_V2:{symbol}:"
            f"{int(flow_decision_at.timestamp())}"
        ),
    )
    FLOW_MODEL.validate_symbol_evidence(spot_taker_flow)

    btc_1h = _safe(
        errors,
        "binance.spot.BTCUSDT.1h",
        lambda: _spot_klines("BTCUSDT", "1h", 40),
        [],
    )
    eth_1h = _safe(
        errors,
        "binance.spot.ETHUSDT.1h",
        lambda: _spot_klines("ETHUSDT", "1h", 40),
        [],
    )
    ethbtc_1h = _safe(
        errors,
        "binance.spot.ETHBTC.1h",
        lambda: _spot_klines("ETHBTC", "1h", 40),
        [],
    )
    dominance = _dominance_context(errors)

    tf_labels = {"1d": "D1", "12h": "12H", "8h": "8H", "6h": "6H", "4h": "4H", "1h": "1H", "15m": "15M", "5m": "5M"}
    technical_timeframes = {
        tf_labels[tf]: _tf_payload(tf, bars)
        for tf, bars in tech_bars.items()
        if bars
    }
    technical_status = "COMPLETE" if len(technical_timeframes) == len(TIMEFRAMES) else "PARTIAL"
    technical = {
        "status": technical_status,
        "timeframes": technical_timeframes,
        "required_order": ["D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M"],
        "setup_authority_tf": "1H",
        "entry_structure_tf": "15M",
        "precision_execution_tf": "5M",
        "direction_is_not_preclassified": True,
    }

    candidate_1h = tech_bars["1h"]
    current_price = candidate_1h[-1]["close"]
    btc_summary = _market_asset_summary("BTCUSDT", btc_1h) if btc_1h else {"status": "UNAVAILABLE"}
    eth_summary = _market_asset_summary("ETHUSDT", eth_1h) if eth_1h else {"status": "UNAVAILABLE"}
    ethbtc_summary = _market_asset_summary("ETHBTC", ethbtc_1h) if ethbtc_1h else {"status": "UNAVAILABLE"}

    web_meta = web_snapshot.get("metadata") if isinstance(web_snapshot, Mapping) else None
    web_meta = web_meta if isinstance(web_meta, Mapping) else {}
    market_regime = {
        "status": "PARTIAL",
        "btc": btc_summary,
        "eth": eth_summary,
        "eth_btc": ethbtc_summary,
        "dominance": dominance,
        "alt_breadth": {
            "status": "PARTIAL",
            "unified_bs_crypto_universe": web_meta.get("canonical_crypto_universe"),
            "stage1_selected": web_meta.get("stage1_selected"),
            "stage2_selected": web_meta.get("stage2_selected"),
            "flow_qualified": web_meta.get("flow_qualified"),
            "note": "Unified BS breadth is supplemental; assistant may enrich broad-market breadth externally.",
        },
        "macro": {
            "status": "REQUIRES_EXTERNAL_VERIFICATION",
            "events": [],
            "note": "Use public research at analysis time; do not infer.",
        },
        "verdict": None,
        "reasoning_required": True,
    }

    candidate_stage = {
        "status": "COMPLETE",
        "current_price": current_price,
        "return_1h_pct": _return_n_bars(candidate_1h, 1),
        "return_4h_pct": _return_n_bars(candidate_1h, 4),
        "return_24h_pct": _return_n_bars(candidate_1h, 24),
        "distance_to_24h_high_pct": _pct(
            current_price,
            max((x["high"] for x in candidate_1h[-24:]), default=current_price),
        ),
        "distance_from_24h_low_pct": _pct(
            min((x["low"] for x in candidate_1h[-24:]), default=current_price),
            current_price,
        ),
        "volume_acceleration_1h": _volume_ratio(candidate_1h, 1, 8),
        "taker_buy_ratio_1h": _taker_buy_ratio(candidate_1h, 1),
        "classification": None,
        "allowed_classes": [
            "PRE_EXPANSION_BASE",
            "EARLY_EXPANSION",
            "CONTINUATION",
            "VERTICAL_PARABOLIC",
            "EXHAUSTION_DISTRIBUTION",
        ],
        "reasoning_required": True,
    }

    fundamental = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION",
        "catalyst": None,
        "freshness": None,
        "token_impact": None,
        "narrative": None,
        "assistant_enrichment_required": True,
        "rule": "Fundamental context cannot convert technical FAIL into BUY.",
    }

    candidate_ret = {
        "1h": _return_n_bars(candidate_1h, 1),
        "4h": _return_n_bars(candidate_1h, 4),
        "24h": _return_n_bars(candidate_1h, 24),
    }
    btc_ret = {
        "1h": _return_n_bars(btc_1h, 1) if btc_1h else None,
        "4h": _return_n_bars(btc_1h, 4) if btc_1h else None,
        "24h": _return_n_bars(btc_1h, 24) if btc_1h else None,
    }
    rs_values = {
        key: (
            candidate_ret[key] - btc_ret[key]
            if candidate_ret[key] is not None and btc_ret[key] is not None
            else None
        )
        for key in ("1h", "4h", "24h")
    }
    pullback = None
    if btc_1h and len(candidate_1h) >= 24:
        btc_rows = btc_1h[-24:]
        coin_rows = candidate_1h[-24:]
        paired = min(len(btc_rows), len(coin_rows))
        worst_idx = min(
            range(1, paired),
            key=lambda idx: _pct(btc_rows[idx - 1]["close"], btc_rows[idx]["close"]) or 0.0,
        )
        btc_move = _pct(btc_rows[worst_idx - 1]["close"], btc_rows[worst_idx]["close"])
        coin_move = _pct(coin_rows[worst_idx - 1]["close"], coin_rows[worst_idx]["close"])
        pullback = {
            "btc_move_pct": btc_move,
            "coin_move_pct": coin_move,
            "coin_minus_btc_pct": (
                coin_move - btc_move
                if coin_move is not None and btc_move is not None
                else None
            ),
            "timestamp": btc_rows[worst_idx]["open_time"],
        }

    rs = {
        "status": "COMPLETE" if btc_1h else "PARTIAL",
        "coin_returns_pct": candidate_ret,
        "btc_returns_pct": btc_ret,
        "rs_coin_minus_btc_pct": rs_values,
        "btc_pullback_reaction": pullback,
        "downside_resilience_input": (
            pullback is not None
            and pullback.get("btc_move_pct") is not None
            and pullback.get("btc_move_pct") < 0
            and pullback.get("coin_minus_btc_pct") is not None
            and pullback.get("coin_minus_btc_pct") > 0
        ),
        "verdict": None,
        "reasoning_required": True,
    }

    order_book = _safe(
        errors,
        f"binance.spot.orderbook.{symbol}",
        lambda: _orderbook_summary(
            symbol, quote_budget=visible_buy_quote_budget
        ),
        {"status": "UNAVAILABLE"},
    )

    futures_errors_before = len(errors)
    premium = _safe(
        errors,
        f"binance.futures.premium.{symbol}",
        lambda: _futures("/fapi/v1/premiumIndex", symbol=symbol),
        {},
    )
    oi_hist = _safe(
        errors,
        f"binance.futures.oi_hist.{symbol}",
        lambda: _futures(
            "/futures/data/openInterestHist",
            symbol=symbol,
            period="1h",
            limit=73,
        ),
        [],
    )
    global_ls = _safe(
        errors,
        f"binance.futures.global_long_short.{symbol}",
        lambda: _futures(
            "/futures/data/globalLongShortAccountRatio",
            symbol=symbol,
            period="1h",
            limit=2,
        ),
        [],
    )
    top_accounts = _safe(
        errors,
        f"binance.futures.top_accounts.{symbol}",
        lambda: _futures(
            "/futures/data/topLongShortAccountRatio",
            symbol=symbol,
            period="1h",
            limit=2,
        ),
        [],
    )
    top_positions = _safe(
        errors,
        f"binance.futures.top_positions.{symbol}",
        lambda: _futures(
            "/futures/data/topLongShortPositionRatio",
            symbol=symbol,
            period="1h",
            limit=2,
        ),
        [],
    )
    taker_ls = _safe(
        errors,
        f"binance.futures.taker_long_short.{symbol}",
        lambda: _futures(
            "/futures/data/takerlongshortRatio",
            symbol=symbol,
            period="1h",
            limit=2,
        ),
        [],
    )
    futures_15m = _safe(
        errors,
        f"binance.futures.klines.{symbol}.15m",
        lambda: _futures_klines(symbol, "15m", 20),
        [],
    )

    spot_15m = tech_bars["15m"]
    spot_last4 = spot_15m[-4:]
    futures_last4 = futures_15m[-4:] if futures_15m else []
    spot_q = _sum(spot_last4, "quote_volume")
    fut_q = _sum(futures_last4, "quote_volume")
    # Uses only original Binance candle timestamps; no additional HTTP
    # request. Existing rolling stats remain as legacy SOP V2 fields.
    closed_15m_flow = (
        CLOSED_15M_MODEL.summarize_m9b_closed_15m_flow(
            spot_15m,futures_15m,as_of=datetime.now(UTC),
        ) if symbol=="BTCUSDT" else {
            "schema":CLOSED_15M_MODEL.SCHEMA,
            "status":"NOT_APPLICABLE_NON_BTC",
            "uses_forming_candles":False,
            "decision_authority":"NONE",
            "execution_effect":"NONE",
        }
    )
    futures_available = bool(premium) and bool(oi_hist)
    funding = _premium_funding_snapshot(premium)
    flow = {
        "status": "COMPLETE" if futures_available and order_book.get("status") == "COMPLETE" else "PARTIAL",
        "spot": {
            "volume_1h_quote": spot_q,
            "rvol_1h_vs_prior3h": _volume_ratio(spot_15m, 4, 12),
            "taker_buy_ratio_1h": _taker_buy_ratio(spot_15m, 4),
            "taker_flow_v1": spot_taker_flow,
        },
        "futures": {
            "available": futures_available,
            # Original Binance USD-M rows allow the M9B reader to
            # recompute/verify closed-15M taker flow, not trust a claim.
            "klines_15m": futures_15m,
            "open_interest": _oi_summary(oi_hist),
            "funding": funding,
            "global_long_short": _latest_ratio(global_ls),
            "top_trader_accounts": _latest_ratio(top_accounts),
            "top_trader_positions": _latest_ratio(top_positions),
            "taker_long_short": (
                {
                    "status": "COMPLETE",
                    "timestamp": taker_ls[-1].get("timestamp"),
                    "buy_sell_ratio": float(taker_ls[-1]["buySellRatio"])
                    if taker_ls and taker_ls[-1].get("buySellRatio") is not None
                    else None,
                    "buy_vol": float(taker_ls[-1]["buyVol"])
                    if taker_ls and taker_ls[-1].get("buyVol") is not None
                    else None,
                    "sell_vol": float(taker_ls[-1]["sellVol"])
                    if taker_ls and taker_ls[-1].get("sellVol") is not None
                    else None,
                }
                if taker_ls
                else {"status": "UNAVAILABLE"}
            ),
            "volume_1h_quote": fut_q if futures_last4 else None,
            "taker_buy_ratio_1h": _taker_buy_ratio(futures_15m, 4)
            if futures_15m
            else None,
        },
        "closed_15m_flow": closed_15m_flow,
        "spot_vs_futures": {
            "spot_quote_volume_1h": spot_q,
            "futures_quote_volume_1h": fut_q if futures_last4 else None,
            "futures_to_spot_volume_ratio": fut_q / spot_q if spot_q and futures_last4 else None,
            "spot_taker_buy_ratio_1h": _taker_buy_ratio(spot_15m, 4),
            "futures_taker_buy_ratio_1h": _taker_buy_ratio(futures_15m, 4)
            if futures_15m
            else None,
        },
        "order_book": order_book,
        "verdict": None,
        "reasoning_required": True,
    }

    bars5 = tech_bars["5m"]
    bars15 = tech_bars["15m"]
    bars1h = tech_bars["1h"]
    bars4h = tech_bars.get("4h", [])
    close15 = [x["close"] for x in bars15]
    ema13_15 = _ema(close15[-80:], 13)
    ema21_15 = _ema(close15[-80:], 21)
    last6 = bars15[-6:]
    above_ema13_count = sum(
        1 for row in last6 if ema13_15 is not None and row["close"] >= ema13_15
    )
    entry = {
        "status": "COMPLETE",
        "current_price": current_price,
        "micro_5m": {
            "recent_12bar_high": max(x["high"] for x in bars5[-12:]),
            "recent_12bar_low": min(x["low"] for x in bars5[-12:]),
            "ema13": _ema([x["close"] for x in bars5[-80:]], 13),
            "ema21": _ema([x["close"] for x in bars5[-80:]], 21),
        },
        "entry_15m": {
            "recent_20bar_high": max(x["high"] for x in bars15[-20:]),
            "recent_20bar_low": min(x["low"] for x in bars15[-20:]),
            "ema13": ema13_15,
            "ema21": ema21_15,
            "ema13_acceptance_count_last6": above_ema13_count,
            "anti_chase_acceptance_4_to_6_input": above_ema13_count >= 4,
        },
        "setup_1h": {
            "recent_20bar_high": max(x["high"] for x in bars1h[-20:]),
            "recent_20bar_low": min(x["low"] for x in bars1h[-20:]),
        },
        "execution_class": None,
        "aggressive_entry": None,
        "ideal_entry": None,
        "breakout_entry": None,
        "retest_entry": None,
        "chase_above": None,
        "reasoning_required": True,
    }

    astronacci = _fib_inputs(bars15)

    astro_bazi = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION",
        "current_window": None,
        "main_window": None,
        "peak_window": None,
        "secondary_window": None,
        "astro_strength": None,
        "bazi_strength": None,
        "rule": "If exact calendar/aspect data is not verified, use only Fib/Astronacci timing.",
    }

    d1 = tech_bars.get("1d", [])
    high_7d = max((x["high"] for x in d1[-7:]), default=None)
    high_30d = max((x["high"] for x in d1[-30:]), default=None)
    low_30d = min((x["low"] for x in d1[-30:]), default=None)
    high_24h = max((x["high"] for x in candidate_1h[-24:]), default=None)
    magnitude = {
        "status": "COMPLETE",
        "current_price": current_price,
        "room_to_24h_high_pct": _pct(current_price, high_24h),
        "room_to_7d_high_pct": _pct(current_price, high_7d),
        "room_to_30d_high_pct": _pct(current_price, high_30d),
        "distance_from_30d_low_pct": _pct(low_30d, current_price),
        "historical_high_inputs": {
            "24h_high": high_24h,
            "7d_high": high_7d,
            "30d_high": high_30d,
        },
        "bucket": None,
        "allowed_buckets": [
            "NORMAL_5_15",
            "STRONG_15_30",
            "MAJOR_30_50",
            "EXTREME_50_100",
            "PARABOLIC_100_300",
            "HYPER_300_1000",
            "LSK_CLASS_GT_1000",
        ],
        "canonical_pump_anchor": None,
        "major_supply": None,
        "reasoning_required": True,
    }

    oi_block = flow["futures"]["open_interest"]
    hyper = {
        "status": "COMPLETE" if futures_available else "PARTIAL",
        "base_accumulation_inputs": {
            "range_24h_pct": _pct(
                min(x["low"] for x in candidate_1h[-24:]),
                max(x["high"] for x in candidate_1h[-24:]),
            ),
            "distance_from_24h_low_pct": candidate_stage["distance_from_24h_low_pct"],
        },
        "oi_reservoir": oi_block,
        "relative_strength": rs_values,
        "volume_expansion": {
            "spot_rvol_1h_vs_prior3h": flow["spot"]["rvol_1h_vs_prior3h"],
            "spot_taker_buy_ratio_1h": flow["spot"]["taker_buy_ratio_1h"],
            "futures_to_spot_volume_ratio": flow["spot_vs_futures"]["futures_to_spot_volume_ratio"],
        },
        "squeeze_condition_inputs": {
            "funding_rate_pct": funding.get("last_funding_rate_pct"),
            "global_long_short": flow["futures"]["global_long_short"],
            "top_trader_positions": flow["futures"]["top_trader_positions"],
            "taker_long_short": flow["futures"]["taker_long_short"],
        },
        "phase": None,
        "hyper_status": None,
        "reasoning_required": True,
    }

    fib_ext = astronacci.get("extensions", {})
    target = {
        "status": "COMPLETE",
        "current_price": current_price,
        "resistance_inputs": {
            "5m_high": max(x["high"] for x in bars5[-12:]),
            "15m_high": max(x["high"] for x in bars15[-20:]),
            "1h_high": max(x["high"] for x in bars1h[-24:]),
            "4h_high": max((x["high"] for x in bars4h[-20:]), default=None),
            "7d_high": high_7d,
            "30d_high": high_30d,
        },
        "fib_extensions": fib_ext,
        "tp1": None,
        "tp2": None,
        "tp3": None,
        "extended": None,
        "continuation_recheck_required_when_initial_target_hit": True,
        "reasoning_required": True,
    }

    invalidation = {
        "status": "COMPLETE",
        "micro": {
            "recent_5m_low": min(x["low"] for x in bars5[-12:]),
            "ema13_5m": _ema([x["close"] for x in bars5[-80:]], 13),
            "ema21_5m": _ema([x["close"] for x in bars5[-80:]], 21),
        },
        "15m": {
            "recent_low": min(x["low"] for x in bars15[-20:]),
            "ema13": ema13_15,
            "ema21": ema21_15,
        },
        "1h": {
            "recent_low": min(x["low"] for x in bars1h[-20:]),
            "ema13": _ema([x["close"] for x in bars1h[-60:]], 13),
            "ema21": _ema([x["close"] for x in bars1h[-60:]], 21),
        },
        "4h": {
            "recent_low": min((x["low"] for x in bars4h[-20:]), default=None),
            "ema13": _ema([x["close"] for x in bars4h[-60:]], 13) if bars4h else None,
            "ema21": _ema([x["close"] for x in bars4h[-60:]], 21) if bars4h else None,
        },
        "selected_invalidation": None,
        "reasoning_required": True,
    }

    live = {
        "market_regime": market_regime,
        "candidate_stage_inputs": candidate_stage,
        "fundamental_catalyst": fundamental,
        "technical_smc": technical,
        "relative_strength_vs_btc": rs,
        "flow_positioning": flow,
        "entry_quality_inputs": entry,
        "astronacci_inputs": astronacci,
        "astro_bazi": astro_bazi,
        "magnitude_inputs": magnitude,
        "hyper_pump_inputs": hyper,
        "target_inputs": target,
        "invalidation_inputs": invalidation,
    }
    return live, errors



def _load_json_mapping(path: Path) -> Mapping[str, Any] | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, Mapping) else None


def _merge_source_snapshots(*sources: Mapping[str, Any] | None) -> Mapping[str, Any] | None:
    present = [dict(x) for x in sources if isinstance(x, Mapping)]
    if not present:
        return None
    base = present[0]
    merged_rows: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for src in present:
        rows = src.get("rows")
        if isinstance(rows, list):
            for row in rows:
                if not isinstance(row, Mapping):
                    continue
                key = (
                    str(row.get("symbol") or "").upper(),
                    str(row.get("decision_id") or row.get("last_qualified_at") or row.get("observed_at") or ""),
                )
                if key not in seen:
                    seen.add(key)
                    merged_rows.append(dict(row))
        for container_key in ("symbols", "by_symbol", "state", "contexts"):
            container = src.get(container_key)
            if isinstance(container, Mapping):
                existing = base.get(container_key)
                combined = dict(existing) if isinstance(existing, Mapping) else {}
                combined.update({str(k): dict(v) for k, v in container.items() if isinstance(v, Mapping)})
                base[container_key] = combined
    if merged_rows:
        base["rows"] = merged_rows
    # Some persisted state files keep symbol rows directly at top-level.
    for src in present[1:]:
        for key, value in src.items():
            if key not in base and isinstance(value, Mapping) and str(value.get("symbol") or "").upper() == str(key).upper():
                base[key] = dict(value)
    return base


def _read_symbol_events(path: Path, symbol: str, limit: int = 100) -> list[dict[str, Any]]:
    if not path.is_file():
        return []
    wanted = symbol.upper()
    out: list[dict[str, Any]] = []
    try:
        with path.open("r", encoding="utf-8") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if not isinstance(row, Mapping):
                    continue
                if str(row.get("symbol") or "").upper() != wanted:
                    continue
                if row.get("decision_authority") not in (None, "NONE"):
                    continue
                if row.get("execution_effect") not in (None, "NONE"):
                    continue
                out.append(dict(row))
    except OSError:
        return []
    return out[-limit:]


def _load_sonar_handoff_sources(research_root: Path, symbol: str) -> tuple[dict[str, Mapping[str, Any]], dict[str, list[Mapping[str, Any]]]]:
    def load(rel: str) -> Mapping[str, Any] | None:
        return _load_json_mapping(research_root / rel)

    sources: dict[str, Mapping[str, Any]] = {}
    candidates = {
        "micro_sonar": _merge_source_snapshots(
            load("spot_v4_micro_sonar_observer_v1/latest.json"),
            load("spot_v4_micro_sonar_observer_v1/state.json"),
        ),
        "attention_sonar": _merge_source_snapshots(
            load("spot_v4_unified_attention_sonar_v1/latest.json"),
            load("spot_v4_unified_attention_sonar_v1/state.json"),
        ),
        "fast_strength": _merge_source_snapshots(
            load("spot_v4_fast_strength_ingress_v1/latest.json"),
            load("spot_v4_fast_strength_ingress_v1/state.json"),
        ),
        "major_mover_precursor": load("spot_v4_major_mover_precursor_v1/latest.json"),
        "fast_qualification": _merge_source_snapshots(
            load("spot_v4_sonar_fast_qualification_v1/latest.json"),
            load("spot_v4_sonar_fast_qualification_v1/state.json"),
        ),
        "entry_decision": _merge_source_snapshots(
            load("spot_v4_sonar_entry_decision_v1/fresh_registry.json"),
            load("spot_v4_sonar_entry_decision_v1/latest.json"),
            load("spot_v4_sonar_entry_decision_v1/state.json"),
        ),
    }
    for key, value in candidates.items():
        if isinstance(value, Mapping):
            sources[key] = value

    events: dict[str, list[Mapping[str, Any]]] = {
        "attention_sonar": _read_symbol_events(
            research_root / "spot_v4_unified_attention_sonar_v1/events.jsonl", symbol
        ),
        "entry_decision": _read_symbol_events(
            research_root / "spot_v4_sonar_entry_decision_v1/events.jsonl", symbol
        ),
        "fast_strength": _read_symbol_events(
            research_root / "spot_v4_fast_strength_ingress_v1/events.jsonl", symbol
        ),
    }
    return sources, events


def _write(path: Path | None, payload: Mapping[str, Any]) -> None:
    text = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False, default=str) + "\n"
    if path is None:
        print(text, end="")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build SOP_ANALYSIS_DATA_PACKET_V2 from canonical SOP V2 data requirements."
    )
    parser.add_argument("view", choices=("symbol",))
    parser.add_argument("--symbol", required=True)
    parser.add_argument("--research-root", type=Path, default=DEFAULT_RESEARCH_ROOT)
    parser.add_argument("--discovery", type=Path, default=DEFAULT_DISCOVERY)
    parser.add_argument("--web-adapter", type=Path, default=DEFAULT_WEB_ADAPTER)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--visible-buy-quote-budget",
        help="Explicit quote-asset budget for bounded current L100 ask-depth RESEARCH. "
             "No order, fee/filter/guaranteed fill inference; omission changes nothing.",
    )
    parser.add_argument(
        "--no-unified-bs",
        action="store_true",
        help="Skip supplemental Unified BS/VPS context; Binance/public data still load.",
    )
    parser.add_argument(
        "--no-sonar-context",
        action="store_true",
        help="Skip persisted Sonar/Micro/FAST-strength handoff evidence.",
    )
    args = parser.parse_args()

    snapshot = None
    source_errors: list[dict[str, Any]] = []
    if not args.no_unified_bs:
        try:
            snapshot = _load_adapter_snapshot(
                research_root=args.research_root,
                discovery_path=args.discovery,
                web_adapter_path=args.web_adapter,
            )
        except Exception as exc:
            source_errors.append(
                {
                    "source": "unified_bs.web_snapshot",
                    "error_type": type(exc).__name__,
                    "error": str(exc)[:500],
                }
            )

    budget = None
    if args.visible_buy_quote_budget is not None:
        try:
            budget = _positive_quote_budget(args.visible_buy_quote_budget)
        except ValueError as exc:
            parser.error(str(exc))
    live_data, errors = collect_live_data(
        args.symbol, snapshot, visible_buy_quote_budget=budget
    )
    source_errors.extend(errors)
    sonar_sources: Mapping[str, Mapping[str, Any]] | None = None
    sonar_events: Mapping[str, list[Mapping[str, Any]]] | None = None
    if not args.no_sonar_context:
        sonar_sources, sonar_events = _load_sonar_handoff_sources(args.research_root, args.symbol)
    now = datetime.now(UTC)
    packet = MODEL.build_packet(
        symbol=args.symbol,
        live_data=live_data,
        web_snapshot=snapshot,
        generated_at=now.isoformat().replace("+00:00", "Z"),
        generated_at_wib=now.astimezone(WIB).isoformat(),
        source_errors=source_errors,
        sonar_sources=sonar_sources,
        sonar_events=sonar_events,
    )
    MODEL.validate_packet(packet)
    _write(args.output, packet)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())