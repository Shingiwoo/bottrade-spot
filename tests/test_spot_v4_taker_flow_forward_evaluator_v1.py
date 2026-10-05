from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "research" / "spot_v4_taker_flow_forward_evaluator_v1.py"
spec = importlib.util.spec_from_file_location("flow_eval", MODULE)
assert spec and spec.loader
flow_eval = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = flow_eval
spec.loader.exec_module(flow_eval)


BASE = datetime(2026, 10, 6, 0, 0, tzinfo=UTC)


def iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def snapshot(
    signal: str,
    *,
    flow_state: str,
    decision_at: datetime = BASE,
    lane: str = "FAST",
    strategy: str = "PULLBACK",
    plan_hash: str | None = None,
):
    plan_hash = plan_hash or f"hash-{signal}"
    return {
        "model": "SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1",
        "schema_version": "1.1.0",
        "identity": {
            "signal_id": signal,
            "opportunity_id": f"opp-{signal}",
            "generation_id": f"gen-{signal}",
            "plan_hash": plan_hash,
            "symbol": f"{signal.replace('BSP-', '')}USDT",
        },
        "decision": {
            "decision_at": iso(decision_at),
            "feature_cutoff_at": iso(decision_at - timedelta(seconds=1)),
            "lane": lane,
            "strategy": strategy,
            "profile": "FAST_EXPLOSIVE",
        },
        "authority": {
            "decision_authority": "NONE",
            "future_data_read": False,
            "outcome_source_read": False,
        },
        "spot_taker_flow_evidence": {
            "model": "BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1",
            "schema_version": "1.0.0",
            "symbol": f"{signal.replace('BSP-', '')}USDT",
            "windows": {
                "5m": {"taker_imbalance_pct": 0.30},
                "15m": {"taker_imbalance_pct": 0.10},
                "30m": {"taker_imbalance_pct": -0.02},
                "1h": {"taker_imbalance_pct": -0.10},
            },
            "acceleration": {
                "imbalance_5m_vs_15m": 0.20,
                "imbalance_15m_vs_30m": 0.12,
                "imbalance_30m_vs_1h": 0.08,
            },
            "persistence": {
                "positive_flow_bars": 4,
                "negative_flow_bars": 8,
                "flow_sign_changes": 2,
            },
            "transition": {
                "flow_state_research": flow_state,
                "turning_buy_aggression_candidate": flow_state
                == "TURNING_BUY_AGGRESSION",
            },
            "provenance": {
                "closed_bar_only": True,
                "future_data_read": False,
                "decision_at": iso(decision_at),
            },
            "decision_authority": "NONE",
            "new_market_request": False,
        },
        "relative_strength_vs_btc": {
            "rs_coin_minus_btc_pct": {"15m": 1.5, "1h": 2.0}
        },
        "structural_capacity": {
            "room_pct": {"to_24h_high": 8.0, "to_7d_high": 20.0}
        },
        "technical_smc": {
            "timeframes": {
                "15M": {
                    "structure_inputs": {"bos_up_input": True},
                    "acceptance_inputs": {"reclaim_prior_high_input": True},
                },
                "5M": {
                    "structure_inputs": {"bos_up_input": True},
                    "acceptance_inputs": {"reclaim_prior_high_input": True},
                },
                "1H": {"structure_inputs": {"bos_up_input": False}},
            }
        },
    }


def a2(
    snap: dict,
    *,
    mfe6: float,
    mae6: float,
    mfe12: float,
    mae12: float,
    plus4_minutes: float | None = 100.0,
):
    identity = dict(snap["identity"])
    decision_at = snap["decision"]["decision_at"]
    plus4_status = "HIT" if plus4_minutes is not None else "PENDING_7D"
    return {
        "model": "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1",
        "schema_version": "1.0.0",
        "identity": identity,
        "decision": {"ready_at": decision_at},
        "outcome_source": {
            "closed_bar_only": True,
            "exit_policy_independent": True,
        },
        "available_age_hours": 12.0,
        "horizons": {
            "1h": {
                "state": "MATURE_COMPLETE",
                "data_complete": True,
                "mfe_pct": 1.0,
                "mae_pct": -0.5,
            },
            "3h": {
                "state": "MATURE_COMPLETE",
                "data_complete": True,
                "mfe_pct": 2.0,
                "mae_pct": -0.8,
            },
            "6h": {
                "state": "MATURE_COMPLETE",
                "data_complete": True,
                "mfe_pct": mfe6,
                "mae_pct": mae6,
            },
            "12h": {
                "state": "MATURE_COMPLETE",
                "data_complete": True,
                "mfe_pct": mfe12,
                "mae_pct": mae12,
            },
        },
        "thresholds": {
            "plus_4pct": {
                "status": plus4_status,
                "time_to_hit_bar_close_min": plus4_minutes,
            }
        },
        "row_sha256": f"a2-{identity['signal_id']}",
    }


def r4(snap: dict, state: str):
    identity = snap["identity"]
    return {
        "model": "SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1",
        "schema_version": "1.0.0",
        "terminal_immutable": True,
        "signal_id": identity["signal_id"],
        "opportunity_id": identity["opportunity_id"],
        "generation_id": identity["generation_id"],
        "signal_plan_hash": identity["plan_hash"],
        "decision_at": snap["decision"]["decision_at"],
        "outcome_state": state,
        "registration_sha256": f"r4-{identity['signal_id']}",
    }


def test_exact_forward_join_and_primary_vs_control_metrics():
    turning = snapshot("BSP-A", flow_state="TURNING_BUY_AGGRESSION")
    control = snapshot("BSP-B", flow_state="SELL_AGGRESSION")

    result = flow_eval.evaluate(
        snapshots=[turning, control],
        a2_rows=[
            a2(turning, mfe6=9.0, mae6=-1.0, mfe12=14.0, mae12=-2.0),
            a2(control, mfe6=3.0, mae6=-3.0, mfe12=6.0, mae12=-4.0),
        ],
        r4_rows=[r4(turning, "TP1_FIRST"), r4(control, "STOP_FIRST")],
        activation_at=BASE - timedelta(minutes=1),
    )

    assert result["eligible_evaluation_rows"] == 2
    assert result["status"] == "KEEP_COLLECTING_FORWARD_EVIDENCE"

    summary = result["summary"]
    assert summary["overall"]["horizons"]["2h"]["status"] == "SOURCE_HORIZON_UNAVAILABLE"
    assert (
        summary["overall"]["horizons"]["2h"]["note"]
        == "NO_SUBSTITUTION_WITH_NEAREST_HORIZON"
    )

    comparison = summary["primary_vs_control"]["horizon_deltas"]["6h"]
    assert comparison["median_mfe_pct_delta"] == 6.0
    assert comparison["median_mae_pct_delta"] == 2.0
    assert comparison["plus_4pct_hit_rate_pp_delta"] == 100.0
    assert comparison["plus_8pct_hit_rate_pp_delta"] == 100.0
    assert comparison["plus_10pct_hit_rate_pp_delta"] == 0.0

    primary = next(
        row
        for row in summary["flow_state_groups"]
        if row["group"] == "TURNING_BUY_AGGRESSION"
    )
    assert primary["r4"]["tp1_first"] == 1
    assert primary["r4"]["stop_first"] == 0
    assert primary["r4"]["tp1_first_rate_pct"] == 100.0


def test_pre_activation_snapshot_is_excluded_from_forward_cohort():
    snap = snapshot(
        "BSP-PRE",
        flow_state="TURNING_BUY_AGGRESSION",
        decision_at=BASE - timedelta(hours=1),
    )
    result = flow_eval.evaluate(
        snapshots=[snap],
        a2_rows=[a2(snap, mfe6=8.0, mae6=-1.0, mfe12=10.0, mae12=-2.0)],
        r4_rows=[],
        activation_at=BASE,
    )
    assert result["status"] == "WAIT_FORWARD_CAUSAL_SNAPSHOT_V1_1"
    assert result["eligible_evaluation_rows"] == 0
    assert result["exclusions"]["PRE_ACTIVATION_SNAPSHOT"] == 1


def test_old_snapshot_schema_is_not_backfilled_as_flow_forward_evidence():
    snap = snapshot("BSP-OLD", flow_state="TURNING_BUY_AGGRESSION")
    snap["schema_version"] = "1.0.0"

    result = flow_eval.evaluate(
        snapshots=[snap],
        a2_rows=[a2(snap, mfe6=8.0, mae6=-1.0, mfe12=10.0, mae12=-2.0)],
        r4_rows=[],
        activation_at=BASE - timedelta(minutes=1),
    )
    assert result["eligible_evaluation_rows"] == 0
    assert result["exclusions"]["FLOW_EVAL_SNAPSHOT_SCHEMA_NOT_1_1"] == 1


def test_a2_exact_identity_is_required():
    snap = snapshot("BSP-ID", flow_state="TURNING_BUY_AGGRESSION")
    outcome = a2(snap, mfe6=8.0, mae6=-1.0, mfe12=10.0, mae12=-2.0)
    outcome["identity"]["plan_hash"] = "different"

    result = flow_eval.evaluate(
        snapshots=[snap],
        a2_rows=[outcome],
        r4_rows=[],
        activation_at=BASE - timedelta(minutes=1),
    )
    assert result["eligible_evaluation_rows"] == 0
    assert result["exclusions"]["A2_EXACT_OUTCOME_MISSING"] == 1


def test_duplicate_a2_identity_fails_closed():
    snap = snapshot("BSP-DUP", flow_state="BUY_AGGRESSION")
    outcome = a2(snap, mfe6=5.0, mae6=-1.0, mfe12=7.0, mae12=-2.0)

    with pytest.raises(ValueError, match="FLOW_EVAL_DUPLICATE_A2_IDENTITY"):
        flow_eval.evaluate(
            snapshots=[snap],
            a2_rows=[outcome, dict(outcome)],
            r4_rows=[],
            activation_at=BASE - timedelta(minutes=1),
        )


def test_r4_signal_with_wrong_exact_identity_is_not_used():
    snap = snapshot("BSP-R4", flow_state="TURNING_BUY_AGGRESSION")
    terminal = r4(snap, "TP1_FIRST")
    terminal["signal_plan_hash"] = "wrong-hash"

    result = flow_eval.evaluate(
        snapshots=[snap],
        a2_rows=[a2(snap, mfe6=7.0, mae6=-1.0, mfe12=9.0, mae12=-2.0)],
        r4_rows=[terminal],
        activation_at=BASE - timedelta(minutes=1),
    )
    assert result["eligible_evaluation_rows"] == 1
    assert result["exclusions"]["R4_SIGNAL_PRESENT_EXACT_IDENTITY_MISMATCH"] == 1
    assert result["summary"]["overall"]["r4"]["missing"] == 1
    assert result["summary"]["overall"]["r4"]["tp1_first"] == 0


def test_evaluator_never_authorizes_promotion_or_threshold_tuning():
    snap = snapshot("BSP-SAFE", flow_state="TURNING_BUY_AGGRESSION")
    result = flow_eval.evaluate(
        snapshots=[snap],
        a2_rows=[a2(snap, mfe6=12.0, mae6=-1.0, mfe12=15.0, mae12=-2.0)],
        r4_rows=[r4(snap, "TP1_FIRST")],
        activation_at=BASE - timedelta(minutes=1),
    )

    assert result["decision_authority"] == "NONE"
    assert result["automatic_promotion"] is False
    assert result["threshold_tuning"] is False
    assert result["outcome_feedback_to_bs"] is False
    assert result["new_market_request"] is False
    assert result["new_scheduler"] is False
    assert result["review_gate"]["promotion_gate"] is False
    assert result["summary"]["primary_vs_control"]["promotion_decision"] == "NOT_AUTHORIZED"
