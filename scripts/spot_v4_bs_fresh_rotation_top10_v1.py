#!/usr/bin/env python3
"""Fresh Rotation / Pre-Expansion Top-10 detector.

Standalone experimental research tool.

Safety boundaries:
- Binance Spot only.
- USDT quote only.
- Crypto-native universe is owned by the active Spot screener runtime.
- No READY signal creation.
- No order execution.
- No service integration.
- No persistence into Spot/Futures canonical state.

The tool imports BinancePublicClient.get_all_tickers() from the active Spot
runtime, so symbol eligibility and EXCLUDED_BASE_ASSETS remain identical to
BotTrade Spot instead of being reimplemented here.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

DEFAULT_SPOT_ROOT = "/home/coin_screener_v4_0_0_rc1_1/app"
DEFAULT_JSON_OUT = "/home/market-intelligence-research/fresh_rotation_top10_latest.json"
DEFAULT_EVIDENCE_JSONL = (
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_fresh_rotation_funnel_evidence_v1/rejections.jsonl"
)


@dataclass
class Stage1:
    ticker: dict[str, Any]
    symbol: str
    base_asset: str
    price: float
    quote_volume_24h: float
    change_24h_pct: float
    return_7d_pct: float
    ema50_d1_distance_pct: float
    room_to_30d_high_pct: float
    rs_24h_vs_btc_pct: float
    rs_7d_vs_btc_pct: float
    volume_accel_4h: float
    structure_4h: str
    score_freshness: float
    score_relative_strength: float
    score_structure_4h: float
    score_flow_4h: float
    score_room: float
    score_liquidity: float
    preliminary_score: float


@dataclass
class Candidate:
    symbol: str
    base_asset: str
    price: float
    quote_volume_24h: float
    change_24h_pct: float
    return_7d_pct: float
    ema50_d1_distance_pct: float
    room_to_30d_high_pct: float
    rs_24h_vs_btc_pct: float
    rs_7d_vs_btc_pct: float
    volume_accel_4h: float
    volume_accel_1h: float
    taker_buy_ratio_1h: float
    structure_4h: str
    structure_1h: str
    score_freshness: float
    score_relative_strength: float
    score_structure: float
    score_flow: float
    score_room: float
    score_liquidity: float
    total_score: float
    status: str
    rotation_state: str
    flow_state: str
    freshness_state: str
    room_state: str
    flow_admission_count: int
    reasons: list[str]


@dataclass
class EarlyExpansionCandidate:
    symbol: str
    base_asset: str
    price: float
    quote_volume_24h: float
    change_24h_pct: float
    candidate_class: str
    state: str
    ema13_15m: float
    ema21_15m: float
    ema50_15m: float
    base_bars_15m: int
    base_hours: float
    base_range_pct: float
    breakout_resistance: float
    breakout_volume_ratio: float
    hold_candles_15m: int
    post_breakout_volume_ratio: float
    rs_1h_vs_btc_pct: float
    btc_1h_return_pct: float
    room_to_4h_supply_pct: float | None
    futures_data_state: str
    confirmation_path: str
    decision_authority: str
    execution_effect: str
    ready_mutation: bool
    be_mutation: bool
    live_order_change: bool
    reasons: list[str]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Top-10 Binance Spot crypto-native fresh rotation detector"
    )
    parser.add_argument("--spot-root", default=DEFAULT_SPOT_ROOT)
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument(
        "--stage1-universe",
        type=int,
        default=320,
        help="Maximum liquid crypto-only symbols evaluated on D1+4H.",
    )
    parser.add_argument(
        "--stage2-universe",
        type=int,
        default=90,
        help=(
            "Best stage-1 symbols enriched with 1H flow/structure; widened "
            "to maintain a ranked reserve pool behind the visible Top-10."
        ),
    )
    parser.add_argument("--min-quote-volume", type=float, default=500_000.0)
    parser.add_argument("--workers", type=int, default=12)
    parser.add_argument("--json-out", default=DEFAULT_JSON_OUT)
    parser.add_argument(
        "--evidence-jsonl",
        default=DEFAULT_EVIDENCE_JSONL,
        help="Append-only reject telemetry; observability only and fail-open.",
    )
    return parser.parse_args()


def load_spot_runtime(spot_root: str):
    root = Path(spot_root).resolve()
    if not root.is_dir():
        raise RuntimeError(f"Spot runtime root tidak ditemukan: {root}")
    sys.path.insert(0, str(root))
    from screener_v33.client import BinancePublicClient  # type: ignore
    from screener_v33.config import (  # type: ignore
        EXCLUDED_BASE_ASSETS,
        is_excluded_spot_symbol,
    )

    return BinancePublicClient, EXCLUDED_BASE_ASSETS, is_excluded_spot_symbol


def finite(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def nullable_float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def pct_change(old: float, new: float) -> float:
    if old <= 0:
        return 0.0
    return (new / old - 1.0) * 100.0


def linear_score(value: float, low: float, high: float, max_score: float) -> float:
    if high <= low:
        return 0.0
    return clamp((value - low) / (high - low), 0.0, 1.0) * max_score


def series_values(frame: Any, column: str) -> list[float]:
    return [finite(value) for value in frame[column].tolist()]


def ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2.0 / (period + 1.0)
    value = values[0]
    for item in values[1:]:
        value = alpha * item + (1.0 - alpha) * value
    return value


def ema_slope(values: list[float], period: int, bars_back: int) -> float:
    if len(values) < period + bars_back + 2:
        return 0.0
    now = ema(values, period)
    before = ema(values[:-bars_back], period)
    return pct_change(before, now)


def average(values: Iterable[float]) -> float:
    values_list = list(values)
    return sum(values_list) / len(values_list) if values_list else 0.0


def volume_acceleration(frame: Any, recent_n: int, prior_n: int) -> float:
    if len(frame) < recent_n + prior_n:
        return 0.0
    values = series_values(frame, "quote_volume")
    recent = average(values[-recent_n:])
    prior = average(values[-(recent_n + prior_n):-recent_n])
    return recent / prior if prior > 0 else 0.0


def taker_buy_ratio(frame: Any, n: int) -> float:
    if len(frame) < n:
        return 0.0
    sample = frame.tail(n)
    quote_volume = sum(series_values(sample, "quote_volume"))
    taker_buy = sum(series_values(sample, "taker_buy_quote"))
    return taker_buy / quote_volume if quote_volume > 0 else 0.0


def breakout_state(frame: Any, lookback: int) -> str:
    if len(frame) < lookback + 2:
        return "UNKNOWN"
    close = finite(frame.iloc[-1]["close"])
    prior_high = max(series_values(frame.iloc[-(lookback + 1):-1], "high"))
    if close > prior_high:
        return "BOS"
    distance_to_high = pct_change(close, prior_high)
    if 0.0 < distance_to_high <= 2.0:
        return "NEAR_BOS"
    return "BASE"


def higher_low_state(frame: Any, window: int = 6) -> bool:
    if len(frame) < window * 2:
        return False
    lows = series_values(frame, "low")
    prior = min(lows[-window * 2:-window])
    recent = min(lows[-window:])
    return recent > prior


def freshness_score(ema50_dist: float, ret7: float, change24: float) -> float:
    score = 0.0

    # Best pre-expansion zone: D1 is near/below EMA50, not far above it.
    if -12.0 <= ema50_dist <= 5.0:
        score += 9.0
    elif -22.0 <= ema50_dist <= 10.0:
        score += 6.0
    elif -35.0 <= ema50_dist <= 15.0:
        score += 3.0

    # Weekly move should not have completed a large vertical expansion.
    if -12.0 <= ret7 <= 10.0:
        score += 7.0
    elif -20.0 <= ret7 <= 20.0:
        score += 4.5
    elif ret7 <= 35.0:
        score += 2.0

    # Current 24h candle should still be reasonably fresh.
    if -8.0 <= change24 <= 6.0:
        score += 4.0
    elif -12.0 <= change24 <= 12.0:
        score += 2.5
    elif change24 <= 18.0:
        score += 1.0

    return min(score, 20.0)


def room_score(room_pct: float) -> float:
    """Observational ranking score for distance to the prior 30D high.

    This metric is not a TP1 gate. Canonical TP1 minimum policy is owned by the
    target/exit planner; Fresh Rotation may rank by room context but may not
    reject a symbol merely because this distance is below 4%.
    """
    return linear_score(max(0.0, room_pct), 0.0, 20.0, 10.0)


def liquidity_score(quote_volume: float) -> float:
    if quote_volume >= 100_000_000:
        return 5.0
    if quote_volume >= 50_000_000:
        return 4.0
    if quote_volume >= 20_000_000:
        return 3.0
    if quote_volume >= 5_000_000:
        return 2.0
    return 1.0



EARLY_EXPANSION_MODEL = "SPOT_V4_EARLY_SPOT_EXPANSION_V1"
EARLY_EXPANSION_SCHEMA_VERSION = "1.0.0"
EARLY_EXPANSION_CHANGE24_MIN = -8.0
EARLY_EXPANSION_CHANGE24_MAX = 10.0
EARLY_EXPANSION_DISCOVERY_MIN_QUOTE_VOLUME = 100_000.0
EARLY_EXPANSION_BASE_BARS_15M = 12
EARLY_EXPANSION_BASE_MAX_RANGE_PCT = 6.0
EARLY_EXPANSION_BREAKOUT_VOLUME_MIN = 3.0
EARLY_EXPANSION_ARMED_VOLUME_MIN = 2.0
EARLY_EXPANSION_RS_1H_VS_BTC_MIN = 1.5
EARLY_EXPANSION_HTF_ROOM_MIN = 4.0
EARLY_EXPANSION_BTC_1H_MIN = -1.5
EARLY_EXPANSION_STRONG_RS_BTC_OVERRIDE = 3.0


def room_to_nearest_prior_high(frame: Any, price: float, lookback: int = 60) -> float | None:
    if price <= 0 or len(frame) < 2:
        return None
    highs = [
        value
        for value in series_values(frame.iloc[-(lookback + 1):-1], "high")
        if value > price
    ]
    if not highs:
        return None
    return pct_change(price, min(highs))


def ema_series(values: list[float], period: int) -> list[float]:
    if not values:
        return []
    alpha = 2.0 / (period + 1.0)
    out = [values[0]]
    for item in values[1:]:
        out.append(alpha * item + (1.0 - alpha) * out[-1])
    return out


def _early_15m_core(
    h15: Any,
    btc15: Any,
    *,
    change_24h_pct: float,
) -> dict[str, Any] | None:
    if len(h15) < 60 or len(btc15) < 8:
        return None
    closes = series_values(h15, "close")
    btc_closes = series_values(btc15, "close")
    ema13s = ema_series(closes, 13)
    ema21s = ema_series(closes, 21)
    ema50s = ema_series(closes, 50)
    if not (ema13s[-1] > ema21s[-1] > ema50s[-1]):
        return None
    if not (EARLY_EXPANSION_CHANGE24_MIN <= change_24h_pct <= EARLY_EXPANSION_CHANGE24_MAX):
        return None

    coin_1h = pct_change(closes[-5], closes[-1])
    btc_1h = pct_change(btc_closes[-5], btc_closes[-1])
    rs_1h = coin_1h - btc_1h
    if rs_1h < EARLY_EXPANSION_RS_1H_VS_BTC_MIN:
        return None

    breakout_index = None
    resistance = None
    breakout_volume_ratio = None
    baseline_volume = None
    base_range_pct = None
    base_bars = EARLY_EXPANSION_BASE_BARS_15M
    first_index = max(base_bars + 20, len(h15) - 4)
    for idx in range(first_index, len(h15)):
        prior = h15.iloc[:idx]
        base = prior.tail(base_bars)
        if len(base) < base_bars:
            continue
        local_resistance = max(series_values(base, "high"))
        close = finite(h15.iloc[idx]["close"])
        if close <= local_resistance:
            continue
        qv_base = average(series_values(prior.tail(20), "quote_volume"))
        qv = finite(h15.iloc[idx]["quote_volume"])
        volume_ratio = qv / qv_base if qv_base > 0 else 0.0
        low = min(series_values(base, "low"))
        high = max(series_values(base, "high"))
        range_pct = pct_change(low, high) if low > 0 else 999.0
        if (
            volume_ratio >= EARLY_EXPANSION_BREAKOUT_VOLUME_MIN
            and range_pct <= EARLY_EXPANSION_BASE_MAX_RANGE_PCT
        ):
            breakout_index = idx
            resistance = local_resistance
            breakout_volume_ratio = volume_ratio
            baseline_volume = qv_base
            base_range_pct = range_pct
            break
    if breakout_index is None:
        return None

    hold_count = len(h15) - breakout_index
    hold_rows = h15.iloc[breakout_index:]
    holds_resistance = all(
        finite(value) > float(resistance)
        for value in hold_rows["close"].tolist()
    )
    no_loss_ema13 = all(
        closes[idx] > ema13s[idx]
        for idx in range(breakout_index, len(closes))
    )
    post_qv = average(series_values(hold_rows, "quote_volume"))
    post_volume_ratio = (
        post_qv / float(baseline_volume)
        if baseline_volume and baseline_volume > 0
        else 0.0
    )
    btc_acceptable = (
        btc_1h >= EARLY_EXPANSION_BTC_1H_MIN
        or rs_1h >= EARLY_EXPANSION_STRONG_RS_BTC_OVERRIDE
    )
    armed = (
        2 <= hold_count <= 4
        and holds_resistance
        and post_volume_ratio >= EARLY_EXPANSION_ARMED_VOLUME_MIN
        and no_loss_ema13
        and btc_acceptable
    )
    return {
        "state": "HYPER_ARMED" if armed else "EARLY_HYPER_WATCH",
        "ema13_15m": ema13s[-1],
        "ema21_15m": ema21s[-1],
        "ema50_15m": ema50s[-1],
        "base_bars_15m": base_bars,
        "base_hours": base_bars * 0.25,
        "base_range_pct": base_range_pct,
        "breakout_resistance": resistance,
        "breakout_volume_ratio": breakout_volume_ratio,
        "hold_candles_15m": hold_count,
        "post_breakout_volume_ratio": post_volume_ratio,
        "rs_1h_vs_btc_pct": rs_1h,
        "btc_1h_return_pct": btc_1h,
        "holds_breakout_resistance": holds_resistance,
        "no_loss_ema13": no_loss_ema13,
        "btc_reaction_acceptable": btc_acceptable,
    }


def analyze_early_spot_expansion(
    client: Any,
    ticker: dict[str, Any],
    btc15: Any,
    is_excluded_spot_symbol: Any,
) -> EarlyExpansionCandidate | None:
    symbol = ticker_symbol(ticker)
    base = ticker_base(ticker)
    if not symbol.endswith("USDT") or not base or symbol == "BTCUSDT":
        return None
    if bool(is_excluded_spot_symbol(symbol)):
        return None
    quote_volume = finite(ticker.get("quoteVolume"))
    change24 = finite(ticker.get("priceChangePercent"))
    if quote_volume < EARLY_EXPANSION_DISCOVERY_MIN_QUOTE_VOLUME:
        return None
    if not (EARLY_EXPANSION_CHANGE24_MIN <= change24 <= EARLY_EXPANSION_CHANGE24_MAX):
        return None

    try:
        h15 = client.get_klines(symbol, "15m", 120)
    except Exception:
        return None
    core = _early_15m_core(h15, btc15, change_24h_pct=change24)
    if core is None:
        return None

    price = finite(h15.iloc[-1]["close"])
    try:
        h4 = client.get_klines(symbol, "4h", 90)
    except Exception:
        return None
    room_4h = room_to_nearest_prior_high(h4, price, lookback=60)
    if room_4h is not None and room_4h < EARLY_EXPANSION_HTF_ROOM_MIN:
        return None

    state = str(core["state"])
    reasons = [
        "EARLY_SPOT_EXPANSION_CANDIDATE",
        state,
        "15M_EMA13_GT_EMA21_GT_EMA50",
        "15M_BASE_COMPRESSION_3H",
        "15M_LOCAL_RESISTANCE_BREAK",
        "15M_QUOTE_VOLUME_GTE_3X",
        "RS_1H_VS_BTC_STRONG",
        "HTF_SUPPLY_ROOM_SUFFICIENT",
        "FUTURES_DATA_UNAVAILABLE_SPOT_CONFIRMATION",
    ]
    return EarlyExpansionCandidate(
        symbol=symbol,
        base_asset=base,
        price=price,
        quote_volume_24h=quote_volume,
        change_24h_pct=change24,
        candidate_class="EARLY_SPOT_EXPANSION_CANDIDATE",
        state=state,
        ema13_15m=float(core["ema13_15m"]),
        ema21_15m=float(core["ema21_15m"]),
        ema50_15m=float(core["ema50_15m"]),
        base_bars_15m=int(core["base_bars_15m"]),
        base_hours=float(core["base_hours"]),
        base_range_pct=float(core["base_range_pct"]),
        breakout_resistance=float(core["breakout_resistance"]),
        breakout_volume_ratio=float(core["breakout_volume_ratio"]),
        hold_candles_15m=int(core["hold_candles_15m"]),
        post_breakout_volume_ratio=float(core["post_breakout_volume_ratio"]),
        rs_1h_vs_btc_pct=float(core["rs_1h_vs_btc_pct"]),
        btc_1h_return_pct=float(core["btc_1h_return_pct"]),
        room_to_4h_supply_pct=room_4h,
        futures_data_state="UNAVAILABLE",
        confirmation_path="SPOT_ONLY",
        decision_authority="DISCOVERY_ONLY",
        execution_effect="NONE",
        ready_mutation=False,
        be_mutation=False,
        live_order_change=False,
        reasons=reasons,
    )


def status_for(score: float) -> str:
    if score >= 78.0:
        return "HOT_ROTATION"
    if score >= 68.0:
        return "EARLY_ROTATION"
    if score >= 58.0:
        return "DISCOVERY"
    return "LOW_PRIORITY"


def rotation_state_for(score: float) -> str:
    if score >= 78.0:
        return "ROTATION_ACTIVE"
    if score >= 68.0:
        return "EARLY_ROTATION"
    return "PRE_ROTATION"


def freshness_state_for(change24: float, ret7: float, ema50_dist: float) -> str:
    if change24 <= 4.0 and ret7 <= 10.0 and ema50_dist <= 5.0:
        return "FRESH"
    if change24 <= 8.0 and ret7 <= 16.0 and ema50_dist <= 8.0:
        return "DEVELOPING"
    return "LATE_FRESH"


def room_state_for(room_pct: float) -> str:
    if room_pct >= 8.0:
        return "WIDE_30D_HIGH_DISTANCE"
    if room_pct > 0.0:
        return "NEAR_30D_HIGH"
    return "AT_OR_ABOVE_PRIOR_30D_HIGH"


def ticker_symbol(ticker: dict[str, Any]) -> str:
    return str(ticker.get("symbol", "")).strip().upper()


def ticker_base(ticker: dict[str, Any]) -> str:
    base = str(ticker.get("base_asset", "") or ticker.get("baseAsset", "")).strip().upper()
    symbol = ticker_symbol(ticker)
    if not base and symbol.endswith("USDT"):
        base = symbol[:-4]
    return base


def _reject_evidence(
    *,
    stage: str,
    symbol: str,
    reason_codes: list[str],
    price: Any = None,
    **metrics: Any,
) -> dict[str, Any]:
    return {
        "stage": stage,
        "symbol": symbol,
        "reason_codes": list(reason_codes),
        "price": nullable_float(price),
        "metrics": {
            key: value
            for key, value in metrics.items()
            if value is not None
        },
        "execution_effect": "NONE",
        "decision_authority": "NONE",
    }



MARKET_MOVER_MODEL = "SPOT_V4_MARKET_MOVER_ROTATION_V2"
MARKET_MOVER_SCHEMA_VERSION = "2.1.0"
MARKET_MOVER_DEFAULT_TOP_N = 20
MARKET_MOVER_TRAJECTORY_MAX_POINTS = 16
MARKET_MOVER_ACCEL_RANK_DELTA = 10
MARKET_MOVER_WINDOWS = ("1h", "4h", "24h")


def unknown_rolling_symbols(
    symbols: list[str],
    known_symbols: set[str],
) -> tuple[list[str], int]:
    """Keep only symbols that exist in the cached exchangeInfo universe.

    Binance rolling /api/v3/ticker answers HTTP 400 for a whole batch when it
    contains one unknown symbol, which would drop 1h/4h data for every other
    symbol. Unknown names are skipped and counted, never fabricated.
    Non-ASCII tickers are real Spot markets (for example 币安人生USDT) and are
    kept: the endpoint accepts them as raw UTF-8.
    """
    kept = [symbol for symbol in symbols if symbol in known_symbols]
    return kept, len(symbols) - len(kept)


def _prior_mover_index(payload: Any) -> dict[str, dict[str, Any]]:
    if not isinstance(payload, dict):
        return {}
    movers = payload.get("market_movers")
    if not isinstance(movers, dict):
        return {}
    index = movers.get("rank_index")
    if not isinstance(index, dict):
        return {}
    return {
        str(symbol).upper(): dict(row)
        for symbol, row in index.items()
        if isinstance(row, dict)
    }


def _mover_state(
    *,
    side: str,
    rank: int,
    prior_rank: int | None,
    top_n: int,
    bootstrap: bool,
) -> str:
    prefix = "GAINER" if side == "GAINER" else "LOSER"
    if rank > top_n:
        return f"{prefix}_OUTSIDE_TOP_N"
    if prior_rank is None:
        return f"{prefix}_BASELINE" if bootstrap else f"NEW_{prefix}"
    if prior_rank > top_n:
        return f"NEW_{prefix}"
    delta = prior_rank - rank
    if delta >= MARKET_MOVER_ACCEL_RANK_DELTA:
        return f"{prefix}_ACCELERATING"
    if delta <= -MARKET_MOVER_ACCEL_RANK_DELTA:
        return f"{prefix}_DECELERATING"
    return f"{prefix}_STABLE"


def _prior_rank(row: dict[str, Any], key: str, legacy_key: str | None = None) -> int | None:
    raw = row.get(key)
    if raw in (None, "") and legacy_key:
        raw = row.get(legacy_key)
    try:
        return int(raw) if raw not in (None, "") else None
    except (TypeError, ValueError):
        return None


def _rank_trajectory(
    prior: dict[str, Any],
    *,
    key: str,
    rank: int | None,
    state: str,
    captured_at_utc: str,
) -> list[dict[str, Any]]:
    """Carry a bounded changed-rank trajectory through latest snapshots.

    Only rank/state transitions are appended, so the memory stays compact even
    though Fresh Rotation runs frequently. This is observational context only.
    """
    raw = prior.get(key)
    history: list[dict[str, Any]] = []
    if isinstance(raw, list):
        for item in raw:
            if not isinstance(item, dict):
                continue
            item_rank = _prior_rank(item, "rank")
            if item_rank is None:
                continue
            history.append(
                {
                    "captured_at_utc": str(item.get("captured_at_utc") or ""),
                    "rank": item_rank,
                    "state": str(item.get("state") or ""),
                }
            )

    if rank is not None:
        point = {
            "captured_at_utc": captured_at_utc,
            "rank": int(rank),
            "state": str(state or ""),
        }
        if not history or history[-1]["rank"] != point["rank"]:
            history.append(point)

    return history[-MARKET_MOVER_TRAJECTORY_MAX_POINTS:]


def _best_rank(prior: dict[str, Any], key: str, current_rank: int | None) -> int | None:
    prior_best = _prior_rank(prior, key)
    values = [value for value in (prior_best, current_rank) if value is not None]
    return min(values) if values else None


def _window_alignment(row: dict[str, Any]) -> str:
    values = [row.get("change_1h_pct"), row.get("change_4h_pct"), row.get("change_24h_pct")]
    if any(value is None for value in values):
        return "PARTIAL_WINDOW_DATA"
    if all(float(value) > 0 for value in values):
        return "UP_1H_4H_24H"
    if all(float(value) < 0 for value in values):
        return "DOWN_1H_4H_24H"
    return "MIXED_1H_4H_24H"


def build_market_mover_rotation(
    tickers: list[dict[str, Any]],
    *,
    prior_payload: Any,
    captured_at_utc: str,
    min_quote_volume: float,
    is_excluded_spot_symbol: Any,
    rolling_tickers: dict[str, dict[str, dict[str, Any]]] | None = None,
    rolling_fetch_errors: dict[str, str] | None = None,
    top_n: int = MARKET_MOVER_DEFAULT_TOP_N,
) -> dict[str, Any]:
    """Build observational 1h/4h/24h mover ranks without changing admission.

    24h uses the canonical Spot ticker snapshot already consumed by Fresh
    Rotation. 1h and 4h are optional public rolling-window snapshots. Missing
    short-window telemetry fails open and never changes candidate admission.
    """
    rolling_tickers = rolling_tickers or {}
    rolling_fetch_errors = rolling_fetch_errors or {}
    eligible: list[dict[str, Any]] = []
    for ticker in tickers:
        symbol = ticker_symbol(ticker)
        base = ticker_base(ticker)
        if not symbol.endswith("USDT") or not base or symbol == "BTCUSDT":
            continue
        if bool(is_excluded_spot_symbol(symbol)):
            continue
        quote_volume = finite(ticker.get("quoteVolume"))
        if quote_volume < float(min_quote_volume):
            continue

        h1 = (rolling_tickers.get("1h") or {}).get(symbol) or {}
        h4 = (rolling_tickers.get("4h") or {}).get(symbol) or {}
        eligible.append(
            {
                "symbol": symbol,
                "price": finite(ticker.get("lastPrice") or ticker.get("price")),
                "change_1h_pct": nullable_float(h1.get("priceChangePercent")),
                "change_4h_pct": nullable_float(h4.get("priceChangePercent")),
                "change_24h_pct": finite(ticker.get("priceChangePercent")),
                "quote_volume_1h": nullable_float(h1.get("quoteVolume")),
                "quote_volume_4h": nullable_float(h4.get("quoteVolume")),
                "quote_volume_24h": quote_volume,
            }
        )

    ranked: dict[str, dict[str, Any]] = {}
    for window in MARKET_MOVER_WINDOWS:
        field = f"change_{window}_pct"
        rows = [row for row in eligible if row.get(field) is not None]
        gainers_all = sorted(
            rows,
            key=lambda row: (float(row[field]), row["quote_volume_24h"]),
            reverse=True,
        )
        losers_all = sorted(
            rows,
            key=lambda row: (float(row[field]), -row["quote_volume_24h"]),
        )
        ranked[window] = {
            "gainers_all": gainers_all,
            "losers_all": losers_all,
            "gainer_rank": {
                row["symbol"]: idx for idx, row in enumerate(gainers_all, start=1)
            },
            "loser_rank": {
                row["symbol"]: idx for idx, row in enumerate(losers_all, start=1)
            },
            "available_count": len(rows),
        }

    prior_index = _prior_mover_index(prior_payload)
    bootstrap = not bool(prior_index)
    rank_index: dict[str, dict[str, Any]] = {}
    for row in eligible:
        symbol = row["symbol"]
        prior = prior_index.get(symbol) or {}
        enriched = dict(row)
        for window in MARKET_MOVER_WINDOWS:
            current_gainer = ranked[window]["gainer_rank"].get(symbol)
            current_loser = ranked[window]["loser_rank"].get(symbol)
            prior_gainer = _prior_rank(
                prior,
                f"gainer_rank_{window}",
                "gainer_rank" if window == "24h" else None,
            )
            prior_loser = _prior_rank(
                prior,
                f"loser_rank_{window}",
                "loser_rank" if window == "24h" else None,
            )
            enriched[f"gainer_rank_{window}"] = current_gainer
            enriched[f"loser_rank_{window}"] = current_loser
            enriched[f"prior_gainer_rank_{window}"] = prior_gainer
            enriched[f"prior_loser_rank_{window}"] = prior_loser
            enriched[f"gainer_rank_delta_{window}"] = (
                prior_gainer - current_gainer
                if prior_gainer is not None and current_gainer is not None
                else None
            )
            enriched[f"loser_rank_delta_{window}"] = (
                prior_loser - current_loser
                if prior_loser is not None and current_loser is not None
                else None
            )
            enriched[f"gainer_state_{window}"] = (
                _mover_state(
                    side="GAINER",
                    rank=current_gainer,
                    prior_rank=prior_gainer,
                    top_n=top_n,
                    bootstrap=bootstrap,
                )
                if current_gainer is not None
                else "WINDOW_UNAVAILABLE"
            )
            enriched[f"loser_state_{window}"] = (
                _mover_state(
                    side="LOSER",
                    rank=current_loser,
                    prior_rank=prior_loser,
                    top_n=top_n,
                    bootstrap=bootstrap,
                )
                if current_loser is not None
                else "WINDOW_UNAVAILABLE"
            )

            trajectory_key = f"gainer_rank_trajectory_{window}"
            enriched[trajectory_key] = _rank_trajectory(
                prior,
                key=trajectory_key,
                rank=current_gainer,
                state=enriched[f"gainer_state_{window}"],
                captured_at_utc=captured_at_utc,
            )
            enriched[f"best_gainer_rank_{window}"] = _best_rank(
                prior,
                f"best_gainer_rank_{window}",
                current_gainer,
            )
            prior_ever_top10 = bool(prior.get(f"ever_top10_{window}"))
            current_top10 = current_gainer is not None and current_gainer <= 10
            enriched[f"ever_top10_{window}"] = prior_ever_top10 or current_top10
            enriched[f"last_top10_at_{window}_utc"] = (
                captured_at_utc
                if current_top10
                else prior.get(f"last_top10_at_{window}_utc")
            )

        prior_leader = any(
            bool(prior.get(f"ever_top10_{window}"))
            for window in MARKET_MOVER_WINDOWS
        )
        current_or_historical_leader = any(
            bool(enriched.get(f"ever_top10_{window}"))
            for window in MARKET_MOVER_WINDOWS
        )
        rank_1h = _prior_rank(enriched, "gainer_rank_1h")
        delta_1h = _prior_rank(enriched, "gainer_rank_delta_1h")
        one_hour_accelerating = (
            rank_1h is not None
            and rank_1h <= 20
            and delta_1h is not None
            and delta_1h >= MARKET_MOVER_ACCEL_RANK_DELTA
        )
        enriched["leader_memory"] = {
            "prior_top10_leader": prior_leader,
            "ever_top10_leader": current_or_historical_leader,
            "fresh_acceleration_context": bool(
                not prior_leader and one_hour_accelerating
            ),
            "reacceleration_context": bool(
                prior_leader and one_hour_accelerating
            ),
            "observational_only": True,
        }

        # Backward-compatible V1 aliases remain 24h-based.
        enriched["gainer_rank"] = enriched["gainer_rank_24h"]
        enriched["loser_rank"] = enriched["loser_rank_24h"]
        enriched["prior_gainer_rank"] = enriched["prior_gainer_rank_24h"]
        enriched["prior_loser_rank"] = enriched["prior_loser_rank_24h"]
        enriched["gainer_rank_delta"] = enriched["gainer_rank_delta_24h"]
        enriched["loser_rank_delta"] = enriched["loser_rank_delta_24h"]
        enriched["gainer_state"] = enriched["gainer_state_24h"]
        enriched["loser_state"] = enriched["loser_state_24h"]
        enriched["window_alignment"] = _window_alignment(enriched)
        rank_index[symbol] = enriched

    windows: dict[str, dict[str, Any]] = {}
    for window in MARKET_MOVER_WINDOWS:
        gainers = [
            rank_index[row["symbol"]]
            for row in ranked[window]["gainers_all"][:top_n]
            if row["symbol"] in rank_index
        ]
        losers = [
            rank_index[row["symbol"]]
            for row in ranked[window]["losers_all"][:top_n]
            if row["symbol"] in rank_index
        ]
        windows[window] = {
            "window": window,
            "available_count": ranked[window]["available_count"],
            "complete": ranked[window]["available_count"] == len(eligible),
            "fetch_error": rolling_fetch_errors.get(window),
            "gainers": gainers,
            "losers": losers,
        }

    return {
        "model": MARKET_MOVER_MODEL,
        "schema_version": MARKET_MOVER_SCHEMA_VERSION,
        "captured_at_utc": captured_at_utc,
        "source": "BINANCE_SPOT_PUBLIC_MULTI_WINDOW_TICKER",
        "window": "1H_4H_24H_ROLLING",
        "windows_supported": list(MARKET_MOVER_WINDOWS),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "changes_admission": False,
        "changes_score": False,
        "ready_mutation": False,
        "strategy_mutation": False,
        "be_mutation": False,
        "rank_delta_semantics": "OLD_RANK_MINUS_NEW_RANK_POSITIVE_STRENGTHENED",
        "bootstrap": bootstrap,
        "top_n": int(top_n),
        "eligible_count": len(eligible),
        "multi_window_complete": all(
            windows[window]["complete"] for window in ("1h", "4h")
        ),
        "rolling_fetch_errors": dict(rolling_fetch_errors),
        # Backward-compatible 24h board aliases.
        "gainers": windows["24h"]["gainers"],
        "losers": windows["24h"]["losers"],
        "windows": windows,
        "rank_index": rank_index,
    }

def choose_stage1_tickers_with_evidence(
    tickers: list[dict[str, Any]],
    *,
    min_quote_volume: float,
    max_count: int,
    is_excluded_spot_symbol: Any,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    eligible: list[dict[str, Any]] = []
    rejections: list[dict[str, Any]] = []

    for ticker in tickers:
        symbol = ticker_symbol(ticker)
        base = ticker_base(ticker)
        if not symbol.endswith("USDT") or not base:
            continue

        quote_volume = finite(ticker.get("quoteVolume"))
        change24 = finite(ticker.get("priceChangePercent"))
        price = ticker.get("lastPrice") or ticker.get("price")

        reasons: list[str] = []
        if symbol == "BTCUSDT":
            reasons.append("REFERENCE_ASSET_BTC")
        elif bool(is_excluded_spot_symbol(symbol)):
            reasons.append("CANONICAL_EXCLUDED_ASSET")
        elif quote_volume < min_quote_volume:
            reasons.append("LOW_QUOTE_VOLUME")
        elif change24 > 10.0:
            reasons.append("CHANGE24_GT_10PCT")
        elif change24 < -25.0:
            reasons.append("CHANGE24_LT_NEG25PCT")

        if reasons:
            rejections.append(
                _reject_evidence(
                    stage="PREFILTER",
                    symbol=symbol,
                    reason_codes=reasons,
                    price=price,
                    quote_volume_24h=quote_volume,
                    change_24h_pct=change24,
                )
            )
            continue

        eligible.append(ticker)

    eligible.sort(key=lambda row: finite(row.get("quoteVolume")), reverse=True)
    selected = eligible[:max_count]
    for ticker in eligible[max_count:]:
        rejections.append(
            _reject_evidence(
                stage="PREFILTER",
                symbol=ticker_symbol(ticker),
                reason_codes=["PREFILTER_CAP_TRUNCATED"],
                price=ticker.get("lastPrice") or ticker.get("price"),
                quote_volume_24h=finite(ticker.get("quoteVolume")),
                change_24h_pct=finite(ticker.get("priceChangePercent")),
                max_count=int(max_count),
            )
        )
    return selected, rejections


def choose_stage1_tickers(
    tickers: list[dict[str, Any]],
    *,
    min_quote_volume: float,
    max_count: int,
    is_excluded_spot_symbol: Any,
) -> list[dict[str, Any]]:
    selected, _ = choose_stage1_tickers_with_evidence(
        tickers,
        min_quote_volume=min_quote_volume,
        max_count=max_count,
        is_excluded_spot_symbol=is_excluded_spot_symbol,
    )
    return selected


def analyze_stage1_with_evidence(
    client: Any,
    ticker: dict[str, Any],
    btc_d1: Any,
    btc_4h: Any,
) -> tuple[Stage1 | None, dict[str, Any] | None]:
    symbol = ticker_symbol(ticker)
    base = ticker_base(ticker)

    try:
        d1 = client.get_klines(symbol, "1d", 70)
        h4 = client.get_klines(symbol, "4h", 90)
    except Exception as exc:
        return None, _reject_evidence(
            stage="D1_4H_QUALIFICATION",
            symbol=symbol,
            reason_codes=["KLINE_FETCH_ERROR"],
            error_type=type(exc).__name__,
        )

    if len(d1) < 55 or len(h4) < 35:
        return None, _reject_evidence(
            stage="D1_4H_QUALIFICATION",
            symbol=symbol,
            reason_codes=["INSUFFICIENT_D1_4H_DATA"],
            d1_rows=len(d1),
            h4_rows=len(h4),
        )

    closes_d1 = series_values(d1, "close")
    closes_4h = series_values(h4, "close")
    price = closes_d1[-1]
    if price <= 0:
        return None, _reject_evidence(
            stage="D1_4H_QUALIFICATION",
            symbol=symbol,
            reason_codes=["INVALID_D1_PRICE"],
            price=price,
        )

    ema50_d1 = ema(closes_d1, 50)
    ema50_dist = pct_change(ema50_d1, price)
    ret7 = pct_change(closes_d1[-8], price)
    change24 = finite(ticker.get("priceChangePercent"))
    quote_volume_24h = finite(ticker.get("quoteVolume"))

    prior_30d_high = max(series_values(d1.iloc[-31:-1], "high"))
    room = max(0.0, pct_change(price, prior_30d_high))

    # Hard freshness/anti-chase gates for this detector. Distance to the prior
    # 30D high is deliberately NOT a hard gate: it is observational ranking
    # context only and must never be confused with the canonical TP1 >= 4%
    # target floor. Canonical S/R blocking is INSIDE_ACTIVE_RESISTANCE_ONLY.
    hard_reasons: list[str] = []
    if ret7 > 20.0:
        hard_reasons.append("RET7_GT_20PCT")
    if ema50_dist > 10.0:
        hard_reasons.append("EMA50_DISTANCE_GT_10PCT")
    if ema50_dist < -35.0:
        hard_reasons.append("EMA50_DISTANCE_LT_NEG35PCT")
    if hard_reasons:
        return None, _reject_evidence(
            stage="D1_4H_QUALIFICATION",
            symbol=symbol,
            reason_codes=hard_reasons,
            price=price,
            quote_volume_24h=quote_volume_24h,
            change_24h_pct=change24,
            return_7d_pct=ret7,
            ema50_d1_distance_pct=ema50_dist,
            room_to_30d_high_pct=room,
        )

    btc_d1_close = series_values(btc_d1, "close")
    btc_4h_close = series_values(btc_4h, "close")
    rs7 = ret7 - pct_change(btc_d1_close[-8], btc_d1_close[-1])
    coin24 = pct_change(closes_4h[-7], closes_4h[-1])
    btc24 = pct_change(btc_4h_close[-7], btc_4h_close[-1])
    rs24 = coin24 - btc24

    score_relative_strength = (
        linear_score(rs24, -5.0, 10.0, 10.0)
        + linear_score(rs7, -10.0, 20.0, 10.0)
    )

    ema13_4h = ema(closes_4h, 13)
    ema21_4h = ema(closes_4h, 21)
    slope13_4h = ema_slope(closes_4h, 13, 4)
    state4 = breakout_state(h4, 8)
    hl4 = higher_low_state(h4)

    score_structure_4h = 0.0
    if price > ema13_4h:
        score_structure_4h += 4.0
    if ema13_4h > ema21_4h:
        score_structure_4h += 4.0
    if slope13_4h > 0:
        score_structure_4h += 3.0
    if hl4:
        score_structure_4h += 3.0
    if state4 == "BOS":
        score_structure_4h += 5.0
    elif state4 == "NEAR_BOS":
        score_structure_4h += 3.0
    score_structure_4h = min(score_structure_4h, 19.0)

    volume_accel_4h = volume_acceleration(h4, recent_n=3, prior_n=12)
    score_flow_4h = linear_score(volume_accel_4h, 0.8, 2.2, 9.0)

    score_freshness = freshness_score(ema50_dist, ret7, change24)
    score_room_value = room_score(room)
    score_liquidity_value = liquidity_score(quote_volume_24h)

    preliminary_score = (
        score_freshness
        + score_relative_strength
        + score_structure_4h
        + score_flow_4h
        + score_room_value
        + score_liquidity_value
    )

    structure_4h = ("HL+" if hl4 else "") + state4

    return Stage1(
        ticker=ticker,
        symbol=symbol,
        base_asset=base,
        price=price,
        quote_volume_24h=quote_volume_24h,
        change_24h_pct=change24,
        return_7d_pct=ret7,
        ema50_d1_distance_pct=ema50_dist,
        room_to_30d_high_pct=room,
        rs_24h_vs_btc_pct=rs24,
        rs_7d_vs_btc_pct=rs7,
        volume_accel_4h=volume_accel_4h,
        structure_4h=structure_4h,
        score_freshness=score_freshness,
        score_relative_strength=score_relative_strength,
        score_structure_4h=score_structure_4h,
        score_flow_4h=score_flow_4h,
        score_room=score_room_value,
        score_liquidity=score_liquidity_value,
        preliminary_score=preliminary_score,
    ), None


def analyze_stage1(
    client: Any,
    ticker: dict[str, Any],
    btc_d1: Any,
    btc_4h: Any,
) -> Stage1 | None:
    row, _ = analyze_stage1_with_evidence(client, ticker, btc_d1, btc_4h)
    return row


def finalize_candidate_with_evidence(client: Any, item: Stage1) -> tuple[Candidate | None, dict[str, Any] | None]:
    try:
        h1 = client.get_klines(item.symbol, "1h", 120)
    except Exception as exc:
        return None, _reject_evidence(
            stage="1H_FLOW_QUALIFICATION",
            symbol=item.symbol,
            reason_codes=["KLINE_FETCH_ERROR_1H"],
            price=item.price,
            error_type=type(exc).__name__,
        )

    if len(h1) < 40:
        return None, _reject_evidence(
            stage="1H_FLOW_QUALIFICATION",
            symbol=item.symbol,
            reason_codes=["INSUFFICIENT_1H_DATA"],
            price=item.price,
            h1_rows=len(h1),
        )

    closes_1h = series_values(h1, "close")
    price = closes_1h[-1]
    ema13_1h = ema(closes_1h, 13)
    ema21_1h = ema(closes_1h, 21)
    slope13_1h = ema_slope(closes_1h, 13, 6)
    state1 = breakout_state(h1, 12)
    hl1 = higher_low_state(h1)

    score_structure_1h = 0.0
    if price > ema13_1h:
        score_structure_1h += 2.0
    if ema13_1h > ema21_1h:
        score_structure_1h += 2.0
    if slope13_1h > 0:
        score_structure_1h += 1.5
    if hl1:
        score_structure_1h += 1.5
    if state1 == "BOS":
        score_structure_1h += 4.0
    elif state1 == "NEAR_BOS":
        score_structure_1h += 2.5

    score_structure = min(
        25.0,
        item.score_structure_4h + min(score_structure_1h, 6.0),
    )

    volume_accel_1h = volume_acceleration(h1, recent_n=6, prior_n=24)
    taker_buy_ratio_1h = taker_buy_ratio(h1, 6)

    flow_votes = sum(
        (
            volume_accel_1h >= 1.10,
            item.volume_accel_4h >= 1.05,
            taker_buy_ratio_1h >= 0.52,
            item.rs_24h_vs_btc_pct > 0.0,
        )
    )
    immediate_flow = volume_accel_1h >= 1.10 or taker_buy_ratio_1h >= 0.52
    flow_reasons: list[str] = []
    if flow_votes < 2:
        flow_reasons.append("FLOW_VOTES_LT_2")
    if not immediate_flow:
        flow_reasons.append("IMMEDIATE_FLOW_MISSING")
    if flow_reasons:
        return None, _reject_evidence(
            stage="1H_FLOW_QUALIFICATION",
            symbol=item.symbol,
            reason_codes=flow_reasons,
            price=price,
            flow_votes=flow_votes,
            immediate_flow=bool(immediate_flow),
            volume_accel_1h=volume_accel_1h,
            volume_accel_4h=item.volume_accel_4h,
            taker_buy_ratio_1h=taker_buy_ratio_1h,
            rs_24h_vs_btc_pct=item.rs_24h_vs_btc_pct,
        )

    flow_state = (
        "STRONG"
        if (
            volume_accel_1h >= 1.50
            and taker_buy_ratio_1h >= 0.52
            and item.rs_24h_vs_btc_pct > 0.0
        )
        else "BUILDING"
    )

    score_flow = min(
        20.0,
        item.score_flow_4h
        + linear_score(volume_accel_1h, 0.8, 2.2, 7.0)
        + linear_score(taker_buy_ratio_1h, 0.48, 0.62, 4.0),
    )

    total_score = min(
        100.0,
        item.score_freshness
        + item.score_relative_strength
        + score_structure
        + score_flow
        + item.score_room
        + item.score_liquidity,
    )
    total_score = round(total_score, 2)
    status = status_for(total_score)
    rotation_state = rotation_state_for(total_score)
    freshness_state = freshness_state_for(
        item.change_24h_pct,
        item.return_7d_pct,
        item.ema50_d1_distance_pct,
    )
    room_state = room_state_for(item.room_to_30d_high_pct)

    reasons: list[str] = []
    if -12.0 <= item.ema50_d1_distance_pct <= 5.0:
        reasons.append("D1_NEAR_OR_BELOW_EMA50")
    if item.return_7d_pct <= 12.0:
        reasons.append("7D_NOT_EXPANDED")
    if item.rs_24h_vs_btc_pct > 0:
        reasons.append("RS_24H_GT_BTC")
    if item.rs_7d_vs_btc_pct > 0:
        reasons.append("RS_7D_GT_BTC")
    if "BOS" in item.structure_4h:
        reasons.append("4H_STRUCTURE_ACTIVE")
    elif "HL" in item.structure_4h:
        reasons.append("4H_HIGHER_LOW")
    if state1 == "BOS":
        reasons.append("1H_BOS")
    elif state1 == "NEAR_BOS":
        reasons.append("1H_NEAR_BOS")
    if volume_accel_1h >= 1.15 or item.volume_accel_4h >= 1.15:
        reasons.append("VOLUME_ACCELERATION")
    if taker_buy_ratio_1h >= 0.52:
        reasons.append("TAKER_BUY_DOMINANT")
    if item.room_to_30d_high_pct >= 8.0:
        reasons.append("ROOM_CONTEXT_WIDE_30D_HIGH_DISTANCE")
    elif item.room_to_30d_high_pct > 0.0:
        reasons.append("ROOM_CONTEXT_NEAR_30D_HIGH")
    else:
        reasons.append("ROOM_CONTEXT_AT_OR_ABOVE_PRIOR_30D_HIGH")

    return Candidate(
        symbol=item.symbol,
        base_asset=item.base_asset,
        price=price,
        quote_volume_24h=item.quote_volume_24h,
        change_24h_pct=item.change_24h_pct,
        return_7d_pct=item.return_7d_pct,
        ema50_d1_distance_pct=item.ema50_d1_distance_pct,
        room_to_30d_high_pct=item.room_to_30d_high_pct,
        rs_24h_vs_btc_pct=item.rs_24h_vs_btc_pct,
        rs_7d_vs_btc_pct=item.rs_7d_vs_btc_pct,
        volume_accel_4h=item.volume_accel_4h,
        volume_accel_1h=volume_accel_1h,
        taker_buy_ratio_1h=taker_buy_ratio_1h,
        structure_4h=item.structure_4h,
        structure_1h=("HL+" if hl1 else "") + state1,
        score_freshness=item.score_freshness,
        score_relative_strength=item.score_relative_strength,
        score_structure=score_structure,
        score_flow=score_flow,
        score_room=item.score_room,
        score_liquidity=item.score_liquidity,
        total_score=total_score,
        status=status,
        rotation_state=rotation_state,
        flow_state=flow_state,
        freshness_state=freshness_state,
        room_state=room_state,
        flow_admission_count=flow_votes,
        reasons=reasons,
    ), None


def finalize_candidate(client: Any, item: Stage1) -> Candidate | None:
    row, _ = finalize_candidate_with_evidence(client, item)
    return row


def _reason_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        for code in row.get("reason_codes") or []:
            code_text = str(code)
            counts[code_text] = counts.get(code_text, 0) + 1
    return dict(sorted(counts.items()))


def _append_funnel_evidence(
    path: Path,
    *,
    captured_at_utc: str,
    rows: list[dict[str, Any]],
) -> int:
    if not rows:
        return 0
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        for row in rows:
            record = dict(row)
            record["captured_at_utc"] = captured_at_utc
            raw = (
                f"{captured_at_utc}|{record.get('stage')}|"
                f"{record.get('symbol')}|{','.join(record.get('reason_codes') or [])}"
            ).encode("utf-8")
            record["evidence_id"] = "FRE-" + hashlib.sha256(raw).hexdigest()[:20]
            handle.write(
                json.dumps(record, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
                + "\n"
            )
    return len(rows)


def fmt_pct(value: float) -> str:
    return f"{value:+.1f}%"


def fmt_ratio(value: float) -> str:
    return f"{value:.2f}x"


def print_report(candidates: list[Candidate], metadata: dict[str, Any]) -> None:
    print()
    print("FRESH ROTATION / PRE-EXPANSION — BINANCE SPOT CRYPTO ONLY")
    print(
        f"captured={metadata['captured_at_utc']} "
        f"canonical_crypto_universe={metadata['canonical_crypto_universe']} "
        f"stage1={metadata['stage1_selected']} "
        f"stage2={metadata['stage2_selected']}"
    )
    print(
        "Rank Symbol        Score Status          24H     7D   D1/EMA50 "
        "RS24/BTC RS7/BTC Room   Vol1H TakerBuy 4H           1H"
    )
    print("-" * 142)

    for rank, item in enumerate(candidates, start=1):
        print(
            f"{rank:>4} "
            f"{item.symbol:<12} "
            f"{item.total_score:>5.1f} "
            f"{item.status:<15} "
            f"{fmt_pct(item.change_24h_pct):>7} "
            f"{fmt_pct(item.return_7d_pct):>7} "
            f"{fmt_pct(item.ema50_d1_distance_pct):>9} "
            f"{fmt_pct(item.rs_24h_vs_btc_pct):>8} "
            f"{fmt_pct(item.rs_7d_vs_btc_pct):>7} "
            f"{item.room_to_30d_high_pct:>5.1f}% "
            f"{fmt_ratio(item.volume_accel_1h):>6} "
            f"{item.taker_buy_ratio_1h * 100:>7.1f}% "
            f"{item.structure_4h:<12} "
            f"{item.structure_1h:<12}"
        )
        print(f"     reasons: {', '.join(item.reasons)}")

    print()
    print("Catatan: ranking discovery, BUKAN signal BUY/READY dan BUKAN executor.")


def main() -> int:
    args = parse_args()
    if args.limit <= 0:
        raise SystemExit("--limit harus > 0")
    if args.stage1_universe < args.stage2_universe:
        raise SystemExit("--stage1-universe harus >= --stage2-universe")
    if args.stage2_universe < args.limit:
        raise SystemExit("--stage2-universe harus >= --limit")
    if args.workers <= 0:
        raise SystemExit("--workers harus > 0")

    BinancePublicClient, excluded_assets, is_excluded_spot_symbol = load_spot_runtime(
        args.spot_root
    )
    client = BinancePublicClient()

    # Canonical BotTrade Spot universe owner. This already applies active Spot
    # tradability, quote=USDT, crypto-only exclusions, and live ticker guard.
    tickers = client.get_all_tickers("USDT")
    canonical_crypto_universe = len(tickers)

    excluded_leaks = [
        ticker_symbol(ticker)
        for ticker in tickers
        if is_excluded_spot_symbol(ticker_symbol(ticker))
    ]
    if excluded_leaks:
        raise RuntimeError(
            "Canonical Spot universe mengandung excluded asset: "
            + ",".join(excluded_leaks[:10])
        )

    btc_d1 = client.get_klines("BTCUSDT", "1d", 70)
    btc_4h = client.get_klines("BTCUSDT", "4h", 90)
    btc_15m = client.get_klines("BTCUSDT", "15m", 120)
    if len(btc_d1) < 55 or len(btc_4h) < 35 or len(btc_15m) < 60:
        raise RuntimeError("BTC reference candles tidak cukup")

    early_candidates: list[EarlyExpansionCandidate] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        early_futures = {
            pool.submit(
                analyze_early_spot_expansion,
                client,
                ticker,
                btc_15m,
                is_excluded_spot_symbol,
            ): ticker
            for ticker in tickers
        }
        for future in as_completed(early_futures):
            row = future.result()
            if row is not None:
                early_candidates.append(row)
    early_priority = {"HYPER_ARMED": 2, "EARLY_HYPER_WATCH": 1}
    early_candidates.sort(
        key=lambda row: (
            early_priority.get(row.state, 0),
            row.rs_1h_vs_btc_pct,
            row.breakout_volume_ratio,
            row.quote_volume_24h,
        ),
        reverse=True,
    )

    stage1_tickers, prefilter_rejections = choose_stage1_tickers_with_evidence(
        tickers,
        min_quote_volume=args.min_quote_volume,
        max_count=args.stage1_universe,
        is_excluded_spot_symbol=is_excluded_spot_symbol,
    )

    stage1_rows: list[Stage1] = []
    stage1_rejections: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(analyze_stage1_with_evidence, client, ticker, btc_d1, btc_4h): ticker
            for ticker in stage1_tickers
        }
        for future in as_completed(futures):
            row, rejection = future.result()
            if row is not None:
                stage1_rows.append(row)
            if rejection is not None:
                stage1_rejections.append(rejection)

    stage1_rows.sort(
        key=lambda row: (row.preliminary_score, row.quote_volume_24h),
        reverse=True,
    )
    stage2_rows = stage1_rows[: args.stage2_universe]

    candidates: list[Candidate] = []
    flow_rejections: list[dict[str, Any]] = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = {
            pool.submit(finalize_candidate_with_evidence, client, row): row
            for row in stage2_rows
        }
        for future in as_completed(futures):
            row, rejection = future.result()
            if row is not None:
                candidates.append(row)
            if rejection is not None:
                flow_rejections.append(rejection)

    candidates.sort(
        key=lambda row: (row.total_score, row.quote_volume_24h),
        reverse=True,
    )
    top = candidates[: args.limit]

    # Market-mover telemetry is observational only. Fetch 1h/4h rolling
    # statistics in bounded batches; any failure remains fail-open and 24h
    # telemetry continues from the canonical ticker snapshot.
    rolling_tickers: dict[str, dict[str, dict[str, Any]]] = {}
    rolling_fetch_errors: dict[str, str] = {}
    mover_symbols = [ticker_symbol(ticker) for ticker in tickers if ticker_symbol(ticker)]
    known_symbols = set(client.get_spot_exchange_info())
    rolling_symbols, rolling_unknown_excluded = unknown_rolling_symbols(
        mover_symbols, known_symbols,
    )
    for window in ("1h", "4h"):
        try:
            rolling_tickers[window] = client.get_rolling_tickers(
                rolling_symbols,
                window,
                batch_size=100,
                known_symbols=known_symbols,
            )
        except Exception as exc:
            rolling_tickers[window] = {}
            rolling_fetch_errors[window] = type(exc).__name__
    captured_at_utc = datetime.now(timezone.utc).isoformat()
    prior_payload: dict[str, Any] = {}
    prior_output_path = Path(args.json_out)
    if prior_output_path.is_file():
        try:
            loaded_prior = json.loads(prior_output_path.read_text(encoding="utf-8"))
            if isinstance(loaded_prior, dict):
                prior_payload = loaded_prior
        except (OSError, json.JSONDecodeError):
            prior_payload = {}

    market_movers = build_market_mover_rotation(
        tickers,
        prior_payload=prior_payload,
        captured_at_utc=captured_at_utc,
        min_quote_volume=args.min_quote_volume,
        is_excluded_spot_symbol=is_excluded_spot_symbol,
        rolling_tickers=rolling_tickers,
        rolling_fetch_errors=rolling_fetch_errors,
    )
    rejection_rows = [
        *prefilter_rejections,
        *stage1_rejections,
        *flow_rejections,
    ]
    evidence_path = Path(args.evidence_jsonl) if args.evidence_jsonl else None
    evidence_write_status = "DISABLED"
    evidence_rows_written = 0
    evidence_write_error = None
    if evidence_path is not None:
        try:
            evidence_rows_written = _append_funnel_evidence(
                evidence_path,
                captured_at_utc=captured_at_utc,
                rows=rejection_rows,
            )
            evidence_write_status = "PASS"
        except Exception as exc:
            # Observability must never mutate discovery admission.
            evidence_write_status = "FAIL_OPEN"
            evidence_write_error = type(exc).__name__

    metadata = {
        "schema_version": "1.6.0",
        "model": "FRESH_ROTATION_TOP10_V1_2",
        "captured_at_utc": captured_at_utc,
        "execution_effect": "NONE",
        "canonical_signal_effect": "NONE",
        "service_effect": "NONE",
        "source": "BINANCE_SPOT_PUBLIC",
        "quote": "USDT",
        "market_mover_model": MARKET_MOVER_MODEL,
        "market_mover_schema_version": MARKET_MOVER_SCHEMA_VERSION,
        "market_mover_eligible_count": market_movers["eligible_count"],
        "market_mover_top_n": market_movers["top_n"],
        "market_mover_windows": market_movers["windows_supported"],
        "market_mover_multi_window_complete": market_movers["multi_window_complete"],
        "market_mover_rolling_fetch_errors": market_movers["rolling_fetch_errors"],
        "market_mover_rolling_unknown_excluded_count": rolling_unknown_excluded,
        "market_mover_changes_admission": False,
        "market_mover_changes_score": False,
        "universe_owner": "BOTTRADE_SPOT_BINANCE_PUBLIC_CLIENT",
        "spot_root": str(Path(args.spot_root).resolve()),
        "excluded_base_assets_count": len(excluded_assets),
        "canonical_crypto_universe": canonical_crypto_universe,
        "stage1_selected": len(stage1_tickers),
        "stage1_qualified": len(stage1_rows),
        "stage2_selected": len(stage2_rows),
        "final_candidates": len(candidates),
        "top_n": len(top),
        "candidate_pool_n": len(candidates),
        "reserve_pool_n": max(0, len(candidates) - len(top)),
        "early_spot_expansion_model": EARLY_EXPANSION_MODEL,
        "early_spot_expansion_schema_version": EARLY_EXPANSION_SCHEMA_VERSION,
        "early_spot_expansion_count": len(early_candidates),
        "early_hyper_watch_count": sum(1 for row in early_candidates if row.state == "EARLY_HYPER_WATCH"),
        "hyper_armed_count": sum(1 for row in early_candidates if row.state == "HYPER_ARMED"),
        "early_spot_expansion_min_quote_volume": EARLY_EXPANSION_DISCOVERY_MIN_QUOTE_VOLUME,
        "early_spot_expansion_futures_policy": "UNAVAILABLE_DOES_NOT_REJECT_SPOT_CONFIRMATION",
        "min_quote_volume": args.min_quote_volume,
        "stage1_pass_rate_pct": (
            round(len(stage1_rows) / len(stage1_tickers) * 100.0, 4)
            if stage1_tickers else 0.0
        ),
        "stage2_policy": "CAPACITY_SELECTION_FOR_1H_ENRICHMENT_NOT_A_HARD_GATE",
        "stage2_is_hard_gate": False,
        "flow_qualified": len(candidates),
        "flow_pass_rate_pct": (
            round(len(candidates) / len(stage2_rows) * 100.0, 4)
            if stage2_rows else 0.0
        ),
        "coverage_status": (
            "NORMAL_COVERAGE" if len(top) >= args.limit else "LOW_COVERAGE"
        ),
        "threshold_relaxation_on_low_coverage": False,
        "room_metric": "DISTANCE_TO_PRIOR_30D_HIGH",
        "room_distance_policy": "OBSERVATIONAL_RANKING_ONLY",
        "room_distance_hard_gate": False,
        "room_tp1_semantic_link": False,
        "funnel_evidence_schema": "SPOT_V4_FRESH_ROTATION_FUNNEL_EVIDENCE_V1",
        "prefilter_reject_count": len(prefilter_rejections),
        "stage1_reject_count": len(stage1_rejections),
        "flow_reject_count": len(flow_rejections),
        "prefilter_reject_reason_counts": _reason_counts(prefilter_rejections),
        "stage1_reject_reason_counts": _reason_counts(stage1_rejections),
        "flow_reject_reason_counts": _reason_counts(flow_rejections),
        "evidence_log_path": str(evidence_path) if evidence_path else None,
        "evidence_write_status": evidence_write_status,
        "evidence_rows_written": evidence_rows_written,
        "evidence_write_error": evidence_write_error,
        "evidence_changes_admission": False,
    }

    payload = {
        "metadata": metadata,
        "market_movers": market_movers,
        # Backward-compatible raw discovery Top-N.
        "candidates": [asdict(item) for item in top],
        # Ranked reserve pool for Signal Dev backfill. Scoring/admission is
        # identical to Top-N; only the output depth differs.
        "candidate_pool": [asdict(item) for item in candidates],
        "early_spot_expansion_candidates": [asdict(item) for item in early_candidates],
        "funnel_evidence": {
            "model": "SPOT_V4_FRESH_ROTATION_FUNNEL_EVIDENCE_V1",
            "schema_version": "1.0.0",
            "captured_at_utc": captured_at_utc,
            "execution_effect": "NONE",
            "decision_authority": "NONE",
            "changes_admission": False,
            "prefilter_rejections": sorted(
                prefilter_rejections,
                key=lambda row: (str(row.get("symbol") or ""), tuple(row.get("reason_codes") or [])),
            ),
            "stage1_rejections": sorted(
                stage1_rejections,
                key=lambda row: (str(row.get("symbol") or ""), tuple(row.get("reason_codes") or [])),
            ),
            "flow_rejections": sorted(
                flow_rejections,
                key=lambda row: (str(row.get("symbol") or ""), tuple(row.get("reason_codes") or [])),
            ),
        },
    }

    output_path = Path(args.json_out)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, indent=2, sort_keys=True),
        encoding="utf-8",
    )

    print_report(top, metadata)
    print(f"JSON={output_path}")

    if len(top) < args.limit:
        print(
            f"WARNING=only_{len(top)}_candidates_available_requested_{args.limit}",
            file=sys.stderr,
        )
        return 2

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
