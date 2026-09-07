from __future__ import annotations

from screener_v33.spot_v4.causal_geometry_freezer_v11 import (
    V11_CELL_POLICY,
    _select_entry_support,
)
from screener_v33.spot_v4.entry_planner_shadow_v11 import (
    V11_ENTRY_TYPE_BY_CELL,
    build_entry_plan,
    entry_type_for_cell,
    planner_contract,
)


def _early():
    return {
        "detection_id": "DET-V11-1",
        "symbol": "TESTUSDT",
        "checkpoint_price": 10.0,
        "detection_executable_fill_price": 10.0,
        "detection_executable_fill_at": "2026-09-07T00:00:00Z",
        "first_discovered_at": "2026-09-06T23:55:00Z",
        "features_at_detection": {},
    }


def _geometry():
    return {
        "observed_at": "2026-09-07T00:01:00Z",
        "entry_reference": 9.8,
        "entry_reference_source": "V11_TEST_1H",
        "entry_condition": "FIRST_POST_PLAN_TOUCH_OF_FROZEN_LANE_SUPPORT",
        "execution_invalid": 9.4,
        "invalidation_source": "STRUCTURAL_SUPPORT",
        "targets": [
            {"price": 10.6, "source": "TEST_TARGET", "kind": "TARGET"},
            {"price": 11.2, "source": "TEST_TARGET", "kind": "TARGET"},
        ],
        "room_state": "PASS",
        "remaining_room_pct": 5.0,
    }


def test_v11_only_adds_four_previously_under_specified_cells():
    assert set(V11_ENTRY_TYPE_BY_CELL) == {
        "MEDIUM_MOMENTUM",
        "SWING_MOMENTUM",
        "MEDIUM_TREND_FOLLOWING",
        "SWING_TREND_FOLLOWING",
    }
    assert set(V11_CELL_POLICY) == set(V11_ENTRY_TYPE_BY_CELL)
    assert entry_type_for_cell("FAST_MOMENTUM") == "CURRENT_PRICE"


def test_v11_plan_uses_frozen_lane_geometry_and_remains_shadow_only():
    plan = build_entry_plan(
        early_registration=_early(),
        macro_registration={},
        matrix_cell="MEDIUM_TREND_FOLLOWING",
        decision_at="2026-09-07T00:02:00Z",
        causal_geometry=_geometry(),
    )
    assert plan["matrix_cell"] == "MEDIUM_TREND_FOLLOWING"
    assert plan["entry_type"] == "PENDING_PULLBACK"
    assert plan["entry_reference"] == 9.8
    assert plan["execution_invalid"] == 9.4
    assert plan["targets"][0]["price"] == 10.6
    assert plan["entry_plan_state"] == "WAITING_FOR_FILL"
    assert plan["execution_effect"] == "NONE"
    assert plan["live_order_change"] is False
    assert plan["selection_uses_outcome"] is False


def test_v11_fails_closed_without_lane_entry_reference():
    geometry = _geometry()
    geometry.pop("entry_reference")
    plan = build_entry_plan(
        early_registration=_early(),
        macro_registration={},
        matrix_cell="SWING_MOMENTUM",
        decision_at="2026-09-07T00:02:00Z",
        causal_geometry=geometry,
    )
    assert plan["entry_plan_state"] == "EVIDENCE_MISSING"
    assert "V11_LANE_ENTRY_REFERENCE_MISSING" in plan["evidence_missing"]


def test_momentum_prefers_accepted_role_reversal_in_lane():
    snr = {
        "by_timeframe": {
            "15m": {
                "zones": [
                    {
                        "state": "ACTIVE", "direction": "SUPPORT", "maturity_pass": True,
                        "bottom": 9.6, "top": 9.7, "strength_score": 20,
                        "timeframe": "15m", "role_reversal": False,
                    }
                ]
            },
            "1h": {
                "zones": [
                    {
                        "state": "ACTIVE", "direction": "SUPPORT", "maturity_pass": True,
                        "bottom": 9.2, "top": 9.4, "strength_score": 15,
                        "timeframe": "1h", "role_reversal": True, "accepted_retest": True,
                    }
                ]
            },
        }
    }
    support, reason = _select_entry_support(
        snr, price=10.0, policy=V11_CELL_POLICY["MEDIUM_MOMENTUM"]
    )
    assert support is not None
    assert support["timeframe"] == "1h"
    assert reason == "MATURE_ROLE_REVERSAL_ACCEPTED_RETEST"


def test_contract_removes_targeted_cells_from_under_specified_set():
    contract = planner_contract()
    under = set(contract["under_specified_entry_cells"])
    assert not under.intersection(V11_ENTRY_TYPE_BY_CELL)
    assert contract["baseline_v1_mutation"] is False
