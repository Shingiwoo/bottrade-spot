from datetime import UTC, datetime

from screener_v33.spot_v4.fast_market_mover_false_negative_v1 import (
    build_false_negative_snapshot,
)


NOW = datetime(2026, 9, 29, 12, 0, tzinfo=UTC)


def lifecycle(symbol="AAAUSDT", *, action=None, decision_id=None, state="CURRENT_EVALUABLE"):
    reasons = ["SONAR_DECISION_MISSING"] if decision_id is None else ["SONAR_NOT_ACTIONABLE"]
    return {
        "symbol": symbol,
        "signal_id": f"BSP-{symbol}",
        "generation_id": f"UG-{symbol}",
        "opportunity_id": f"UO-{symbol}",
        "current_fast_strength_episode_id": f"FSI-{symbol}",
        "is_latest_generation_for_symbol": True,
        "lifecycle_state": state,
        "gate_admitted": False,
        "decision_id": decision_id,
        "decision_action": action,
        "gate_reason_codes": reasons,
    }


def strength(symbol="AAAUSDT", price=1.0):
    return {
        "rows": [{
            "symbol": symbol,
            "active": True,
            "episode_id": f"FSI-{symbol}",
            "price": price,
            "reason_codes": ["MARKET_MOVER_TOP10_STRENGTH"],
            "current_strength": {"price": price},
        }]
    }


def movers(symbol="AAAUSDT", price=1.0, rank1=5, rank4=30):
    return {
        "market_movers": {
            "rank_index": {
                symbol: {
                    "symbol": symbol,
                    "price": price,
                    "gainer_rank_1h": rank1,
                    "gainer_rank_4h": rank4,
                    "gainer_rank_24h": 40,
                    "change_1h_pct": 3.0,
                    "change_4h_pct": 5.0,
                    "change_24h_pct": 8.0,
                    "gainer_state_1h": "GAINER_STABLE",
                    "gainer_state_4h": "GAINER_STABLE",
                    "window_alignment": "UP_1H_4H_24H",
                }
            }
        }
    }


def test_registers_current_market_mover_decision_missing_only_forward():
    snap, state, events = build_false_negative_snapshot(
        {"rows": [lifecycle()]},
        strength(),
        movers(),
        evaluated_at=NOW,
    )
    assert snap["summary"]["registered"] == 1
    assert snap["rows"][0]["classification"] == "DECISION_MISSING"
    assert snap["rows"][0]["anchor_price"] == 1.0
    assert snap["forward_measurement"]["historical_backfill"] is False
    assert snap["outcome_feedback_to_selection"] is False
    assert len(events) == 1
    assert len(state["registrations"]) == 1


def test_non_top20_or_nonlatest_or_admitted_is_not_registered():
    row1 = lifecycle("AAAUSDT")
    row2 = lifecycle("BBBUSDT")
    row2["is_latest_generation_for_symbol"] = False
    row3 = lifecycle("CCCUSDT")
    row3["gate_admitted"] = True
    mm = movers("AAAUSDT", rank1=25, rank4=30)
    mm["market_movers"]["rank_index"]["BBBUSDT"] = {
        **mm["market_movers"]["rank_index"]["AAAUSDT"], "symbol": "BBBUSDT", "gainer_rank_1h": 5
    }
    mm["market_movers"]["rank_index"]["CCCUSDT"] = {
        **mm["market_movers"]["rank_index"]["AAAUSDT"], "symbol": "CCCUSDT", "gainer_rank_1h": 5
    }
    snap, _, _ = build_false_negative_snapshot(
        {"rows": [row1, row2, row3]},
        {"rows": []},
        mm,
        evaluated_at=NOW,
    )
    assert snap["summary"]["registered"] == 0


def test_wait_and_actionable_suppressed_classification():
    a = lifecycle("AAAUSDT", action="WAIT_RETEST", decision_id="SD-A")
    b = lifecycle("BBBUSDT", action="DIRECT_ENTRY", decision_id="SD-B")
    st = {"rows": [strength("AAAUSDT")["rows"][0], strength("BBBUSDT")["rows"][0]]}
    mm = movers("AAAUSDT")
    mm["market_movers"]["rank_index"]["BBBUSDT"] = {
        **mm["market_movers"]["rank_index"]["AAAUSDT"], "symbol": "BBBUSDT"
    }
    snap, _, _ = build_false_negative_snapshot(
        {"rows": [a, b]}, st, mm, evaluated_at=NOW
    )
    cls = {r["symbol"]: r["classification"] for r in snap["rows"]}
    assert cls == {"AAAUSDT": "WAIT_RETEST", "BBBUSDT": "ACTIONABLE_BUT_SUPPRESSED"}


def test_tracks_4_6_8_10_and_2h_6h_12h_without_policy_effect():
    snap, state, _ = build_false_negative_snapshot(
        {"rows": [lifecycle()]}, strength(), movers(), evaluated_at=NOW
    )
    later = datetime(2026, 9, 30, 0, 1, tzinfo=UTC)
    snap2, _, _ = build_false_negative_snapshot(
        {"rows": []},
        strength(price=1.11),
        movers(price=1.11),
        prior_state=state,
        evaluated_at=later,
    )
    row = snap2["rows"][0]
    assert row["first_4pct_at"] is not None
    assert row["first_6pct_at"] is not None
    assert row["first_8pct_at"] is not None
    assert row["first_10pct_at"] is not None
    assert row["resolved_120m"] is True
    assert row["resolved_360m"] is True
    assert row["resolved_720m"] is True
    assert snap2["summary"]["all"]["hit_10pct_rate"] == 100.0
    assert snap2["sonar_capacity_change"] is False
    assert snap2["quality_threshold_change"] is False



def test_horizon_summary_uses_boundary_snapshot_not_later_global_hit():
    snap, state, _ = build_false_negative_snapshot(
        {"rows": [lifecycle()]},
        strength(price=1.0),
        movers(price=1.0),
        evaluated_at=NOW,
    )
    at_2h = datetime(2026, 9, 29, 14, 1, tzinfo=UTC)
    snap2, state2, _ = build_false_negative_snapshot(
        {"rows": []},
        strength(price=1.03),
        movers(price=1.03),
        prior_state=state,
        evaluated_at=at_2h,
    )
    at_6h = datetime(2026, 9, 29, 18, 1, tzinfo=UTC)
    snap3, _, _ = build_false_negative_snapshot(
        {"rows": []},
        strength(price=1.08),
        movers(price=1.08),
        prior_state=state2,
        evaluated_at=at_6h,
    )
    two = snap3["summary"]["horizon_summary"]["120m"]["all"]
    six = snap3["summary"]["horizon_summary"]["360m"]["all"]
    assert two["resolved"] == 1
    assert two["hit_4pct"] == 0
    assert two["hit_4pct_rate"] == 0.0
    assert six["hit_4pct"] == 1
    assert six["hit_6pct"] == 1
    assert six["hit_8pct"] == 1
    assert six["measurement"] == "SNAPSHOT_360M_MFE_MAE"


def test_horizon_summary_reports_unique_symbols_and_episodes():
    snap, state, _ = build_false_negative_snapshot(
        {"rows": [lifecycle("AAAUSDT")]},
        strength("AAAUSDT", 1.0),
        movers("AAAUSDT", 1.0),
        evaluated_at=NOW,
    )
    later = datetime(2026, 9, 29, 14, 1, tzinfo=UTC)
    snap2, _, _ = build_false_negative_snapshot(
        {"rows": []},
        strength("AAAUSDT", 1.05),
        movers("AAAUSDT", 1.05),
        prior_state=state,
        evaluated_at=later,
    )
    group = snap2["summary"]["horizon_summary"]["120m"]["all"]
    assert group["unique_symbols_resolved"] == 1
    assert group["unique_symbol_episodes_resolved"] == 1
    assert group["hit_4pct_rate"] == 100.0


def test_decision_missing_reconciles_only_on_exact_generation_episode():
    first, state, _ = build_false_negative_snapshot(
        {"rows": [lifecycle("AAAUSDT")]},
        strength("AAAUSDT", 1.0),
        movers("AAAUSDT", 1.0),
        evaluated_at=NOW,
    )
    initial = first["rows"][0]
    assert initial["classification"] == "DECISION_MISSING"
    assert initial["initial_classification"] == "DECISION_MISSING"
    assert initial["analysis_classification"] == "DECISION_MISSING"
    assert initial["reconciled_decision_status"] == "UNRESOLVED_EXACT_DECISION"

    exact = lifecycle(
        "AAAUSDT",
        action="WAIT_RETEST",
        decision_id="SD-EXACT",
    )
    later = datetime(2026, 9, 29, 12, 1, tzinfo=UTC)
    second, state2, events = build_false_negative_snapshot(
        {"rows": [exact]},
        strength("AAAUSDT", 1.0),
        movers("AAAUSDT", 1.0),
        prior_state=state,
        evaluated_at=later,
    )
    row = second["rows"][0]
    assert row["classification"] == "DECISION_MISSING"
    assert row["initial_classification"] == "DECISION_MISSING"
    assert row["analysis_classification"] == "WAIT_RETEST"
    assert row["reconciled_decision_status"] == "RECONCILED_EXACT_DECISION"
    assert row["reconciled_decision_id"] == "SD-EXACT"
    assert row["reconciled_decision_action"] == "WAIT_RETEST"
    assert row["decision_latency_from_registration_seconds"] == 60.0
    assert second["summary"]["classification_counts"]["DECISION_MISSING"] == 1
    assert second["summary"]["analysis_classification_counts"]["WAIT_RETEST"] == 1
    assert any(e["event"] == "FALSE_NEGATIVE_DECISION_RECONCILED" for e in events)

    third, _, _ = build_false_negative_snapshot(
        {"rows": []},
        strength("AAAUSDT", 1.0),
        movers("AAAUSDT", 1.0),
        prior_state=state2,
        evaluated_at=datetime(2026, 9, 29, 12, 2, tzinfo=UTC),
    )
    assert third["rows"][0]["analysis_classification"] == "WAIT_RETEST"


def test_same_symbol_different_generation_cannot_reconcile():
    first, state, _ = build_false_negative_snapshot(
        {"rows": [lifecycle("AAAUSDT")]},
        strength("AAAUSDT", 1.0),
        movers("AAAUSDT", 1.0),
        evaluated_at=NOW,
    )
    wrong = lifecycle(
        "AAAUSDT",
        action="DIRECT_ENTRY",
        decision_id="SD-WRONG-GENERATION",
    )
    wrong["generation_id"] = "UG-DIFFERENT"
    later, _, events = build_false_negative_snapshot(
        {"rows": [wrong]},
        strength("AAAUSDT", 1.0),
        movers("AAAUSDT", 1.0),
        prior_state=state,
        evaluated_at=datetime(2026, 9, 29, 12, 1, tzinfo=UTC),
    )
    row = next(r for r in later["rows"] if r["registration_id"] == first["rows"][0]["registration_id"])
    assert row["reconciled_decision_status"] == "UNRESOLVED_EXACT_DECISION"
    assert row["analysis_classification"] == "DECISION_MISSING"
    assert not any(
        e["event"] == "FALSE_NEGATIVE_DECISION_RECONCILED"
        and e["registration_id"] == row["registration_id"]
        for e in events
    )
    assert later["decision_reconciliation"]["symbol_only_rebind"] is False
    assert later["decision_reconciliation"]["outcome_fields_used_for_reconciliation"] is False
