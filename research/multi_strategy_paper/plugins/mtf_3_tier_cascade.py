"""MTF-3-Tier-Cascade plugin (100% port of /root/strategy/MTF-3-Tier-Cascade.md)."""
from __future__ import annotations

from plugins._mtf_common import MTFStrategyBase


class MTF3TierCascade(MTFStrategyBase):
    STRATEGY_ID = "MTF_3_TIER_CASCADE"
    MODE = "cascade_file"
    REQUIRED_TIMEFRAMES = ("15m", "1h")
    DEFAULT_PARAMS = {
        "snr_period": 10,
        "vol_pump_mult": 2.0,
        "atr_sl_mult": 1.6,
        "trail_atr_mult": 2.4,
        "max_sl_pct": 1.8,
        "min_sl_pct": 0.4,
        "cooldown": 2,
    }
