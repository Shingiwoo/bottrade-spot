from screener_v33.spot_v4.major_mover_precursor_v1 import (
    build_snapshot,
    classify_major_mover_precursor,
)


def test_missing_derivatives_and_catalyst_fail_open_for_normal_mover_path():
    row = classify_major_mover_precursor(
        symbol="NORMALUSDT",
        sonar_row={
            "sonar_state": "BUILDING",
            "evidence_flags": ["MICRO_RANK_ACCEL_1M"],
            "features": {"rs_1h_vs_btc_pct": 0.5},
        },
        micro_row={
            "micro_state": "BUILDING",
            "evidence_flags": ["RANK_ACCELERATION_1M"],
        },
    )
    assert row["availability"]["derivatives"] == "UNAVAILABLE"
    assert row["availability"]["catalyst"] == "UNAVAILABLE"
    contract = row["non_blocking_contract"]
    assert contract["major_mover_required_for_normal_ready"] is False
    assert contract["normal_10_20_30pct_path_preserved"] is True
    assert row["changes_admission"] is False
    assert row["changes_score"] is False
    assert row["ready_mutation"] is False


def test_one_style_reservoir_and_positioning_can_arm_before_ignition():
    row = classify_major_mover_precursor(
        symbol="ONEUSDT",
        sonar_row={
            "sonar_state": "ARMED",
            "evidence_flags": [
                "HYPER_ARMED",
                "RS_1H_STRONG",
                "MICRO_RANK_ACCEL_1M",
            ],
            "features": {"rs_1h_vs_btc_pct": 2.0},
        },
        micro_row={
            "micro_state": "EARLY_ARMED",
            "evidence_flags": [
                "RANK_ACCELERATION_1M",
                "RELATIVE_VOLUME_GTE_2X",
                "PERSISTENCE_UP_5M",
            ],
            "volume_ratio_vs_prior_median": 3.0,
        },
        context_row={
            "early_spot_expansion_state": "HYPER_ARMED",
            "derivatives": {
                "oi_delta_24h_pct": 80.0,
                "funding_rate_pct": -0.03,
                "global_short_pct": 60.0,
            },
            "trigger": {"trigger_distance_pct": 2.0},
            "room": {"room_pct": 25.0},
        },
    )
    assert row["state"] == "HYPER_ARMED"
    assert row["reservoir_flow"]["state"] == "ACTIVE"
    assert row["positioning"]["state"] == "ASYMMETRIC"
    assert "RESERVOIR_FLOW" in row["feature_families"]


def test_qnt_style_breakout_can_be_ignition_active_with_optional_catalyst():
    row = classify_major_mover_precursor(
        symbol="QNTUSDT",
        sonar_row={
            "sonar_state": "IGNITION",
            "evidence_flags": [
                "BREAKOUT_HOLD",
                "RS_1H_STRONG",
                "VOLUME_ACCELERATION",
                "TAKER_BUY_DOMINANT",
            ],
            "features": {"rs_1h_vs_btc_pct": 4.0},
        },
        micro_row={
            "micro_state": "EARLY_ARMED",
            "evidence_flags": ["PERSISTENCE_UP_5M"],
            "volume_ratio_vs_prior_median": 2.5,
        },
        context_row={
            "derivatives": {"oi_delta_24h_pct": 120.0},
            "catalyst": {"fresh": True, "type": "TOKENISATION"},
            "room": {"room_pct": 30.0},
            "breakout_accepted": True,
            "immediate_flow_pass": True,
        },
    )
    assert row["state"] == "IGNITION_ACTIVE"
    assert row["catalyst"]["present"] is True
    assert row["decision_authority"] == "NONE"
    assert row["execution_effect"] == "NONE"


def test_snapshot_keeps_none_rows_instead_of_filtering_normal_candidates():
    snapshot = build_snapshot(
        {
            "model": "SONAR",
            "rows": [
                {"symbol": "NORMALUSDT", "sonar_state": "WATCH"},
                {
                    "symbol": "LSKUSDT",
                    "sonar_state": "ARMED",
                    "evidence_flags": ["EARLY_HYPER_WATCH", "RS_1H_STRONG"],
                    "features": {"rs_1h_vs_btc_pct": 2.0},
                },
            ],
        },
        {
            "model": "MICRO",
            "rows": [
                {"symbol": "NORMALUSDT", "micro_state": "MICRO_WATCH"},
                {
                    "symbol": "LSKUSDT",
                    "micro_state": "EARLY_ARMED",
                    "evidence_flags": ["RELATIVE_VOLUME_GTE_2X"],
                },
            ],
        },
    )
    assert snapshot["counts"]["total"] == 2
    rows = {row["symbol"]: row for row in snapshot["rows"]}
    assert rows["NORMALUSDT"]["state"] == "NONE"
    assert snapshot["non_blocking_contract"]["normal_10_20_30pct_path_preserved"] is True
