from screener_v33.spot_v4 import (
    ARCHITECTURE_VERSION,
    DEV_VERSION,
    EXECUTION_EFFECT,
    LIVE_ORDER_EFFECT,
)


def test_spot_v4_rc1_package_metadata_is_versioned_paper_owner():
    assert DEV_VERSION == "4.0.0-rc1-paper"
    assert ARCHITECTURE_VERSION == "SPOT_V4_RC1_VERSIONED_PAPER_OWNER_V1"
    assert EXECUTION_EFFECT == "PAPER_ONLY"
    assert LIVE_ORDER_EFFECT == "NONE"
