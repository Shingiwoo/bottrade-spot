from .mtf_3_tier_cascade import MTF3TierCascade
from .confluence_trend_4h import ConfluenceTrend4H
from .mtf_3drive_v3 import MTF3DriveV3

PLUGINS = {
    MTF3TierCascade.STRATEGY_ID: MTF3TierCascade,
    ConfluenceTrend4H.STRATEGY_ID: ConfluenceTrend4H,
    MTF3DriveV3.STRATEGY_ID: MTF3DriveV3,
}
