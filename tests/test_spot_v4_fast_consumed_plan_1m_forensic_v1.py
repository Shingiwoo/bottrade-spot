from datetime import UTC, datetime

from screener_v33.spot_v4.fast_consumed_plan_1m_forensic_v1 import (
    audit_row,
    build_forensic_snapshot,
)


NOW = datetime(2026, 10, 2, 5, 10, tzinfo=UTC)


def comparison(state="OPEN", cls="PRIMARY_REQUALIFICATION"):
    return {
        "comparison_class": cls,
        "baseline_key": "BSP-1|UG-1|hash-1",
        "registration_id": "UG-1|FSI-1",
        "symbol": "AAAUSDT",
        "forward_outcome_state": state,
        "structural_risk_pct": 2.0,
        "target_edge_pct": 4.0,
        "decision_action": "DIRECT_ENTRY",
        "qualification_status": "SECOND_LEG_ARMED",
        "entry_markup_from_baseline_pct": 6.0,
        "hours_since_baseline_decision": 8.0,
        "nearest_resistance_room_pct": 5.0,
        "rs_slope_15m_pp": 0.5,
        "rs_slope_1h_pp": 1.0,
        "volume_ratio_5m": 2.0,
        "volume_ratio_15m": 2.5,
        "taker_buy_ratio_5m_3bar": 0.56,
        "taker_buy_ratio_15m_2bar": 0.58,
        "ema13_15m_extension_pct": 2.0,
        "drawdown_from_high_pct": -1.0,
        "recovery_lane": True,
        "btc_verdict": "PASS",
    }


def source():
    return {
        "shadow_plan": {
            "entry_reference": 100.0,
            "structural_invalidation": 97.0,
            "tp1": 104.0,
        }
    }


def bar(ts, high, low):
    return {"open_time": ts, "high": high, "low": low}


def test_tp1_before_stop_is_verified_tp1_first():
    out = audit_row(
        comparison("STOP_FIRST"),
        source(),
        [
            bar("2026-10-02T00:00:00Z", 102.0, 99.0),
            bar("2026-10-02T00:01:00Z", 104.1, 98.5),
            bar("2026-10-02T00:02:00Z", 103.0, 96.9),
        ],
    )
    assert out["verified_1m_state"] == "TP1_FIRST"
    assert out["observer_matches_verified_1m"] is False
    assert out["first_tp1_1m_at"] == "2026-10-02T00:01:00Z"
    assert out["first_stop_1m_at"] == "2026-10-02T00:02:00Z"


def test_stop_before_tp1_is_verified_stop_first():
    out = audit_row(
        comparison("STOP_FIRST"),
        source(),
        [
            bar("2026-10-02T00:00:00Z", 101.0, 96.9),
            bar("2026-10-02T00:01:00Z", 104.5, 98.0),
        ],
    )
    assert out["verified_1m_state"] == "STOP_FIRST"
    assert out["observer_matches_verified_1m"] is True


def test_same_1m_touch_is_conservative_stop_first():
    out = audit_row(
        comparison("OPEN"),
        source(),
        [bar("2026-10-02T00:00:00Z", 104.5, 96.5)],
    )
    assert out["raw_1m_state"] == "AMBIGUOUS_SAME_1M"
    assert out["verified_1m_state"] == "STOP_FIRST"


def test_open_remains_open_when_neither_boundary_touched():
    out = audit_row(
        comparison("OPEN"),
        source(),
        [bar("2026-10-02T00:00:00Z", 102.0, 98.0)],
    )
    assert out["verified_1m_state"] == "OPEN"
    assert out["first_tp1_1m_at"] is None
    assert out["first_stop_1m_at"] is None


def test_summary_preregisters_independent_primary_repeat_gate():
    primary = audit_row(
        comparison("OPEN", "PRIMARY_REQUALIFICATION"),
        source(),
        [bar("2026-10-02T00:00:00Z", 104.5, 99.0)],
    )
    repeat_row = comparison("OPEN", "REPEAT_REQUALIFICATION")
    repeat_row["registration_id"] = "UG-1|FSI-2"
    repeat = audit_row(
        repeat_row,
        source(),
        [bar("2026-10-02T00:00:00Z", 102.0, 96.5)],
    )
    out = build_forensic_snapshot(
        {"model": "CMP", "schema_version": "1.0.0"},
        {"model": "SRC", "schema_version": "1.1.0"},
        [primary, repeat],
        evaluated_at=NOW,
    )
    assert out["summary"]["primary"]["verified_decisive"] == 1
    assert out["summary"]["repeat"]["verified_decisive"] == 1
    assert out["summary"]["primary"]["minimum_verified_decisive"] == 30
    assert out["summary"]["repeat"]["minimum_verified_decisive"] == 30
    assert (
        out["summary"]["primary"]["closure_gate_state"]
        == "KEEP_COLLECTING_VERIFIED_1M"
    )
    assert out["p1_3_policy_verdict"] == (
        "PREREGISTER_FORWARD_HOLDOUT_NO_CANONICAL_RETRY_RULE"
    )


def test_safety_contract_is_research_only():
    out = build_forensic_snapshot(
        {},
        {},
        [],
        evaluated_at=NOW,
    )
    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"
    assert out["automatic_promotion"] is False
    assert out["admission_change"] is False
    assert out["quality_threshold_change"] is False
    assert out["ready_mutation"] is False
    assert out["paper_mutation"] is False
    assert out["telegram_mutation"] is False
    assert out["be_mutation"] is False
    assert out["live_order_change"] is False
    assert out["new_scheduler"] is False


def test_independent_holdout_counts_only_rows_after_fixed_watermark():
    before = comparison("TP1_FIRST", "PRIMARY_REQUALIFICATION")
    before["fresh_frozen_at"] = "2026-10-02T04:59:00Z"
    after = comparison("TP1_FIRST", "PRIMARY_REQUALIFICATION")
    after["registration_id"] = "UG-2|FSI-2"
    after["fresh_frozen_at"] = "2026-10-02T05:01:00Z"
    audited_before = audit_row(
        before,
        source(),
        [bar("2026-10-02T05:02:00Z", 104.5, 99.0)],
    )
    audited_after = audit_row(
        after,
        source(),
        [bar("2026-10-02T05:02:00Z", 104.5, 99.0)],
    )
    out = build_forensic_snapshot(
        {},
        {},
        [audited_before, audited_after],
        evaluated_at=NOW,
        holdout_watermark=datetime(2026, 10, 2, 5, 0, tzinfo=UTC),
    )
    holdout = out["summary"]["primary_independent_holdout"]
    assert holdout["row_count"] == 1
    assert holdout["verified_decisive"] == 1
    assert out["holdout_contract"]["primary_min_new_verified_decisive"] == 30
    assert out["holdout_contract"]["same_development_cohort_cannot_close_policy_gate"] is True
    assert (
        out["holdout_contract"]["policy_gate_state"]
        == "KEEP_COLLECTING_INDEPENDENT_FORWARD_HOLDOUT"
    )
