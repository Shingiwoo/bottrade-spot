from __future__ import annotations

import importlib.util
from pathlib import Path

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_entry_engine_v2_paired_replay_v1.py"
spec = importlib.util.spec_from_file_location("entry_engine_v2", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(mod)


def plan(**overrides):
    row = {
        "symbol": "VETUSDT",
        "lane": "MEDIUM",
        "matrix_cell": "MEDIUM_PULLBACK",
        "setup_episode_id": "EP-VET",
        "strategy_candidate_id": "DET-VET::MEDIUM_PULLBACK",
        "first_discovered_at": "2026-08-13T12:19:00Z",
        "first_discovery_price": 0.00448,
        "setup_detected_at": "2026-08-19T15:45:00Z",
        "setup_detected_price": 0.00467,
        "local_chase_pct": 5.0,
        "entry_type": "PENDING_PULLBACK",
        "entry_zone_low": 0.004668,
        "entry_zone_high": 0.004708,
        "entry_reference": 0.004688,
        "entry_reference_source": "RECONSTRUCTED_CAUSAL_5M_REFERENCE",
    }
    row.update(overrides)
    return row


def confirmation(*, bos15_at="2026-08-19T15:50:00Z", bos15_price=0.00470,
                 hold15_at="2026-08-19T16:00:00Z", hold15_price=0.00468,
                 bos5_at="2026-08-19T15:50:00Z", bos5_price=0.00469,
                 hold5_at="2026-08-19T15:55:00Z", hold5_price=0.00468,
                 bos1h_at="2026-08-19T17:00:00Z"):
    return {
        "timeframes": {
            "15m": {
                "bos_at": bos15_at,
                "bos_price": bos15_price,
                "ema13_hold4_at": hold15_at,
                "ema13_hold4_price": hold15_price,
            },
            "5m": {
                "bos_at": bos5_at,
                "bos_price": bos5_price,
                "ema13_hold4_at": hold5_at,
                "ema13_hold4_price": hold5_price,
            },
            "1h": {"bos_at": bos1h_at, "bos_price": 0.00475},
        }
    }


def bar(open_time, op, high, low, close):
    return {"open_time": open_time, "close_time": open_time, "open": op, "high": high, "low": low, "close": close}


def test_vet_old_origin_does_not_define_current_chase_after_requalification():
    got = mod.build_candidate(plan=plan(), confirmation=confirmation())
    assert got["move_from_origin_at_structure_pct"] > 4.0
    assert got["move_from_requalification_at_structure_pct"] < 1.0
    assert got["v2_chase_valid"] is True
    assert got["entry_route"] == "PENDING_RETEST_OR_PULLBACK"
    assert got["opportunity_origin_price"] == 0.00448
    assert got["requalification_anchor_price"] == 0.00467


def test_banana_pending_pullback_uses_first_post_plan_touch_only():
    bars = [
        bar("2026-09-04T15:40:00Z", 3.94, 3.95, 3.93, 3.94),  # before plan, ignored
        bar("2026-09-04T15:45:00Z", 3.99, 4.01, 3.98, 4.00),
        bar("2026-09-04T16:00:00Z", 3.97, 3.98, 3.935, 3.95),
    ]
    fill = mod.first_touch_after_plan(bars, plan_at="2026-09-04T15:44:59Z", zone_low=3.941287, zone_high=3.941287)
    assert fill is not None
    assert fill["fill_at"] == "2026-09-04T16:00:00Z"
    assert abs(fill["fill_price"] - 3.941287) < 1e-12


def test_epic_pending_reference_is_not_assumed_filled_without_future_touch():
    bars = [
        bar("2026-09-04T14:45:00Z", 0.3440, 0.3450, 0.3430, 0.3445),
        bar("2026-09-04T14:50:00Z", 0.3445, 0.3460, 0.3431, 0.3450),
    ]
    fill = mod.first_touch_after_plan(bars, plan_at="2026-09-04T14:44:59Z", zone_low=0.3408, zone_high=0.3408)
    assert fill is None


def test_old_origin_chase_can_be_blocked_while_requalification_chase_is_valid():
    stx = mod.build_candidate(
        plan=plan(symbol="STXUSDT", first_discovery_price=789.88, setup_detected_price=849.18, local_chase_pct=7.507,
                  entry_type="CURRENT_PRICE", entry_zone_low=844.28, entry_zone_high=844.28),
        confirmation=confirmation(bos15_price=838.43, hold15_price=838.43, bos5_price=838.43, hold5_price=838.43),
    )
    cohr = mod.build_candidate(
        plan=plan(symbol="COHRUSDT", first_discovery_price=259.87, setup_detected_price=281.08, local_chase_pct=8.162,
                  entry_type="CURRENT_PRICE", entry_zone_low=279.95, entry_zone_high=279.95),
        confirmation=confirmation(bos15_price=278.77, hold15_price=278.77, bos5_price=278.77, hold5_price=278.77),
    )
    summary = mod.summarize([stx, cohr])
    assert summary["old_origin_chase_blocked_count"] == 2
    assert summary["v2_requalification_chase_blocked_count"] == 0
    assert stx["v2_chase_valid"] is True
    assert cohr["v2_chase_valid"] is True


def test_one_hour_context_does_not_move_candidate_time():
    early_1h = mod.build_candidate(plan=plan(), confirmation=confirmation(bos1h_at="2026-08-19T15:46:00Z"))
    late_1h = mod.build_candidate(plan=plan(), confirmation=confirmation(bos1h_at="2026-08-19T19:00:00Z"))
    no_1h = mod.build_candidate(plan=plan(), confirmation=confirmation(bos1h_at=None))
    times = {x["structure"]["candidate_available_at"] for x in (early_1h, late_1h, no_1h)}
    assert len(times) == 1
    assert all(x["one_hour_context_blocking"] is False for x in (early_1h, late_1h, no_1h))


def test_future_bar_before_plan_never_fills_pending_order():
    bars = [bar("2026-08-19T15:55:00Z", 0.00468, 0.00470, 0.00466, 0.00469)]
    assert mod.first_touch_after_plan(
        bars,
        plan_at="2026-08-19T16:00:00Z",
        zone_low=0.004668,
        zone_high=0.004708,
    ) is None


def test_outcome_is_measurement_only_and_same_bar_ambiguity_is_explicit():
    bars = [bar("2026-08-19T16:05:00Z", 1.0, 1.05, 0.95, 1.01)]
    got = mod.replay_outcome(bars, fill_at="2026-08-19T16:05:00Z", fill_price=1.0, invalid_below=0.97, tp1=1.04)
    assert got["state"] == "AMBIGUOUS_SAME_BAR"
    assert got["selection_feedback_forbidden"] is True
    assert mod.SELECTION_USES_OUTCOME is False
