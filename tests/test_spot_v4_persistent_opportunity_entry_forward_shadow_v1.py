from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

MODULE_PATH = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_persistent_opportunity_entry_forward_shadow_v1.py"
spec = importlib.util.spec_from_file_location("persistent_entry_forward_shadow_v1", MODULE_PATH)
mod = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)


def triple():
    return ["FAST_MOMENTUM", "MEDIUM_MOMENTUM", "MEDIUM_BREAKOUT"]


def test_triple_confluence_can_soften_room_but_not_structural_risk():
    got = mod.evaluate_execution(
        matched_cells=triple(),
        entry_price=100.0,
        structural_invalid=97.0,
        risk_cap_pct=4.0,
        geometry_evidence_missing=[
            "TARGET_RISK_OWNER_BLOCKED:NEAREST_RESISTANCE_ROOM_BELOW_MIN"
        ],
        room_state="BLOCKED",
        remaining_room_pct=0.5,
    )
    assert got["state"] == mod.HIGH_CONFIDENCE_ENTRY_CANDIDATE_SHADOW
    assert got["risk_pct"] == 3.0
    assert got["room_gate_role"] == "SOFT_CONTEXT_ONLY_FOR_THIS_FORWARD_SHADOW"
    assert got["ready_mutation"] is False
    assert got["paper_mutation"] is False
    assert got["live_order_change"] is False


def test_triple_confluence_still_hard_blocks_risk_above_existing_cap():
    got = mod.evaluate_execution(
        matched_cells=triple(),
        entry_price=100.0,
        structural_invalid=95.5,
        risk_cap_pct=4.0,
        geometry_evidence_missing=[
            "TARGET_RISK_OWNER_BLOCKED:NEAREST_RESISTANCE_ROOM_BELOW_MIN"
        ],
    )
    assert got["state"] == mod.HIGH_CONFIDENCE_RISK_BLOCKED
    assert got["risk_pct"] == 4.5


def test_unknown_geometry_failure_is_not_softened():
    got = mod.evaluate_execution(
        matched_cells=triple(),
        entry_price=100.0,
        structural_invalid=98.0,
        risk_cap_pct=4.0,
        geometry_evidence_missing=["ENTRY_SUPPORT_UNAVAILABLE"],
    )
    assert got["state"] == mod.HIGH_CONFIDENCE_GEOMETRY_BLOCKED
    assert got["unresolved_geometry_blockers"] == ["ENTRY_SUPPORT_UNAVAILABLE"]


def test_two_strong_cells_stay_armed_without_execution_candidate():
    got = mod.evaluate_execution(
        matched_cells=["FAST_MOMENTUM", "MEDIUM_MOMENTUM"],
        entry_price=100.0,
        structural_invalid=99.0,
        risk_cap_pct=4.0,
    )
    assert got["state"] == mod.ARMED_STRONG_CONFLUENCE
    assert got["high_confidence"] is False


def test_missing_structural_invalidation_waits_for_geometry():
    got = mod.evaluate_execution(
        matched_cells=triple(),
        entry_price=100.0,
        structural_invalid=None,
        risk_cap_pct=4.0,
    )
    assert got["state"] == mod.HIGH_CONFIDENCE_WAIT_GEOMETRY


def test_outcome_order_target_first_and_stop_first():
    target_first = mod.settle_outcome_rows(
        rows=[
            {"high": 102.0, "low": 99.0, "close_at": "2026-09-09T00:01:59Z"},
            {"high": 104.2, "low": 98.5, "close_at": "2026-09-09T00:02:59Z"},
        ],
        entry_price=100.0,
        structural_invalid=97.0,
        target4_price=104.0,
    )
    assert target_first["state"] == "TARGET4_FIRST"

    stop_first = mod.settle_outcome_rows(
        rows=[
            {"high": 101.0, "low": 96.9, "close_at": "2026-09-09T00:01:59Z"},
            {"high": 105.0, "low": 98.0, "close_at": "2026-09-09T00:02:59Z"},
        ],
        entry_price=100.0,
        structural_invalid=97.0,
        target4_price=104.0,
    )
    assert stop_first["state"] == "STOP_FIRST"


def test_same_one_minute_target_and_stop_is_ambiguous():
    got = mod.settle_outcome_rows(
        rows=[
            {"high": 104.5, "low": 96.5, "close_at": "2026-09-09T00:01:59Z"},
        ],
        entry_price=100.0,
        structural_invalid=97.0,
        target4_price=104.0,
    )
    assert got["state"] == "AMBIGUOUS_TARGET_STOP_SAME_1M"


def test_market_fact_builder_supports_persistent_rescan_without_outcome_fields():
    class Frame(dict):
        pass

    # Minimal list-like column wrapper compatible with _frame_values.
    class Col(list):
        def tolist(self):
            return list(self)

    def frame(closes, highs=None, lows=None, volumes=None):
        highs = highs or [x * 1.001 for x in closes]
        lows = lows or [x * 0.999 for x in closes]
        volumes = volumes or [100.0] * len(closes)
        return Frame(
            close=Col(closes),
            high=Col(highs),
            low=Col(lows),
            volume=Col(volumes),
        )

    c5 = [100 + i * 0.2 for i in range(20)]
    c15 = [100 + i * 0.5 for i in range(20)]
    c1h = [100.0, 101.0, 105.0]
    c4h = [100.0, 102.0, 108.0]
    b1h = [100.0, 100.2, 100.4]
    b4h = [100.0, 100.5, 101.0]
    got = mod.build_market_facts(
        symbol="ABCUSDT",
        frames={
            "5m": frame(c5),
            "15m": frame(c15),
            "1h": frame(c1h),
            "4h": frame(c4h),
        },
        btc_frames={"1h": frame(b1h), "4h": frame(b4h)},
        observed_at="2026-09-09T00:00:00Z",
    )
    assert got["closed_candle_only"] is True
    assert got["facts"]["rs_1h_vs_btc_pp"] > 0
    assert "mfe_pct" not in got
    assert "mae_pct" not in got
    assert mod.SELECTION_USES_OUTCOME is False
