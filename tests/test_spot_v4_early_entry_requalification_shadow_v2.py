from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_early_entry_requalification_shadow_v2.py"
spec = importlib.util.spec_from_file_location("early_requal_v2", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def registration(**overrides):
    row = {
        "symbol": "WDCUSDT",
        "detection_id": "DET-WDC",
        "checkpoint_at": "2026-09-03T14:00:00Z",
        "checkpoint_price": 433.44,
        "first_discovered_at": "2026-09-04T13:49:11Z",
        "detection_executable_fill_at": "2026-09-04T13:49:33Z",
        "detection_executable_fill_price": 465.57,
        "observer_registered_at": "2026-09-04T13:53:00Z",
        "observer_market_price": 461.76,
        "features_at_detection": {
            "complete": True,
            "cp_vs_prev1h_high_pct": -5.8782654014027935,
            "cp_dist_ema13_5m_pct": -4.071347151033578,
            "ema13_hold_5m_closed": 6,
            "higher_low_5m_proxy": True,
        },
        "lanes": {
            "FILTERED_EARLY_ENTRY": {
                "eligible": False,
                "blockers": [
                    "ENTRY_ZONE_CONSUMED:7.4128>2.5",
                    "TOO_FAR_BELOW_PREV_1H_HIGH:-5.8782654014027935",
                ],
            }
        },
    }
    row.update(overrides)
    return row


def test_stale_origin_blockers_can_be_rescued_only_by_confirmed_requalification():
    got = mod.evaluate_registration(registration())
    assert got["v1"]["eligible"] is False
    assert got["opportunity_origin"]["zone_consumed_vs_origin"] is True
    assert got["requalification"]["structure_confirmed"] is True
    assert got["requalification"]["current_vs_prev1h_high_pct"] >= -2.5
    assert got["v2"]["eligible"] is True
    assert got["v2"]["anchor_reset_allowed"] is True


def test_no_anchor_reset_when_higher_low_is_missing():
    raw = registration()
    raw["features_at_detection"] = dict(raw["features_at_detection"], higher_low_5m_proxy=False)
    got = mod.evaluate_registration(raw)
    assert got["requalification"]["structure_confirmed"] is False
    assert got["v2"]["anchor_reset_allowed"] is False
    assert got["v2"]["eligible"] is False


def test_no_anchor_reset_when_current_price_is_still_far_below_structure():
    raw = registration(detection_executable_fill_price=435.0, observer_market_price=435.0)
    got = mod.evaluate_registration(raw)
    assert got["requalification"]["current_vs_prev1h_high_pct"] < -2.5
    assert got["requalification"]["structure_confirmed"] is False
    assert got["v2"]["eligible"] is False


def test_fresh_requalification_can_still_be_blocked_by_new_local_chase():
    raw = registration(observer_market_price=480.0)
    got = mod.evaluate_registration(raw)
    assert got["requalification"]["structure_confirmed"] is True
    assert got["requalification"]["current_move_from_anchor_pct"] > 2.5
    assert got["v2"]["eligible"] is False
    assert "REQUALIFICATION_ENTRY_ZONE_CONSUMED" in got["v2"]["execution_reasons"]


def test_outcome_fields_do_not_change_selection():
    a = mod.evaluate_registration(registration())
    raw = registration(mfe_pct=100.0, mae_pct=-50.0, highest_tp_hit=10)
    b = mod.evaluate_registration(raw)
    assert a["v2"] == b["v2"]
    assert mod.SELECTION_USES_OUTCOME is False
