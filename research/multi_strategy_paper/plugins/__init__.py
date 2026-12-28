from .mtf_3_tier_cascade import MTF3TierCascade
from .confluence_trend_4h import ConfluenceTrend4H

PLUGINS = {
    MTF3TierCascade.STRATEGY_ID: MTF3TierCascade,
    ConfluenceTrend4H.STRATEGY_ID: ConfluenceTrend4H,
}
