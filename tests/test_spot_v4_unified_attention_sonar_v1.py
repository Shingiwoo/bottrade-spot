from copy import deepcopy
from datetime import datetime, timedelta, timezone

from screener_v33.spot_v4.unified_attention_sonar_v1 import (
    build_snapshot,
    extract_evidence,
    extract_fresh_rotation_market_prices,
    summarize_legacy_monitoring,
    summarize_mover_registrations,
    update_forward_tracker,
    update_forward_tracker_v2,
)


NOW = datetime(2026, 9, 26, 1, 0, tzinfo=timezone.utc)


def opportunity(*, armed=False, rank_delta=0, rank=50, state="GAINER_OUTSIDE_TOP_N", price=1.0):
    early_state = "HYPER_ARMED" if armed else None
    reasons = ["VOLUME_ACCELERATION", "TAKER_BUY_DOMINANT"]
    payload = {
        "change_1h_pct": 1.2,
        "change_4h_pct": 2.0,
        "change_24h_pct": 5.0,
        "gainer_rank_1h": rank,
        "gainer_rank_delta_1h": rank_delta,
        "gainer_rank_delta_4h": 12,
        "gainer_state_1h": state,
        "window_alignment": "UP_1H_4H_24H",
        "reasons": reasons,
        "early_spot_expansion_state": early_state,
        "early_spot_expansion_evidence": {
            "rs_1h_vs_btc_pct": 2.1,
            "breakout_volume_ratio": 4.0,
            "post_breakout_volume_ratio": 2.5,
            "hold_candles_15m": 2 if armed else 0,
        } if armed else None,
    }
    return {
        "opportunity_id": "UO-1",
        "symbol": "ONEUSDT",
        "episode_index": 1,
        "source_count": 1,
        "source_class": "FRESH_ROTATION_ONLY",
        "sources": ["FRESH_ROTATION"],
        "identity_event": "OPPORTUNITY_CONTINUED",
        "fresh_rotation_rank_delta": 0,
        "pure_bs_rank_delta": None,
        "early_spot_expansion_state": early_state,
        "source_provenance": [{
            "source": "FRESH_ROTATION",
            "price": price,
            "payload": payload,
        }],
    }


def test_extracts_rank_and_flow_evidence():
    e = extract_evidence(opportunity(rank_delta=25, rank=9, state="NEW_GAINER"))
    assert "EARLY_RANK_ACCELERATION" in e["evidence_flags"]
    assert "GAINER_RANK_ACCEL_1H" in e["evidence_flags"]
    assert "VOLUME_ACCELERATION" in e["evidence_flags"]
    assert "TAKER_BUY_DOMINANT" in e["evidence_flags"]
    assert e["attention_score"] > 0


def test_activation_freezes_existing_evidence_and_refresh_does_not_increment():
    payload = {"model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "opportunities": [opportunity()]}
    snap1, state1, events1, pulses1 = build_snapshot(payload, now=NOW)
    assert events1 == []
    assert snap1["rows"][0]["attention_trigger_count"] == 0

    snap2, state2, events2, pulses2 = build_snapshot(payload, prior_state=state1, now=NOW)
    assert events2 == []
    assert snap2["rows"][0]["attention_trigger_count"] == 0
    assert state2["episodes"]["UO-1"]["appearance_cycles"] == 2


def test_false_to_true_transition_adds_trigger_only_once():
    base = {"model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "opportunities": [opportunity()]}
    _, state1, _, _ = build_snapshot(base, now=NOW)

    changed = deepcopy(base)
    changed["opportunities"] = [opportunity(armed=True, rank_delta=25, rank=9, state="NEW_GAINER")]
    snap2, state2, events2, pulses2 = build_snapshot(changed, prior_state=state1, now=NOW)
    assert events2
    assert "HYPER_ARMED" in {e["trigger_key"] for e in events2}
    count = snap2["rows"][0]["attention_trigger_count"]

    snap3, _, events3, pulses3 = build_snapshot(changed, prior_state=state2, now=NOW)
    assert events3 == []
    assert snap3["rows"][0]["attention_trigger_count"] == count


def test_legacy_monitoring_is_explicitly_noncanonical():
    summary = summarize_legacy_monitoring([
        {"event": "V4_STAGE_CHANGE", "symbol": "ONEUSDT", "state": "V4_WATCH"},
        {"event": "V4_STAGE_CHANGE", "symbol": "ONEUSDT", "state": "V4_ARMED"},
        {"event": "V4_STAGE_CHANGE", "symbol": "ONEUSDT", "state": "V4_SHADOW_READY"},
    ])
    assert summary["source_class"] == "LEGACY_EVIDENCE_ONLY"
    assert summary["top_recurrence"][0]["monitoring_events"] == 2
    assert "10PCT_20PCT" in summary["limitation"]


def test_mover_registration_outcome_summary():
    payload = {
        "model": "SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1",
        "registrations": {
            "A": {
                "category_tags": ["EARLY_RANK_ACCELERATION"],
                "outcome": {
                    "decisive": True,
                    "outcome": "TP1_FIRST",
                    "mfe_pct": 8.5,
                    "mae_pct": -1.0,
                    "time_to_tp1_min": 10,
                },
            },
            "B": {
                "category_tags": ["EARLY_RANK_ACCELERATION"],
                "outcome": {
                    "decisive": True,
                    "outcome": "INVALID_FIRST",
                    "mfe_pct": 1.0,
                    "mae_pct": -3.0,
                },
            },
        },
    }
    out = summarize_mover_registrations(payload)
    row = out["category_summary"]["EARLY_RANK_ACCELERATION"]
    assert row["sample_count"] == 2
    assert row["decisive_count"] == 2
    assert row["tp1_rate_decisive_pct"] == 50.0


def test_unified_bs_scheduler_sidecar_is_fail_open_and_lightweight():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    text = (root / "scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text(encoding="utf-8")
    assert "def _run_unified_attention_sonar_sidecar" in text
    assert "UNIFIED_ATTENTION_SONAR_SIDECAR=" in text

    section = text.split(
        "def _run_unified_attention_sonar_sidecar", 1
    )[1].split(
        "def _run_market_pressure_resilience_evidence_sidecar", 1
    )[0]
    assert '"status": "FAIL_OPEN"' in section
    assert '"decision_authority": "NONE"' in section
    assert "--legacy-events" not in section
    assert "paper/events.jsonl" in section  # comment documents the deliberate omission
    assert "--fresh-rotation-latest" in section
    assert "fresh_rotation_top10_latest.json" in section
    assert "timeout=timeout_seconds" in section
    assert "timeout_seconds = 45" in section


def test_pulse_is_separate_from_raw_evidence_and_deduplicated():
    base = {"model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "opportunities": [opportunity()]}
    _, state1, _, pulses1 = build_snapshot(base, now=NOW)
    assert pulses1 == []

    changed = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [opportunity(armed=True, rank_delta=25, rank=9, state="NEW_GAINER")],
    }
    snap2, state2, raw2, pulses2 = build_snapshot(changed, prior_state=state1, now=NOW)
    assert raw2
    assert len(pulses2) == 1
    assert snap2["rows"][0]["sonar_pulse_count"] == 1
    assert snap2["rows"][0]["sonar_pulse_label"] == "x1"

    snap3, _, raw3, pulses3 = build_snapshot(changed, prior_state=state2, now=NOW)
    assert raw3 == []
    assert pulses3 == []
    assert snap3["rows"][0]["sonar_pulse_count"] == 1


def test_v1_state_migration_freezes_existing_qualified_state_without_fake_pulse():
    base = {"model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "opportunities": [opportunity()]}
    _, state1, _, _ = build_snapshot(base, now=NOW)
    legacy = deepcopy(state1)
    legacy.pop("pulse_tracking_activated_at", None)
    for memory in legacy["episodes"].values():
        memory.pop("pulse_active_last_cycle", None)
        memory.pop("sonar_pulse_count", None)

    qualified = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [opportunity(armed=True, rank_delta=25, rank=9, state="NEW_GAINER")],
    }
    snap, state2, raw, pulses = build_snapshot(qualified, prior_state=legacy, now=NOW)
    assert raw
    assert pulses == []
    assert snap["counts"]["new_pulse_events"] == 0
    assert state2["pulse_tracking_activated_at"]


def test_forward_tracker_anchors_pulse_and_measures_5_10_20_without_market_fetch():
    base = {"model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "opportunities": [opportunity()]}
    _, state1, _, _ = build_snapshot(base, now=NOW)
    qualified = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [opportunity(armed=True, rank_delta=25, rank=9, state="NEW_GAINER", price=1.0)],
    }
    snap2, state2, _, pulses2 = build_snapshot(qualified, prior_state=state1, now=NOW)
    forward2, forward_state2 = update_forward_tracker(
        snap2, pulses2, market_prices={"ONEUSDT": 1.0}
    )
    assert forward2["counts"]["registrations"] == 1
    assert forward2["policy"]["new_binance_request"] is False

    later = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [opportunity(armed=True, rank_delta=25, rank=9, state="NEW_GAINER", price=1.21)],
    }
    snap3, _, _, pulses3 = build_snapshot(later, prior_state=state2, now=NOW)
    forward3, _ = update_forward_tracker(
        snap3,
        pulses3,
        prior_state=forward_state2,
        market_prices={"ONEUSDT": 1.21},
    )
    row = forward3["rows"][0]
    assert row["max_return_pct"] >= 20.0
    assert row["first_5pct_at"] is not None
    assert row["first_10pct_at"] is not None
    assert row["first_20pct_at"] is not None


def test_forward_tracker_captures_time_to_thresholds_and_horizon_milestones():
    base = {"model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "opportunities": [opportunity()]}
    _, state1, _, _ = build_snapshot(base, now=NOW)
    qualified = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [
            opportunity(
                armed=True,
                rank_delta=25,
                rank=9,
                state="NEW_GAINER",
                price=1.0,
            )
        ],
    }
    snap2, state2, _, pulses2 = build_snapshot(qualified, prior_state=state1, now=NOW)
    _, forward_state2 = update_forward_tracker(
        snap2, pulses2, market_prices={"ONEUSDT": 1.0}
    )

    later_16 = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [
            opportunity(
                armed=True,
                rank_delta=25,
                rank=9,
                state="NEW_GAINER",
                price=1.21,
            )
        ],
    }
    snap3, state3, _, pulses3 = build_snapshot(
        later_16,
        prior_state=state2,
        now=NOW + timedelta(minutes=16),
    )
    forward3, forward_state3 = update_forward_tracker(
        snap3,
        pulses3,
        prior_state=forward_state2,
        market_prices={"ONEUSDT": 1.21},
    )
    row3 = forward3["rows"][0]
    assert row3["time_to_5pct_min"] == 16.0
    assert row3["time_to_10pct_min"] == 16.0
    assert row3["time_to_20pct_min"] == 16.0
    assert row3["milestones"]["15m"]["captured_age_min"] == 16.0
    assert row3["milestones"]["15m"]["late_by_min"] == 1.0
    assert forward3["milestone_counts"]["15m"] == 1
    assert forward3["milestone_counts"]["30m"] == 0

    later_31 = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities": [
            opportunity(
                armed=True,
                rank_delta=25,
                rank=9,
                state="NEW_GAINER",
                price=0.95,
            )
        ],
    }
    snap4, _, _, pulses4 = build_snapshot(
        later_31,
        prior_state=state3,
        now=NOW + timedelta(minutes=31),
    )
    forward4, _ = update_forward_tracker(
        snap4,
        pulses4,
        prior_state=forward_state3,
        market_prices={"ONEUSDT": 0.95},
    )
    row4 = forward4["rows"][0]
    assert row4["milestones"]["15m"]["return_pct"] >= 20.0
    assert row4["milestones"]["30m"]["captured_age_min"] == 31.0
    assert row4["milestones"]["30m"]["mfe_pct"] >= 20.0
    assert row4["milestones"]["30m"]["mae_pct"] <= -5.0
    assert forward4["milestone_counts"]["30m"] == 1


def test_extract_fresh_rotation_market_prices_uses_rank_index_only():
    payload = {
        "metadata": {"captured_at_utc": "2026-09-26T03:50:00+00:00"},
        "candidates": [{"symbol": "ONEUSDT", "price": 1.0}],
        "market_movers": {
            "captured_at_utc": "2026-09-26T03:50:11+00:00",
            "rank_index": {
                "ONEUSDT": {"symbol": "ONEUSDT", "price": 1.05},
                "BAD": {"symbol": "BAD", "price": None},
            },
        },
    }
    prices, observed_at = extract_fresh_rotation_market_prices(payload)
    assert prices == {"ONEUSDT": 1.05}
    assert observed_at == "2026-09-26T03:50:11+00:00"


def test_pure_bs_only_candidate_receives_market_mover_rank_evidence_source_agnostically():
    pure_bs = {
        "opportunity_id": "UO-RARE",
        "symbol": "RAREUSDT",
        "episode_index": 1,
        "source_count": 1,
        "source_class": "PURE_BS_ONLY",
        "sources": ["PURE_BS"],
        "identity_event": "OPPORTUNITY_CONTINUED",
        "fresh_rotation_rank_delta": None,
        "pure_bs_rank_delta": 1,
        "source_provenance": [
            {
                "source": "PURE_BS",
                "price": 0.10,
                "payload": {
                    "reasons": [
                        "VOLUME_ACCELERATION",
                        "TAKER_BUY_DOMINANT",
                    ],
                },
            }
        ],
    }
    fresh_rotation_market = {
        "market_movers": {
            "rank_index": {
                "RAREUSDT": {
                    "change_1h_pct": 4.0,
                    "change_4h_pct": 7.0,
                    "change_24h_pct": 18.0,
                    "gainer_rank_1h": 7,
                    "gainer_rank_delta_1h": 18,
                    "gainer_rank_delta_4h": 12,
                    "gainer_state_1h": "GAINER_ACCELERATING",
                    "window_alignment": "UP_1H_4H_24H",
                }
            }
        }
    }

    snap, _, _, _ = build_snapshot(
        {
            "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
            "opportunities": [pure_bs],
        },
        market_mover_payload=fresh_rotation_market,
        now=NOW,
    )
    row = snap["rows"][0]
    flags = set(row["evidence_flags"])
    assert "GAINER_RANK_ACCEL_1H" in flags
    assert "GAINER_RANK_ACCEL_4H" in flags
    assert "EARLY_RANK_ACCELERATION" in flags
    assert "VOLUME_ACCELERATION" in flags
    assert "TAKER_BUY_DOMINANT" in flags
    assert row["attention_score"] >= 30
    assert row["features"]["market_mover_observed"] is True
    assert row["features"]["market_mover_source_agnostic"] is True
    assert row["decision_authority"] == "NONE"
    assert row["changes_admission"] is False


def _micro_payload(*, state="EARLY_ARMED", flags=None):
    return {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "rows": [{
            "symbol": "ONEUSDT",
            "micro_state": state,
            "rank_1m": 4,
            "rank_delta_1m": 25,
            "volume_ratio_vs_prior_median": 3.0,
            "persistence_5m": {"persistent_up": True},
            "evidence_flags": flags or [
                "RANK_ACCELERATION_1M",
                "RELATIVE_VOLUME_GTE_2X",
                "PERSISTENCE_UP_5M",
            ],
        }],
    }


def _mover_payload(**overrides):
    row = {
        "change_1h_pct": 2.0,
        "change_4h_pct": 4.0,
        "change_24h_pct": 8.0,
        "gainer_rank_1h": 8,
        "gainer_rank_delta_1h": 15,
        "gainer_rank_delta_4h": 4,
        "gainer_state_1h": "GAINER_ACCELERATING",
        "loser_state_1h": "LOSER_OUTSIDE_TOP_N",
        "window_alignment": "UP_1H_4H_24H",
        "leader_memory": {
            "prior_top10_leader": False,
            "fresh_acceleration_context": True,
            "reacceleration_context": False,
        },
    }
    row.update(overrides)
    return {"market_movers": {"rank_index": {"ONEUSDT": row}}}


def test_micro_sonar_can_create_active_pulse_without_changing_authority():
    base = {"model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1", "opportunities": [opportunity()]}
    _, state1, _, _ = build_snapshot(base, now=NOW)

    snap2, state2, _, pulses2 = build_snapshot(
        base,
        prior_state=state1,
        market_mover_payload=_mover_payload(),
        micro_sonar_payload=_micro_payload(),
        now=NOW + timedelta(minutes=1),
    )
    row2 = snap2["rows"][0]
    assert len(pulses2) == 1
    assert row2["lifetime_pulse"] == 1
    assert row2["active_pulse_15m"] == 1
    assert row2["active_pulse_60m"] == 1
    assert row2["activity_state"] == "FRESH_ACCELERATION"
    assert row2["features"]["micro_sonar_observed"] is True
    assert "MICRO_RANK_ACCEL_1M" in row2["evidence_flags"]
    assert "MICRO_PERSISTENCE_UP_5M" in row2["evidence_flags"]
    assert row2["decision_authority"] == "NONE"
    assert row2["ready_mutation"] is False

    snap3, state3, _, pulses3 = build_snapshot(
        base,
        prior_state=state2,
        market_mover_payload=_mover_payload(),
        micro_sonar_payload=_micro_payload(),
        now=NOW + timedelta(minutes=17),
    )
    row3 = snap3["rows"][0]
    assert pulses3 == []
    assert row3["lifetime_pulse"] == 1
    assert row3["active_pulse_15m"] == 0
    assert row3["active_pulse_60m"] == 1

    snap4, _, _, pulses4 = build_snapshot(
        base,
        prior_state=state3,
        market_mover_payload=_mover_payload(
            gainer_rank_delta_1h=-12,
            gainer_state_1h="GAINER_DECELERATING",
            loser_state_1h="NEW_LOSER",
            window_alignment="DOWN_1H_4H_24H",
        ),
        now=NOW + timedelta(minutes=63),
    )
    row4 = snap4["rows"][0]
    assert pulses4 == []
    assert row4["active_pulse_15m"] == 0
    assert row4["active_pulse_60m"] == 0
    assert row4["activity_state"] == "DECAY"
    assert "MOVER_1H_DETERIORATION" in row4["decay_flags"]
    assert "MOVER_LOSER_TRANSITION" in row4["decay_flags"]
    assert "WINDOW_ALIGNED_DOWN" in row4["decay_flags"]
    assert row4["attention_decay"] > 0


def test_scheduler_passes_micro_sonar_latest_when_available():
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    text = (root / "scripts/spot_v4_strategy_matrix_shadow_v1.py").read_text(encoding="utf-8")
    section = text.split(
        "def _run_unified_attention_sonar_sidecar", 1
    )[1].split(
        "def _run_market_pressure_resilience_evidence_sidecar", 1
    )[0]
    assert "spot_v4_micro_sonar_observer_v1" in section
    assert "--micro-sonar-latest" in section


def test_micro_only_early_armed_symbol_is_admitted_to_sonar_shadow():
    unified = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "evaluated_at": NOW.isoformat(),
        "opportunities": [],
    }
    micro = {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "evaluated_at": NOW.isoformat(),
        "rows": [{
            "symbol": "QUICKUSDT",
            "price": 0.123,
            "micro_state": "EARLY_ARMED",
            "rank_1m": 4,
            "rank_delta_1m": 28,
            "volume_ratio_vs_prior_median": 3.2,
            "persistence_5m": {"persistent_up": True},
            "evidence_flags": [
                "RANK_ACCELERATION_1M",
                "RELATIVE_VOLUME_GTE_2X",
                "PERSISTENCE_UP_5M",
            ],
        }],
    }
    mover = {
        "market_movers": {
            "rank_index": {
                "QUICKUSDT": {
                    "change_1h_pct": 2.0,
                    "change_4h_pct": 4.0,
                    "change_24h_pct": 7.0,
                    "gainer_rank_1h": 9,
                    "gainer_rank_delta_1h": 12,
                    "gainer_rank_delta_4h": 3,
                    "gainer_state_1h": "GAINER_ACCELERATING",
                    "window_alignment": "UP_1H_4H_24H",
                    "leader_memory": {
                        "prior_top10_leader": False,
                        "fresh_acceleration_context": True,
                        "reacceleration_context": False,
                    },
                }
            }
        }
    }

    snapshot, _, _, _ = build_snapshot(
        unified,
        market_mover_payload=mover,
        micro_sonar_payload=micro,
        now=NOW,
    )
    assert snapshot["counts"]["total"] == 1
    row = snapshot["rows"][0]
    assert row["symbol"] == "QUICKUSDT"
    assert row["opportunity_id"] == "MICRO:QUICKUSDT"
    assert row["source_class"] == "MICRO_ONLY"
    assert row["current_price"] == 0.123
    assert row["price_source"] == "MICRO_SONAR"
    assert row["features"]["micro_sonar_observed"] is True
    assert row["sonar_state"] in {"BUILDING", "ARMED", "IGNITION"}
    assert row["decision_authority"] == "NONE"
    assert row["ready_mutation"] is False
    assert snapshot["micro_only_admission"]["enabled"] is True


def test_micro_only_watch_and_btc_reference_are_not_admitted():
    unified = {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "evaluated_at": NOW.isoformat(),
        "opportunities": [],
    }
    micro = {
        "model": "SPOT_V4_MICRO_SONAR_OBSERVER_V1",
        "evaluated_at": NOW.isoformat(),
        "rows": [
            {
                "symbol": "AAAUSDT",
                "price": 1.0,
                "micro_state": "MICRO_WATCH",
                "evidence_flags": ["PRICE_VELOCITY_TOP_RANK"],
            },
            {
                "symbol": "BTCUSDT",
                "price": 100000.0,
                "micro_state": "EARLY_ARMED",
                "evidence_flags": [
                    "RANK_ACCELERATION_1M",
                    "RELATIVE_VOLUME_GTE_2X",
                    "PERSISTENCE_UP_5M",
                ],
            },
        ],
    }
    snapshot, _, _, _ = build_snapshot(
        unified,
        micro_sonar_payload=micro,
        now=NOW,
    )
    assert snapshot["rows"] == []


def test_forward_v2_rejects_pre_pulse_source_and_waits_for_current_price():
    pulse_at = NOW.isoformat()
    snapshot = {"evaluated_at": pulse_at}
    pulse = {
        "opportunity_id": "UO-CAUSAL",
        "symbol": "ONEUSDT",
        "pulse_sequence": 1,
        "observed_at": pulse_at,
        "anchor_price": 0.10,  # legacy provenance must be ignored by V2
    }
    first, state = update_forward_tracker_v2(
        snapshot,
        [pulse],
        micro_prices={"ONEUSDT": 0.20},
        micro_price_observed_at=(NOW - timedelta(seconds=1)).isoformat(),
        market_prices={"ONEUSDT": 0.21},
        market_price_observed_at=(NOW - timedelta(seconds=2)).isoformat(),
        activation_git_sha="test-sha",
    )
    row = first["rows"][0]
    assert row["status"] == "WAIT_SOURCE_CURRENT"
    assert row["anchor_price"] is None
    assert row["observation_count"] == 0
    assert first["counts"]["wait_source_current"] == 1

    later_at = NOW + timedelta(minutes=2)
    second, _ = update_forward_tracker_v2(
        {"evaluated_at": later_at.isoformat()},
        [],
        prior_state=state,
        micro_prices={"ONEUSDT": 0.22},
        micro_price_observed_at=(NOW + timedelta(minutes=1)).isoformat(),
    )
    row = second["rows"][0]
    assert row["anchor_price"] == 0.22
    assert row["anchor_price_source"] == "MICRO_SONAR_1M_SNAPSHOT"
    assert row["anchor_price"] != 0.10
    assert row["anchor_price_observed_at"] >= row["pulse_at"]
    assert row["source_valid_at_registration"] is False
    assert row["observation_count"] == 1


def test_forward_v2_uses_micro_priority_and_does_not_backfill_before_activation():
    _, state = update_forward_tracker_v2(
        {"evaluated_at": NOW.isoformat()},
        [],
        activation_git_sha="test-sha",
    )
    old_pulse = {
        "opportunity_id": "UO-OLD",
        "symbol": "ONEUSDT",
        "pulse_sequence": 1,
        "observed_at": (NOW - timedelta(minutes=5)).isoformat(),
    }
    rejected, _ = update_forward_tracker_v2(
        {"evaluated_at": (NOW + timedelta(minutes=1)).isoformat()},
        [old_pulse],
        prior_state=state,
        micro_prices={"ONEUSDT": 2.0},
        micro_price_observed_at=(NOW + timedelta(minutes=1)).isoformat(),
    )
    assert rejected["counts"]["pulse_registrations"] == 0
    assert rejected["retroactive_registration_rejected"] == 1

    fresh_pulse = {
        "opportunity_id": "UO-NEW",
        "symbol": "ONEUSDT",
        "pulse_sequence": 1,
        "observed_at": (NOW + timedelta(minutes=2)).isoformat(),
    }
    valid, _ = update_forward_tracker_v2(
        {"evaluated_at": (NOW + timedelta(minutes=2)).isoformat()},
        [fresh_pulse],
        prior_state=state,
        micro_prices={"ONEUSDT": 2.0},
        micro_price_observed_at=(NOW + timedelta(minutes=2)).isoformat(),
        market_prices={"ONEUSDT": 1.5},
        market_price_observed_at=(NOW + timedelta(minutes=2)).isoformat(),
    )
    row = valid["rows"][0]
    assert row["anchor_price"] == 2.0
    assert row["anchor_price_source"] == "MICRO_SONAR_1M_SNAPSHOT"
    assert valid["historical_backfill"] is False
    assert valid["policy"]["pre_pulse_outcome_update_allowed"] is False
