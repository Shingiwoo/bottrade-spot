from __future__ import annotations

from datetime import UTC, datetime

from screener_v33.spot_v4.capital_rotation_live_context_v1 import build_live_context


NOW = datetime(2026, 10, 6, 0, 0, tzinfo=UTC)


def test_live_context_reuses_upstream_sonar_without_downstream_feedback():
    sonar = {
        "model": "SPOT_V4_UNIFIED_ATTENTION_SONAR_V1",
        "evaluated_at": "2026-10-05T23:59:30Z",
        "rows": [
            {
                "symbol": "AAAUSDT",
                "evaluated_at": "2026-10-05T23:59:30Z",
                "evidence_flags": ["TAKER_BUY_DOMINANT"],
                "decay_flags": [],
                "features": {
                    "gainer_rank_delta_1h": 50,
                    "gainer_rank_delta_4h": 30,
                    "rs_1h_vs_btc_pct": 4.0,
                    "leader_memory": {"prior_top10_leader": False},
                },
            },
            {
                "symbol": "BBBUSDT",
                "evaluated_at": "2026-10-05T23:59:30Z",
                "evidence_flags": [],
                "decay_flags": ["MOVER_1H_DETERIORATION"],
                "features": {
                    "gainer_rank_delta_1h": 2,
                    "gainer_rank_delta_4h": 1,
                    "rs_1h_vs_btc_pct": -1.0,
                    "leader_memory": {"prior_top10_leader": True},
                },
            },
        ],
    }
    micro = {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "evaluated_at": "2026-10-05T23:59:40Z",
        "rows": [
            {
                "symbol": "AAAUSDT",
                "observed_at": "2026-10-05T23:59:40Z",
                "rank_delta_1m": 80,
                "volume_ratio_vs_prior_median": 3.0,
                "persistence_5m": {"persistent_up": True, "net_return_pct": 1.5},
            },
            {
                "symbol": "BBBUSDT",
                "observed_at": "2026-10-05T23:59:40Z",
                "rank_delta_1m": 3,
                "volume_ratio_vs_prior_median": 0.8,
                "persistence_5m": {"persistent_up": False, "net_return_pct": -0.5},
            },
        ],
    }
    precursor = {
        "model": "SPOT_V4_MAJOR_MOVER_PRECURSOR_V1",
        "evaluated_at": "2026-10-05T23:59:45Z",
        "rows": [
            {
                "symbol": "AAAUSDT",
                "evaluated_at": "2026-10-05T23:59:45Z",
                "state": "IGNITION_READY",
                "availability": {"base": "AVAILABLE"},
                "base": {"valid": True},
                "reservoir_flow": {
                    "oi_delta_1h_pct": 3.0,
                    "oi_delta_8h_pct": 8.0,
                    "oi_delta_24h_pct": 12.0,
                    "oi_since_base_pct": 20.0,
                },
                "immediate_flow": {"state": "ACTIVE", "volume_ratio": 2.0},
                "room": {"room_pct": 25.0, "blocked": False},
                "trigger": {"near": True, "very_near": False},
            },
            {
                "symbol": "BBBUSDT",
                "evaluated_at": "2026-10-05T23:59:45Z",
                "state": "NONE",
                "availability": {"base": "UNAVAILABLE"},
                "reservoir_flow": {},
                "immediate_flow": {"state": "NOT_CONFIRMED", "volume_ratio": 0.5},
                "room": {"room_pct": 2.0, "blocked": True},
                "trigger": {"near": False, "very_near": False},
            },
        ],
    }

    market_context = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.6.0",
        "contexts": [
            {
                "symbol": "AAAUSDT",
                "opportunity_id": "UO-AAA",
                "market_context_id": "MC-AAA",
                "observed_at": "2026-10-05T23:59:50Z",
                "market_data_as_of": "2026-10-05T23:59:50Z",
                "causal_boundary_verified": True,
                "relative_strength": {"coin_vs_btc_1h_pct_points": 4.0},
                "source_cutoffs": {
                    "coin_closed_bar_cutoff_at": "2026-10-05T23:59:49Z",
                    "btc_closed_bar_cutoff_at": "2026-10-05T23:59:49Z",
                },
            },
            {
                "symbol": "BBBUSDT",
                "opportunity_id": "UO-BBB",
                "market_context_id": "MC-BBB",
                "observed_at": "2026-10-05T23:59:50Z",
                "market_data_as_of": "2026-10-05T23:59:50Z",
                "causal_boundary_verified": True,
                "relative_strength": {"coin_vs_btc_1h_pct_points": -1.0},
                "source_cutoffs": {
                    "coin_closed_bar_cutoff_at": "2026-10-05T23:59:49Z",
                    "btc_closed_bar_cutoff_at": "2026-10-05T23:59:49Z",
                },
            },
        ],
    }
    result = build_live_context(
        unified_sonar=sonar,
        micro_sonar=micro,
        major_mover=precursor,
        unified_market_context=market_context,
        evaluated_at=NOW,
    )
    a = result["rows"]["AAAUSDT"]
    b = result["rows"]["BBBUSDT"]

    assert result["fast_qualification_used_for_scoring"] is False
    assert result["entry_decision_used_for_scoring"] is False
    assert a["rank_velocity_score"] > b["rank_velocity_score"]
    assert a["volume_acceleration_score"] > b["volume_acceleration_score"]
    assert a["live_rs_score"] > b["live_rs_score"]
    assert a["flow_present_factor"] == 1.0
    assert a["room_score"] is None
    assert result["room_adapter_used_for_scoring"] is False
    assert result["major_mover_room_used_for_scoring"] is False
    assert a["base_structure_score"] is None
    assert result["base_adapter_used_for_scoring"] is False
    assert result["major_mover_base_used_for_scoring"] is False
    assert a["trigger_accepted"] is None
    assert a["structure_trigger_score"] is None
    # Historical Top-10 alone is not enough to force SECOND_LEG.
    assert b["leader_history"] is False
    assert any(x["type"] == "RS_DETERIORATION" for x in b["penalties"])
    assert all(x["type"] != "INSIDE_MAJOR_SUPPLY" for x in b["penalties"])


def test_producer_timestamp_does_not_fake_per_symbol_freshness():
    precursor = {
        "model": "SPOT_V4_MAJOR_MOVER_PRECURSOR_V1",
        "evaluated_at": "2026-10-05T23:59:59Z",
        "rows": [{
            "symbol": "ONLYUSDT",
            "evaluated_at": "2026-10-05T23:59:59Z",
            "state": "NONE",
            "availability": {},
            "immediate_flow": {},
            "reservoir_flow": {},
            "room": {},
            "trigger": {},
        }],
    }
    result = build_live_context(
        unified_sonar={"model": "S", "rows": []},
        micro_sonar={"model": "M", "rows": []},
        major_mover=precursor,
        evaluated_at=NOW,
    )
    row = result["rows"]["ONLYUSDT"]
    assert row["age_seconds"] is None
