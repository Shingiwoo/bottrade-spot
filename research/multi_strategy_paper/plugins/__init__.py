from .mtf_3_tier_trend_v2 import MTF3TierTrendV2
from .mtf_3_tier_cascade import MTF3TierCascade
from .confluence_scalper_1h import ConfluenceScalper1H

PLUGINS = {
    MTF3TierTrendV2.STRATEGY_ID: MTF3TierTrendV2,
    MTF3TierCascade.STRATEGY_ID: MTF3TierCascade,
    ConfluenceScalper1H.STRATEGY_ID: ConfluenceScalper1H,
}
