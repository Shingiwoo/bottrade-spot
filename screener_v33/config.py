from __future__ import annotations

import datetime as dt
import logging
from dataclasses import dataclass
from typing import Any

import pandas as pd

VERSION = "3.3.35"
SCORE_SCHEMA_VERSION = "3.3.16"
UTC = dt.timezone.utc
LOGGER = logging.getLogger("coin_screener")

CONFIG: dict[str, Any] = {
    "QUOTE_ASSET": "USDT",
    # Legacy single-symbol fallback. Full-market Main admission uses
    # the dynamic nearest-rank thresholds below.
    "MIN_VOLUME_USDT": 2_000_000,
    "MAIN_CORE_VOLUME_QUANTILE": 0.60,
    "MAIN_CORE_ABSOLUTE_FLOOR_USDT": 750_000,
    "MAIN_PROMOTION_VOLUME_QUANTILE": 0.25,
    "MAIN_PROMOTION_ABSOLUTE_FLOOR_USDT": 250_000,
    "MAIN_PROMOTION_MIN_TRADES_24H": 500,
    "MAIN_PROMOTION_MAX_SPREAD_PCT": 0.60,
    # Canonical policy: this is TP1 distance from entry, not resistance room.
    "MAIN_PROMOTION_MIN_TP1_PCT": 4.0,
    # Deprecated compatibility alias. Do not use as resistance-room policy.
    "MAIN_PROMOTION_MIN_ROOM_PCT": 4.0,
    "MAIN_PROMOTION_ALLOWED_STATUSES": (
        "WAIT_TRIGGER",
        "WAIT_RETEST",
        "READY_CANDIDATE",
    ),
    "MAIN_PROMOTION_ALLOWED_LANES": (
        "FAST_RELOAD",
        "REVERSAL_WATCH",
        "PUMP_SQUEEZE",
    ),
    "VOL_PULLBACK_MIN": 3_000_000,
    "VOL_BREAKOUT_MIN": 5_000_000,
    "VOL_ANOMALY_MIN": 2_000_000,
    "RSI_1D_MIN": 40,
    "RSI_1D_MAX": 75,
    "RSI_4H_PULLBACK_MIN": 35,
    "RSI_4H_PULLBACK_MAX": 70,
    "RSI_4H_BREAKOUT_MIN": 55,
    "RSI_4H_BREAKOUT_MAX": 82,
    "RSI_4H_VOLANOM_MAX": 80,
    "STOCH_1H_PULLBACK_MAX": 30,
    "STOCH_15M_PULLBACK_MAX": 25,
    "VOL_SPIKE_MIN_MULT": 1.5,
    "VOL_SPIKE_BREAKOUT": 1.8,
    "VOL_SPIKE_ANOMALY": 2.5,
    "EMA_FAST": 13,
    "EMA_MID": 21,
    "EMA_SLOW": 50,
    "EMA_MACRO": 200,
    "RSI_PERIOD": 14,
    "HHLL_LOOKBACK": 5,
    "HHLL_SWING_COUNT": 3,
    "KLINE_1D_LIMIT": 260,
    "KLINE_4H_LIMIT": 260,
    "KLINE_1H_LIMIT": 260,
    "KLINE_15M_LIMIT": 160,
    "VWAP_WINDOW_1H": 24,
    "CVD_WINDOW_4H": 20,
    "BBW_PERIOD": 20,
    "BBW_HISTORY": 100,
    "BBW_SQUEEZE_PERCENTILE": 20.0,
    "BBW_WIDE_PERCENTILE": 80.0,
    "BBW_EXPANSION_MULT": 1.10,
    "TP1_MAX_PCT": 12.0,
    "SL_ALTCOIN": -2.5,
    "SL_LARGECAP": -2.0,
    "RR_MIN": 2.0,
    "INVALIDATION_ATR_BUFFER": 0.25,
    "MAIN_INVALIDATION_ATR_MULT": {
        "PULLBACK": 1.0,
        "BREAKOUT": 0.75,
        "VOL_ANOMALY": 1.0,
        "CONTINUATION_RECLAIM": 0.75,
        "INITIAL_IMPULSE_15M": 0.75,
        "PRE_PUMP_STRUCTURE_ARMED": 0.50,
    },
    "MAIN_MODE_RISK_MAX_PCT": {
        "PULLBACK": 5.0,
        "BREAKOUT": 4.0,
        "VOL_ANOMALY": 4.0,
        "CONTINUATION_RECLAIM": 5.0,
        "INITIAL_IMPULSE_15M": 4.0,
        "PRE_PUMP_STRUCTURE_ARMED": 4.0,
    },
    "MAIN_MODE_TP1_MAX_PCT": {
        "PULLBACK": 15.0,
        "BREAKOUT": 15.0,
        "VOL_ANOMALY": 12.0,
        "CONTINUATION_RECLAIM": 15.0,
        "INITIAL_IMPULSE_15M": 12.0,
        "PRE_PUMP_STRUCTURE_ARMED": 15.0,
    },
    "PUMP_TP1_MAX_PCT": 12.0,
    "MAIN_CONTINUATION_HOLD_BARS": 6,
    "MAIN_CONTINUATION_HOLD_MIN": 4,
    "MAIN_CONTINUATION_EMA13_TOLERANCE_PCT": 0.35,
    "MAIN_CONTINUATION_EXTENSION_MAX_PCT": 3.0,
    "MAIN_CONTINUATION_ROOM_MIN_PCT": 4.0,
    "MAIN_CONTINUATION_MICRO_LOOKBACK": 5,
    "MAIN_CONTINUATION_SELL_VOLUME_RATIO_MAX": 0.90,
    "MAIN_CONTINUATION_MAX_BARS_SINCE_PEAK": 12,
    "MAIN_CONTINUATION_MAX_DRAWDOWN_PCT": 4.0,
    "MAIN_CONTINUATION_BREAKOUT_BUFFER_PCT": 0.15,
    "MAIN_CONTINUATION_BREAKOUT_SPREAD_MULT": 2.0,
    "MAIN_CONTINUATION_REQUIRE_ACTIVE_IMPULSE": True,
    "QUARANTINE_CONTINUATION_RECLAIM": True,
    "QUARANTINE_PUMP_SQUEEZE_UNTIL_CONTROL_PASS": True,
    "LIFECYCLE_ACTIVE_STATES": ("READY_SIGNAL", "FILLED_NO_EVENT", "PENDING"),
    "LIFECYCLE_ACTIVE_TTL_HOURS": 24,
    "RECENT_PHASE_LOOKBACK_BARS_15M": 96,
    "RECENT_PHASE_BASE_LOOKBACK_BARS": 8,
    "IMPULSE_EPISODE_PERSIST_BARS_15M": 96,
    "PULLBACK_EXECUTION_MICRO_LOOKBACK_5M": 4,
    "PULLBACK_EXECUTION_EMA_ACCEPT_BARS_5M": 2,
    "PULLBACK_RECOVERY_MAX_DRAWDOWN_PCT": 18.0,
    "PULLBACK_CHOPPY_DECREASING_VOLUME_RISK": True,
    "CONTINUATION_LOCAL_SUPPORT_LOOKBACK_15M": 24,
    "CONTINUATION_LOCAL_SWING_LOOKBACK": 2,
    "CONTINUATION_LOCAL_ATR_MULT": 0.75,
    "CONTINUATION_REARM_ENABLED": True,
    "CONTINUATION_REARM_MIN_REFERENCE_SHIFT_PCT": 0.05,
    "CONTINUATION_REARM_MAX_GENERATIONS_PER_EPISODE": 3,
    "INITIAL_IMPULSE_LOOKBACK_BARS_15M": 8,
    "INITIAL_IMPULSE_MIN_PCT": 6.0,
    "INITIAL_IMPULSE_VOLUME_ACCEL_MIN": 1.25,
    "INITIAL_IMPULSE_EXTENSION_MAX_PCT": 3.0,
    "ENTRY_ZONE_PCT": 0.30,
    "TOP_N": 15,
    "MAIN_DIAGNOSTIC_TOP_N": 20,
    "PUMP_VOL_MIN_USDT": 50_000,
    "PUMP_SCORE_MIN": 6,
    "PUMP_SCORE_MAX": 27,
    "PUMP_CHG24_MAX": 25.0,
    "PUMP_CHG24_MIN": -10.0,
    "PUMP_LOW_52W_DIST_MAX": 30.0,
    "PUMP_TOP_N": 8,
    "PUMP_TABLE_MODE": "compact",
    "PUMP_FULL_TABLE_MIN_WIDTH": 190,
    "PUMP_STACKED_TABLE_MAX_WIDTH": 94,
    "PUMP_RELOAD_LOOKBACK_HOURS": 20,
    "PUMP_RELOAD_IMPULSE_MIN_PCT": 6.0,
    "PUMP_RELOAD_PULLBACK_MIN_PCT": 2.5,
    "PUMP_RELOAD_PULLBACK_MAX_PCT": 12.0,
    "PUMP_RELOAD_HOLD_ABOVE_BASE_MIN_PCT": 2.5,
    "PUMP_RELOAD_RANGE_MAX_PCT": 2.5,
    "PUMP_RELOAD_EMA13_TOLERANCE_PCT": 0.8,
    "PUMP_RELOAD_VOLUME_ACCEL_MIN": 1.25,
    "PUMP_RELOAD_ROOM_MIN_PCT": 4.0,
    "PUMP_RELOAD_RECENT_BARS": 6,
    "PUMP_RELOAD_SCORE_BONUS": 4,
    "PUMP_TRIGGER_ZONE_PCT": 0.30,
    "PUMP_TP1_MIN_PCT": 4.0,
    "PUMP_MIN_RR": 2.0,
    "PUMP_INVALID_ATR_BUFFER": 0.25,
    "PUMP_TRIGGER_MICRO_LOOKBACK": 5,
    "PUMP_TRIGGER_VOLUME_LOOKBACK": 8,
    "PUMP_TRIGGER_MIN_VOLUME_ACCEL": 1.15,
    "PUMP_TRIGGER_FAST_RELOAD_MIN_VOLUME_ACCEL": 1.25,
    "PUMP_TRIGGER_EMA_ACCEPT_BARS": 2,
    "PUMP_SQUEEZE_TRIGGER_MAX_AGE_MINUTES": 45,
    "PUMP_REVERSAL_TRIGGER_MAX_AGE_MINUTES": 60,
    "PUMP_PHASE_MAX_BARS_SINCE_PEAK": 4,
    "PUMP_PHASE_MAX_DRAWDOWN_PCT": 4.0,
    "MISSED_MOVER_RANKING_CHANGE_TOLERANCE_PP": 2.0,
    "MISSED_MOVER_REFERENCE_TIME_TOLERANCE_MINUTES": 10,
    "MISSED_MOVER_SCREENSHOT_TIME_SEARCH_MINUTES": 180,
    "MISSED_MOVER_SCREENSHOT_TIME_STEP_MINUTES": 1,
    "MISSED_MOVER_EXACT_PRICE_LOOKBACK_SECONDS": 120,
    "SHADOW_ACCEPTANCE_DEFAULT_INTERVAL_MINUTES": 15,
    "SMC_SHADOW_ENABLED": True,
    "SMC_INTERNAL_PIVOT_LEFT": 2,
    "SMC_INTERNAL_PIVOT_RIGHT": 2,
    "SMC_SETUP_PIVOT_LEFT": 3,
    "SMC_SETUP_PIVOT_RIGHT": 2,
    "SMC_EQUAL_LEVEL_PIVOT_LEFT": 2,
    "SMC_EQUAL_LEVEL_PIVOT_RIGHT": 2,
    "SMC_EQUAL_LEVEL_TOLERANCE_ATR": 0.20,
    "SMC_SWEEP_LOOKBACK_BARS": 8,
    "SMC_EQUILIBRIUM_BAND": 0.08,
    "SMC_FVG_MIN_SIZE_ATR": 0.15,
    "SMC_ORDER_BLOCK_LOOKBACK": 8,
    "SMC_SHADOW_CONFLUENCE_MIN_SCORE": 5,
    "SMC_STRUCTURE_SCORE_MAX": 5,
    "SMC_EXECUTION_SCORE_MAX": 5,
    "SMC_FINAL_DIRECTION_GATE_ENABLED": True,
    "SMC_REQUIRE_FRESH_BULLISH_SEQUENCE_FOR_READY": True,
    "SMC_CONFLICT_STATUS": "WAIT_FRESH_BULLISH_STRUCTURE",
    "SNR_SHADOW_ENABLED": True,
    "SNR_TIMEFRAMES": ("5m", "15m", "1h", "4h"),
    "SNR_DONCHIAN_TIMEFRAMES": ("5m", "15m"),
    "SNR_PIVOT_SETTINGS": {
        "5m": (2, 2),
        "15m": (3, 2),
        "1h": (3, 3),
        "4h": (3, 3),
    },
    "SNR_DONCHIAN_LOOKBACK": {
        "5m": 10,
        "15m": 10,
        "1h": 12,
        "4h": 12,
    },
    "SNR_ATR_PERIOD": 50,
    "SNR_ZONE_DEPTH_ATR_MULT": 0.35,
    "SNR_BREAK_BUFFER_ATR_MULT": 0.10,
    "SNR_INVALIDATION_BUFFER_ATR_MULT": 0.25,
    # Diagnostic threshold only. Nearest-resistance distance is not a READY gate.
    "SNR_ROOM_DIAGNOSTIC_THRESHOLD_PCT": 4.0,
    # Deprecated compatibility alias for historical artifacts/tests.
    "SNR_MIN_ROOM_TO_RESISTANCE_PCT": 4.0,
    "SNR_MERGE_OVERLAPPING": True,
    "SNR_ROLE_REVERSAL_ENABLED": True,
    "SNR_AGE_DECAY_PER_BAR": 0.05,
    "SNR_MIN_ACTIONABLE_STRENGTH": 5.0,
    "SNR_READY_REQUIRE_MATURE_SUPPORT": True,
    "SNR_ROLE_REVERSAL_MIN_AGE_BARS": 1,
    "SNR_ROLE_REVERSAL_MIN_TOUCH_EPISODES": 1,
    "SNR_TIMEFRAME_WEIGHTS": {
        "5m": 8.0,
        "15m": 14.0,
        "1h": 22.0,
        "4h": 30.0,
    },
    "SNR_READY_ROOM_GATE_ENABLED": True,
    "SNR_STRUCTURAL_SALVAGE_ENABLED": True,
    "PREPLAN_EXECUTION_KLINE_LIMIT": 160,
    "GAINER_DIAGNOSTIC_ADMISSION_ENABLED": True,
    "GAINER_DIAGNOSTIC_TOP_N": 50,
    "GAINER_DIAGNOSTIC_MIN_CHANGE_24H_PCT": 2.0,
    "PRE_PUMP_STRUCTURE_PROMOTION_ENABLED": True,
    "PRE_PUMP_EXECUTION_SCORE_MIN": 4,
    "PRE_PUMP_MAX_CHASE_FROM_TRIGGER_PCT": 2.5,
    "PRE_PUMP_TRIGGER_VOLUME_ACCEL_MIN": 1.05,
    "PRE_PUMP_TRIGGER_MICRO_LOOKBACK": 5,
    "PRE_PUMP_TRIGGER_VOLUME_LOOKBACK": 8,
    "PRE_PUMP_ENTRY_ZONE_BELOW_PCT": 0.50,
    "PRE_PUMP_ENTRY_ZONE_ABOVE_PCT": 0.60,
    "PRE_PUMP_PREMIUM_REQUIRES_RETEST": True,
    "PRE_PUMP_REQUIRE_MATURE_SUPPORT": True,
    "PRE_PUMP_RETEST_LOOKBACK_BARS": 12,
    "PRE_PUMP_RETEST_CLOSE_BUFFER_PCT": 0.0,
    "PRE_PUMP_MIN_STOP_ATR_MULT": 0.35,
    "PRE_PUMP_MIN_STOP_SPREAD_MULT": 3.0,
    "PRE_PUMP_MIN_STOP_FROM_ENTRY_LOW_PCT": 0.20,
    "PRE_PUMP_GAINER_PERSISTENCE_MIN_SCANS": 2,
    "PRE_PUMP_REARM_COOLDOWN_MINUTES": 30,
    "PRE_PUMP_REARM_HOLD_MIN_BARS": 4,
    "PRE_PUMP_REARM_MAX_GENERATIONS": 3,
    "GAINER_PERSISTENCE_MAX_GAP_MINUTES": 45,
    "GAINER_PERSISTENCE_HISTORY_LIMIT": 20,
    # v3.3.35 bounded leader-rotation discovery. Discovery never grants READY.
    "LEADER_ROTATION_DISCOVERY_ENABLED": True,
    "LEADER_ROTATION_MAX_CANDIDATES": 40,
    "LEADER_ROTATION_MIN_QUOTE_VOLUME_USDT": 500_000.0,
    "LEADER_ROTATION_SCAN_RETURN_MIN_PCT": 0.20,
    "LEADER_ROTATION_CHANGE_ACCEL_MIN_PP": 0.10,
    "LEADER_ROTATION_NEAR_HIGH_MAX_PCT": 2.5,
    "LEADER_ROTATION_EARLY_CHANGE_MIN_PCT": 0.5,
    "LEADER_ROTATION_EARLY_CHANGE_MAX_PCT": 12.0,
    "LEADER_ROTATION_REVERSAL_SCAN_RETURN_MIN_PCT": 0.60,
    "LEADER_ROTATION_REVERSAL_ACCEL_MIN_PP": 0.50,
    "LEADER_ROTATION_REVERSAL_MAX_CHANGE_24H_PCT": 8.0,
    "LEADER_ROTATION_SOURCE_QUOTAS": {
        "SCAN_ACCELERATION": 8,
        "EARLY_MOMENTUM": 8,
        "TOP_GAINER": 8,
        "VOLUME_ROTATION": 6,
        "NEAR_24H_HIGH": 6,
        "REVERSAL": 4,
    },
    # Premium retest must complete touch -> acceptance -> later hold.
    "PRE_PUMP_RETEST_EMA_HOLD_MIN_BARS": 2,
    "PRE_PUMP_RETEST_VOLUME_WINDOW_BARS": 3,
    "PRE_PUMP_RETEST_VOLUME_BASELINE_BARS": 8,
    "PRE_PUMP_RETEST_BUY_VOLUME_ACCEL_MIN": 1.05,
    # Research-only denominator for high-mover recall.
    "FORWARD_HIGH_MOVER_AUDIT_ENABLED": True,
    "FORWARD_AUDIT_CHECKPOINT_MINUTES": 120,
    "FORWARD_AUDIT_HORIZON_HOURS": 24.0,
    "LIVE_TICKER_MAX_AGE_SECONDS": 180.0,
    "LIVE_CLOCK_SKEW_TOLERANCE_SECONDS": 10.0,
    "LIVE_EXCHANGE_INFO_CACHE_SECONDS": 300.0,
    "LIVE_KLINE_MAX_AGE_SECONDS": {
        "1m": 180.0,
        "3m": 360.0,
        "5m": 600.0,
        "15m": 1800.0,
        "30m": 3600.0,
        "1h": 7200.0,
        "2h": 14400.0,
        "4h": 28800.0,
        "6h": 43200.0,
        "8h": 57600.0,
        "12h": 86400.0,
        "1d": 172800.0,
        "3d": 432000.0,
        "1w": 691200.0,
    },
    "SMC_TELEGRAM_SHADOW_TOP_N": 3,
    "RR_COMPARISON_EPSILON": 1e-6,
    "BASE_URL": "https://api.binance.com",
    "TIMEOUT": 10,
    "MAX_WORKERS": 8,
    "REVALIDATION_WORKERS": 6,
    "REQUESTS_PER_SECOND": 18.0,
    "TRIGGER_REVALIDATION_INTERVAL": "15m",
    "TRIGGER_REVALIDATION_LIMIT": 80,
    "TRIGGER_REVALIDATION_LIMITS": {
        "1m": 80,
        "5m": 80,
        "15m": 160,
    },
    "HISTORICAL_TRIGGER_CONTRACT_HISTORY_BARS": 80,
    "TRIGGER_INTERVALS_MAIN": {
        "PULLBACK": "5m",
        "BREAKOUT": "5m",
        "VOL_ANOMALY": "5m",
        "CONTINUATION_RECLAIM": "5m",
        "INITIAL_IMPULSE_15M": "5m",
        "PRE_PUMP_STRUCTURE_ARMED": "5m",
    },
    "TRIGGER_INTERVALS_PUMP": {
        "FAST_RELOAD": "1m",
        "REVERSAL_WATCH": "5m",
        "PUMP_SQUEEZE": "5m",
    },
    "HISTORICAL_TRIGGER_DEFAULT_INTERVAL": "15m",
    "HISTORICAL_PEAK_INTERVAL": "1m",
    "HISTORICAL_EXECUTION_LOOKBACK_SECONDS": 60,
    "HISTORICAL_READY_FILL_POLICY_DETECTION": "LAST_AGG_TRADE_OR_CLOSED_1M",
    "HISTORICAL_READY_FILL_POLICY_FUTURE": "TRIGGER_CANDLE_CLOSE",
    "RETRY_TOTAL": 3,
    "RETRY_BACKOFF": 0.5,
}

STABLECOINS = {
    "USDC", "BUSD", "DAI", "TUSD", "USDP", "USDD", "FRAX", "LUSD",
    "GUSD", "FDUSD", "PYUSD", "SUSD", "USDE", "USDS", "EUR", "PAX",
    "USD1", "XUSD", "USUAL", "BFUSD", "RLUSD", "AEUR", "EURI", "EURITE",
}
NON_CRYPTO_BACKED_ASSETS = {"PAXG", "XAUT"}

# Binance bStocks / tokenized-equity assets are not crypto-native assets.
# Keep them outside the BS crypto universe before indicators/strategies run.
# Catalog snapshot verified 2026-09-17 from Binance Spot bStocks notices:
# 2026-08-28 comprehensive Spot-bot catalog plus 2026-09-02, 2026-09-09,
# 2026-09-14 and 2026-09-16 Spot additions. This is exact membership, never a `B` suffix
# heuristic. Refresh this set whenever Binance adds/removes bStocks.
TOKENIZED_EQUITY_ASSETS = {
    "AAOIB", "AAPLB", "ALABB", "AMATB", "AMDB", "AMZNB", "ARMB",
    "ASMLB", "ASTSB", "AVGOB", "AXTIB", "BABAB", "BEB", "BMNRB",
    "BNCB", "CBRSB", "COHRB", "COINB", "CRCLB", "CRDOB", "CRMB",
    "CRWDB", "CRWVB", "DELLB", "DJTB", "DRAMB", "EWYB", "FLNCB",
    "GLWB", "GMEB", "GOOGLB", "GPROB", "GSB", "HIMSB", "HOODB", "IBMB",
    "INTCB", "INTWB", "IRENB", "KORUB", "LITEB", "METAB", "MRNAB",
    "MRVLB", "MSFTB", "MSTRB", "MUB", "MUUB", "MVLLB", "NBISB",
    "NFLXB", "NOKB", "NVDAB", "ORCLB", "PLTRB", "PYPLB", "QCOMB",
    "QNTB", "QQQB", "RDDTB", "RKLBB", "SKHYB", "SMCIB", "SMHB", "SNDKB",
    "SNXXB", "SOXLB", "SOXSB", "SPCXB", "SPYB", "SQQQB", "STXB",
    "TQQQB", "TSLAB", "TSMB", "USARB", "WDCB",
}

# Wrapped/tokenized benchmark proxies are excluded from the altcoin/missed-
# mover universe. They primarily replicate an underlying benchmark and do
# not represent independent Signal-Beta opportunities.
BENCHMARK_PROXY_ASSETS = {"WBTC"}

EXCLUDED_BASE_ASSETS = (
    STABLECOINS
    | NON_CRYPTO_BACKED_ASSETS
    | TOKENIZED_EQUITY_ASSETS
    | BENCHMARK_PROXY_ASSETS
)


def is_excluded_spot_symbol(symbol: Any, quote: str = "USDT") -> bool:
    """Return True only for exact excluded base-asset membership.

    This deliberately does not use a suffix heuristic; e.g. ARB and MUBARAK
    remain eligible unless their exact base asset is explicitly excluded.
    """
    normalized = str(symbol or "").strip().upper()
    normalized_quote = str(quote or "").strip().upper()
    if not normalized:
        return False
    if normalized_quote and normalized.endswith(normalized_quote):
        base = normalized[:-len(normalized_quote)]
    else:
        base = normalized
    return base in EXCLUDED_BASE_ASSETS

PUMP_BEARISH_FLOW_SIGNALS = {"SELL_PRESSURE"}
PUMP_DISTRIBUTION_SIGNALS = {"DISTRIBUTION_PROXY", "SELL_PRESSURE"}
PUMP_COMPRESSION_SIGNALS = {"SQUEEZE", "SQUEEZE_EXPANDING"}

LARGE_CAPS = {"BTC", "ETH", "BNB", "SOL", "XRP", "ADA", "AVAX", "DOGE"}

KLINE_COLUMNS = [
    "open_time", "open", "high", "low", "close", "volume", "close_time",
    "quote_volume", "trades", "taker_buy_base", "taker_buy_quote", "ignore",
]
NUMERIC_COLUMNS = [
    "open", "high", "low", "close", "volume", "quote_volume",
    "taker_buy_base", "taker_buy_quote",
]

@dataclass(frozen=True, slots=True)
class EvaluationContext:
    as_of: pd.Timestamp
    historical: bool

    @classmethod
    def live(cls) -> "EvaluationContext":
        return cls(as_of=pd.Timestamp.now(tz="UTC"), historical=False)


def ensure_utc_timestamp(value: Any) -> pd.Timestamp:
    ts = pd.Timestamp(value)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    else:
        ts = ts.tz_convert("UTC")
    return ts
