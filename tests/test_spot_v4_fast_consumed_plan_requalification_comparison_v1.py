from datetime import UTC, datetime

from screener_v33.spot_v4.fast_consumed_plan_requalification_comparison_v1 import (
    build_consumed_plan_comparison,
)


NOW = datetime(2026, 10, 2, 1, 50, tzinfo=UTC)


def frozen(
    *,
    registration_id,
    frozen_at,
    outcome,
    signal_id="BSP-1",
    generation_id="UG-1",
    plan_hash="hash-1",
    symbol="AAAUSDT",
    entry=1.20,
    old_entry=1.00,
    old_tp1=1.04,
    mfe=5.0,
    mae=-3.0,
):
    return {
        "registration_id": registration_id,
        "symbol": symbol,
        "generation_id": generation_id,
        "baseline_plan": {
            "signal_id": signal_id,
            "generation_id": generation_id,
            "plan_hash": plan_hash,
            "decision_at": "2026-10-01T20:00:00Z",
            "entry_reference": old_entry,
            "tp1": old_tp1,
            "structural_invalidation": 0.97,
            "disposition": "SUPPRESSED_CONSUMED_PLAN",
            "scored_as_trade": False,
        },
        "shadow_plan": {
            "frozen_at": frozen_at,
            "entry_reference": entry,
            "structural_invalidation": entry * 0.97,
            "structural_risk_pct": 3.0,
            "target_edge_pct": 6.0,
            "nearest_resistance_room_pct": 8.0,
            "decision_action": "DIRECT_ENTRY",
            "qualification_status": "SECOND_LEG_ARMED",
            "geometry": {
                "decision_snapshot": {
                    "ema13_15m_extension_pct": 3.0,
                    "drawdown_from_high_pct": 1.0,
                    "recovery_lane": True,
                },
                "relative_strength": {
                    "rs_slope_15m_pp": 1.2,
                    "rs_slope_1h_pp": 0.4,
                },
                "flow": {
                    "volume_ratio_15m": 2.0,
                    "volume_ratio_5m": 1.5,
                    "taker_buy_ratio_15m_2bar": 0.57,
                    "taker_buy_ratio_5m_3bar": 0.59,
                },
                "btc_context": {"verdict": "PASS"},
            },
        },
        "forward_outcome": {
            "state": outcome,
            "mfe_pct": mfe,
            "mae_pct": mae,
        },
    }


def test_primary_and_repeat_are_split_per_immutable_baseline_plan():
    snap = {
        "model": "SOURCE",
        "schema_version": "1.1.0",
        "rows": [
            frozen(
                registration_id="UG-1|FSI-2",
                frozen_at="2026-10-02T00:10:00Z",
                outcome="STOP_FIRST",
            ),
            frozen(
                registration_id="UG-1|FSI-1",
                frozen_at="2026-10-02T00:00:00Z",
                outcome="TP1_FIRST",
            ),
        ],
    }
    out = build_consumed_plan_comparison(snap, evaluated_at=NOW)
    s = out["summary"]
    assert s["unique_baseline_plan_count"] == 1
    assert s["primary"]["decisive_count"] == 1
    assert s["primary"]["tp1_first"] == 1
    assert s["primary"]["tp1_first_rate_pct"] == 100.0
    assert s["repeat"]["decisive_count"] == 1
    assert s["repeat"]["stop_first"] == 1
    assert s["repeat"]["tp1_first_rate_pct"] == 0.0
    assert s["primary_minus_repeat_tp1_rate_pp"] == 100.0
    assert out["rows"][0]["registration_id"] == "UG-1|FSI-1"
    assert out["rows"][0]["comparison_class"] == "PRIMARY_REQUALIFICATION"
    assert out["rows"][1]["comparison_class"] == "REPEAT_REQUALIFICATION"


def test_different_plan_hash_is_different_comparison_unit():
    snap = {
        "rows": [
            frozen(
                registration_id="A",
                frozen_at="2026-10-02T00:00:00Z",
                outcome="STOP_FIRST",
                plan_hash="hash-1",
            ),
            frozen(
                registration_id="B",
                frozen_at="2026-10-02T00:05:00Z",
                outcome="TP1_FIRST",
                plan_hash="hash-2",
            ),
        ]
    }
    out = build_consumed_plan_comparison(snap, evaluated_at=NOW)
    assert out["summary"]["unique_baseline_plan_count"] == 2
    assert out["summary"]["primary"]["frozen_count"] == 2
    assert out["summary"]["repeat"]["frozen_count"] == 0


def test_baseline_is_provenance_not_trade_and_consumed_geometry_is_measured():
    snap = {
        "rows": [
            frozen(
                registration_id="A",
                frozen_at="2026-10-02T00:00:00Z",
                outcome="TP1_FIRST",
                entry=1.20,
                old_entry=1.00,
                old_tp1=1.04,
            )
        ]
    }
    out = build_consumed_plan_comparison(snap, evaluated_at=NOW)
    row = out["rows"][0]
    assert row["baseline_scored_as_trade"] is False
    assert row["baseline_tp1_consumed_at_fresh_freeze"] is True
    assert round(row["entry_markup_from_baseline_pct"], 6) == 20.0
    assert row["baseline_tp1_vs_fresh_entry_pct"] < 0
    assert out["summary"]["baseline_scored_as_trade_count"] == 0


def test_open_rows_remain_non_decisive_without_invented_outcome():
    snap = {
        "rows": [
            frozen(
                registration_id="A",
                frozen_at="2026-10-02T00:00:00Z",
                outcome="OPEN",
                mfe=2.0,
                mae=-1.0,
            )
        ]
    }
    out = build_consumed_plan_comparison(snap, evaluated_at=NOW)
    assert out["summary"]["primary"]["frozen_count"] == 1
    assert out["summary"]["primary"]["decisive_count"] == 0
    assert out["summary"]["primary"]["open_count"] == 1
    assert out["summary"]["primary"]["tp1_first_rate_pct"] is None


def test_missing_baseline_identity_is_excluded_not_inferred():
    row = frozen(
        registration_id="A",
        frozen_at="2026-10-02T00:00:00Z",
        outcome="STOP_FIRST",
    )
    row["baseline_plan"]["plan_hash"] = None
    out = build_consumed_plan_comparison({"rows": [row]}, evaluated_at=NOW)
    assert out["summary"]["source_frozen_count"] == 1
    assert out["summary"]["comparison_row_count"] == 0
    assert out["summary"]["excluded_missing_baseline_identity"] == 1


def test_safety_contract_is_observational_only():
    out = build_consumed_plan_comparison({"rows": []}, evaluated_at=NOW)
    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"
    assert out["automatic_promotion"] is False
    assert out["outcome_feedback_to_selection"] is False
    assert out["admission_change"] is False
    assert out["quality_threshold_change"] is False
    assert out["ready_mutation"] is False
    assert out["paper_mutation"] is False
    assert out["telegram_mutation"] is False
    assert out["be_mutation"] is False
    assert out["live_order_change"] is False
    assert out["new_scheduler"] is False
    assert out["new_market_request"] is False
