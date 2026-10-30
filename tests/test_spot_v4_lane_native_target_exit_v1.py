from __future__ import annotations

from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.lane_native_target_exit_v1 import (
    build_lane_native_target_exit_registry,
)


NOW = datetime(2026, 10, 6, 16, 20, tzinfo=UTC)


def _s7(*, lane="MEDIUM", compatible=True):
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": lane,
        "compatibility_status": (
            "LANE_REGIME_ROOM_COMPATIBLE" if compatible else "WAIT_REGIME"
        ),
        "compatible": compatible,
    }


def _s7_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_LANE_REGIME_REMAINING_MOVE_V1",
        "schema_version": "1.0.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _s7()],
    }


def _phase7(
    *,
    lane="MEDIUM",
    exit_policy="FULL_TP1_V1",
    allocations=None,
):
    if allocations is None:
        allocations = [{"target_level": 1, "fraction": 1.0}]
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "symbol": "TESTUSDT",
        "side": "LONG",
        "lane": lane,
        "target_exit_complete": True,
        "target_exit_status": "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE",
        "target_plan": {
            "entry_reference": 100.0,
            "tick_size": 0.01,
            "targets": [
                {
                    "level": 1,
                    "price": 104.0,
                    "return_pct": 4.0,
                    "rr": 2.0,
                    "source": "MAX_4PCT_OR_2R_THEN_TICK_CEIL",
                },
                # These are the Phase-7 synthetic extensions S8 must ignore.
                {
                    "level": 2,
                    "price": 108.2,
                    "return_pct": 8.2,
                    "rr": 4.1,
                    "source": "DEFAULT_LANE_LADDER_MAX_PREV_PLUS_4PCT_OR_3R_THEN_TICK_CEIL",
                },
                {
                    "level": 3,
                    "price": 112.55,
                    "return_pct": 12.55,
                    "rr": 6.275,
                    "source": "DEFAULT_LANE_LADDER_MAX_PREV_PLUS_4PCT_OR_4R_THEN_TICK_CEIL",
                },
            ],
        },
        "exit_plan": {
            "exit_policy_id": exit_policy,
            "allocations": allocations,
            "allocation_sum": 1.0,
            "runner_allowed": False,
        },
    }


def _phase7_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1",
        "schema_version": "1.3.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _phase7()],
    }


def _snap(*, resistance=None, high=None, tf="4h"):
    return {
        "timeframe": tf,
        "status": "PASS",
        "available": True,
        "causal_boundary_verified": True,
        "structure": {
            "latest_high": (
                {
                    "price": high,
                    "kind": "HIGH",
                    "confirmed_at": (NOW - timedelta(hours=1)).isoformat(),
                }
                if high is not None
                else None
            ),
        },
        "support_demand": {
            "nearest_resistance": (
                {
                    "bottom": resistance,
                    "top": resistance * 1.01,
                    "timeframe": tf,
                    "known_at": (NOW - timedelta(hours=1)).isoformat(),
                }
                if resistance is not None
                else None
            ),
            "causal_boundary_verified": True,
        },
    }


def _evidence(
    *,
    lane="MEDIUM",
    h4=(110.0, 118.0),
    d1=(130.0, 150.0),
    w1=None,
):
    frames = {
        "1h": _snap(resistance=107.0, high=109.0, tf="1h"),
        "4h": _snap(resistance=h4[0], high=h4[1], tf="4h"),
        "1d": _snap(resistance=d1[0], high=d1[1], tf="1d"),
    }
    if w1 is not None:
        frames["1w"] = _snap(resistance=w1[0], high=w1[1], tf="1w")
    return {
        "opportunity_id": "UO-1",
        "generation_id": "UG-1",
        "market_context_id": "MC-1",
        "symbol": "TESTUSDT",
        "lane": lane,
        "native_htf_structure": {
            "status": "PASS",
            "complete": True,
            "causal_boundary_verified": True,
            "timeframes": frames,
        },
    }


def _evidence_state(row=None, *, at=NOW):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
        "schema_version": "1.5.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row or _evidence()],
    }


def _build(*, s7=None, phase7=None, evidence=None, at=NOW):
    return build_lane_native_target_exit_registry(
        s7_state=_s7_state(s7, at=at),
        phase7_target_exit_state=_phase7_state(phase7, at=at),
        qualification_evidence_state=_evidence_state(evidence, at=at),
        evaluated_at=at + timedelta(seconds=5),
    )


def test_medium_builds_three_to_five_targets_from_4h_d1_structure():
    row = _build()["contexts"][0]
    ladder = row["target_ladder"]

    assert row["target_exit_status"] == "LANE_NATIVE_TARGET_EXIT_READY"
    assert row["target_exit_ready"] is True
    assert ladder["target_count"] == 5
    assert ladder["lane_native_depth_ready"] is True
    assert [x["price"] for x in ladder["targets"]] == [
        104.0,
        110.0,
        118.0,
        130.0,
        150.0,
    ]
    assert [x["timeframe"] for x in ladder["targets"][1:]] == [
        "4h",
        "4h",
        "1d",
        "1d",
    ]
    assert all(x["lane_native"] is True for x in ladder["targets"][1:])


def test_phase7_synthetic_extensions_are_never_promoted_into_s8_ladder():
    row = _build()["contexts"][0]
    ladder = row["target_ladder"]
    prices = [x["price"] for x in ladder["targets"]]
    sources = [x["source"] for x in ladder["targets"]]

    assert 108.2 not in prices
    assert 112.55 not in prices
    assert not any("DEFAULT_LANE_LADDER" in str(source) for source in sources)
    assert ladder["synthetic_extension_used"] is False
    assert ladder["provenance"]["synthetic_phase7_extensions_used"] is False


def test_many_targets_do_not_change_full_tp1_exit_allocation():
    row = _build()["contexts"][0]
    exit_semantics = row["exit_semantics"]

    assert row["target_ladder"]["target_count"] == 5
    assert exit_semantics["canonical_exit_policy_id"] == "FULL_TP1_V1"
    assert exit_semantics["canonical_allocations"] == [
        {"target_level": 1, "fraction": 1.0}
    ]
    assert exit_semantics["tp1_action"] == "FULL_EXIT_AT_TP1"
    assert exit_semantics["profile_specific_tp1_only_preserved"] is True
    assert exit_semantics["runner_management"]["active"] is False
    assert exit_semantics["target_count_does_not_change_exit_allocation"] is True


def test_medium_partial_exit_uses_1h_runner_management_without_auto_promotion():
    phase7 = _phase7(
        exit_policy="PARTIAL_NO_RUNNER_V1",
        allocations=[
            {"target_level": 1, "fraction": 0.60},
            {"target_level": 2, "fraction": 0.40},
        ],
    )
    row = _build(phase7=phase7)["contexts"][0]
    exit_semantics = row["exit_semantics"]

    assert exit_semantics["tp1_action"] == "PARTIAL_EXIT_AT_TP1"
    assert exit_semantics["residual_after_tp1_fraction"] == 0.40
    assert exit_semantics["runner_management"]["active"] is True
    assert exit_semantics["runner_management"]["management_timeframes"] == ["1h"]
    assert exit_semantics["advanced_runner_auto_promotion"] is False


def test_swing_prefers_d1_w1_and_uses_4h_only_as_explicit_fallback():
    s7 = _s7(lane="SWING")
    phase7 = _phase7(lane="SWING")
    evidence = _evidence(
        lane="SWING",
        h4=(110.0, 118.0),
        d1=(132.0, 155.0),
        w1=None,
    )
    row = _build(s7=s7, phase7=phase7, evidence=evidence)["contexts"][0]
    ladder = row["target_ladder"]

    assert ladder["preferred_depth_min"] == 4
    assert ladder["preferred_depth_max"] == 10
    assert ladder["capacity"] == 10
    assert ladder["fallback_used"] is True
    assert ladder["provenance"]["preferred_target_timeframes"] == ["1d", "1w"]
    assert ladder["provenance"]["fallback_target_timeframes"] == ["4h"]
    assert ladder["provenance"]["w1_status"] == "UNAVAILABLE_NOT_PRODUCED_OR_NOT_CAUSAL"
    assert ladder["provenance"]["w1_target_invented"] is False
    assert "W1_TARGET_SOURCE_UNAVAILABLE_NOT_INVENTED" in row["reason_codes"]


def test_swing_with_w1_uses_real_w1_levels_and_never_synthetic_fill():
    s7 = _s7(lane="SWING")
    phase7 = _phase7(lane="SWING")
    evidence = _evidence(
        lane="SWING",
        h4=(110.0, 118.0),
        d1=(135.0, 160.0),
        w1=(210.0, 260.0),
    )
    row = _build(s7=s7, phase7=phase7, evidence=evidence)["contexts"][0]
    ladder = row["target_ladder"]

    assert ladder["provenance"]["w1_status"] == "AVAILABLE"
    assert any(x["timeframe"] == "1w" for x in ladder["targets"])
    assert ladder["target_count"] <= 10
    assert ladder["synthetic_extension_used"] is False


def test_missing_htf_structure_keeps_tp1_only_instead_of_manufacturing_targets():
    evidence = _evidence(h4=(102.0, 103.0), d1=(102.5, 103.5))
    row = _build(evidence=evidence)["contexts"][0]
    ladder = row["target_ladder"]

    assert row["target_exit_ready"] is True
    assert ladder["target_count"] == 1
    assert ladder["depth_status"] == "TP1_ONLY_NO_HTF_MILESTONE"
    assert ladder["lane_native_depth_ready"] is False
    assert ladder["synthetic_extension_used"] is False
    assert "PARTIAL_TARGET_DEPTH_PRESERVED_NO_SYNTHETIC_FILL" in row["reason_codes"]


def test_target_percentages_are_computed_from_actual_entry_reference():
    row = _build()["contexts"][0]
    targets = row["target_ladder"]["targets"]

    assert targets[0]["return_pct"] == 4.0
    assert targets[1]["return_pct"] == 10.0
    assert targets[-1]["return_pct"] == 50.0


def test_swing_partial_exit_runner_management_uses_4h_then_1h():
    s7 = _s7(lane="SWING")
    phase7 = _phase7(
        lane="SWING",
        exit_policy="STANDARD_60_20_20_REFERENCE_V1",
        allocations=[
            {"target_level": 1, "fraction": 0.60},
            {"target_level": 2, "fraction": 0.20},
            {"target_level": 3, "fraction": 0.20},
        ],
    )
    evidence = _evidence(lane="SWING")
    row = _build(s7=s7, phase7=phase7, evidence=evidence)["contexts"][0]

    assert row["exit_semantics"]["runner_management"]["active"] is True
    assert row["exit_semantics"]["runner_management"]["management_timeframes"] == [
        "4h",
        "1h",
    ]


def test_p5b_standard_policy_exposes_explicit_20_percent_runner_after_tp2():
    phase7 = _phase7(
        exit_policy="STANDARD_60_20_20_REFERENCE_V1",
        allocations=[
            {"target_level": 1, "fraction": 0.60},
            {"target_level": 2, "fraction": 0.20},
        ],
    )
    phase7["exit_plan"].update({
        "runner_allowed": True,
        "runner_fraction": 0.20,
        "runner_activation_after_target_level": 2,
        "runner_exit_policy_id": "STRUCTURAL_INVALIDATION_ONLY_V1",
    })
    row = _build(phase7=phase7)["contexts"][0]
    semantics = row["exit_semantics"]
    assert semantics["tp1_fraction"] == 0.60
    assert semantics["later_target_fraction"] == 0.20
    assert semantics["runner_fraction"] == 0.20
    assert semantics["residual_after_tp1_fraction"] == 0.40
    assert semantics["runner_management"]["active"] is True
    assert semantics["runner_management"]["fraction"] == 0.20
    assert semantics["runner_management"]["activation_after_target_level"] == 2
    assert semantics["runner_management"]["exit_policy_id"] == "STRUCTURAL_INVALIDATION_ONLY_V1"
    assert semantics["runner_management"]["management_timeframes"] == ["1h"]


def test_s7_incompatible_waits_before_target_exit_semantics():
    row = _build(s7=_s7(compatible=False))["contexts"][0]
    assert row["target_exit_ready"] is False
    assert row["target_exit_status"] == "WAIT_S7_COMPATIBILITY"
    assert row["target_ladder"] is None


def test_exact_market_context_identity_is_required_for_htf_evidence():
    evidence = _evidence()
    evidence["market_context_id"] = "MC-OLD"
    row = _build(evidence=evidence)["contexts"][0]

    assert row["target_exit_ready"] is False
    assert row["target_exit_status"] == "WAIT_HTF_TARGET_EVIDENCE"


def test_registry_contract_separates_target_ladder_from_exit_ladder():
    state = _build()
    assert state["target_contract"]["target_count_defines_lane"] is False
    assert state["target_contract"]["synthetic_phase7_extension_promotion"] is False
    assert state["exit_contract"]["target_ladder_equals_exit_ladder"] is False
    assert state["exit_contract"]["target_count_can_change_exit_allocation"] is False
    assert state["exit_contract"]["full_tp1_baseline_preserved"] is True
    assert state["ready_mutation"] is False
    assert state["paper_mutation"] is False
    assert state["live_order_change"] is False
