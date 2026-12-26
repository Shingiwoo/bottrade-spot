"""MTF-3-Tier-Trend-v2 plugin (100% port of /root/strategy/MTF-3-Tier-Trend-v2.md)."""
from __future__ import annotations

from plugins._mtf_common import MTFStrategyBase


class MTF3TierTrendV2(MTFStrategyBase):
    STRATEGY_ID = "MTF_3_TIER_TREND_V2"
    MODE = "trend_v2_file"
    REQUIRED_TIMEFRAMES = ("15m", "1h")
    DEFAULT_PARAMS = {
        "snr_period": 10,
        "vol_pump_mult": 2.2,
        "atr_sl_mult": 1.6,
        "max_sl_pct": 2.0,
        "min_sl_pct": 0.4,
        "cooldown": 2,
    }
