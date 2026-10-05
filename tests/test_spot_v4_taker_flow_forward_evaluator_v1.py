from __future__ import annotations

from datetime import UTC, datetime, timedelta
import copy
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "screener_v33" / "spot_v4" / "taker_flow_forward_evaluator_v1.py"
spec = importlib.util.spec_from_file_location("flow_eval_v1", MODULE)
assert spec and spec.loader
m = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = m
spec.loader.exec_module(m)


BASE = datetime(2026, 10, 5, 13, 0, tzinfo=UTC)


def iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


def snapshot(
    idx: int,
    *,
    flow_state: str,
    decision: datetime | None = None,
    lane: str = "FAST",
    strategy: str = "PULLBACK",
    rs1h: float = 1.0,
    bos15: bool = True,
) -> dict:
    dt = decision or (BASE + timedelta(minutes=idx))
    signal = f"BSP-{idx:024d}"
    opp = f"UO-{idx:020d}"
    gen = f"UG-{idx:020d}"
    plan_hash = f"{idx + 1:064x}"
    symbol = f"T{idx}USDT"
    return {
        "model": "SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1",
        "schema_version": "1.1.0",
        "identity": {
            "signal_id": signal,
            "opportunity_id": opp,
            "generation_id": gen,
            "plan_hash": plan_hash,
            "symbol": symbol,
        },
        "decision": {
            "decision_at": iso(dt),
            "feature_cutoff_at": iso(dt - timedelta(milliseconds=1)),
            "lane": lane,
            "strategy": strategy,
            "profile": None,
        },
        "authority": {
            "decision_authority": "NONE",
            "future_data_read": False,
            "outcome_source_read": False,
        },
        "spot_taker_flow_evidence": {
            "model": "BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1",
            "schema_version": "1.0.0",
            "symbol": symbol,
            "transition": {"flow_state_research": flow_state},
            "provenance": {
                "decision_at": iso(dt),
                "observed_at": iso(dt),
                "source_bar_close": iso(dt - timedelta(milliseconds=1)),
                "future_data_read": False,
            },
            "decision_authority": "NONE",
            "evidence_sha256": f"{idx + 2:064x}",
        },
        "relative_strength_vs_btc": {
            "rs_coin_minus_btc_pct": {"15m": 0.5, "1h": rs1h}
        },
        "technical_smc": {
            "timeframes": {
                "15M": {
                    "structure_inputs": {"bos_up_input": bos15},
                    "acceptance_inputs": {
                        "ema13_acceptance_4_to_6_input": True
                    },
                }
            }
        },
        "structural_capacity": {
            "room_pct": {"to_24h_high": 6.0},
            "canonical_decision_liquidity": {"spread_pct": 0.12},
        },
        "feature_snapshot_sha256": f"{idx + 3:064x}",
    }


def a2(row: dict, *, mfe6: float, mae6: float = -1.0) -> dict:
    ident = copy.deepcopy(row["identity"])
    dt = row["decision"]["decision_at"]
    horizons = {}
    for label, mfe in (("1h", mfe6 / 3), ("3h", mfe6 / 2), ("6h", mfe6), ("12h", mfe6 + 1)):
        horizons[label] = {
            "state": "MATURE_COMPLETE",
            "mature": True,
            "data_complete": True,
            "mfe_pct": mfe,
            "mae_pct": mae6,
        }
    return {
        "model": "SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1",
        "schema_version": "1.0.0",
        "identity": ident,
        "decision": {
            "side": "LONG",
            "lane": row["decision"]["lane"],
            "strategy": row["decision"]["strategy"],
            "profile": row["decision"]["profile"],
            "ready_at": dt,
        },
        "horizons": horizons,
        "thresholds": {
            "plus_4pct": {
                "status": "HIT" if mfe6 >= 4 else "PENDING_7D",
                "first_hit_bar_close_at": dt if mfe6 >= 4 else None,
                "time_to_hit_bar_close_min": 45.0 if mfe6 >= 4 else None,
            },
            "plus_8pct": {"status": "HIT" if mfe6 >= 8 else "PENDING_7D"},
            "plus_10pct": {"status": "HIT" if mfe6 >= 10 else "PENDING_7D"},
        },
    }


def r4(row: dict, state: str) -> dict:
    ident = row["identity"]
    return {
        "model": "SPOT_V4_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1",
        "schema_version": "1.0.0",
        "signal_id": ident["signal_id"],
        "opportunity_id": ident["opportunity_id"],
        "generation_id": ident["generation_id"],
        "signal_plan_hash": ident["plan_hash"],
        "decision_at": row["decision"]["decision_at"],
        "outcome_state": state,
        "decisive": state in {"TP1_FIRST", "STOP_FIRST"},
        "event_at": row["decision"]["decision_at"],
    }


def test_exact_join_turning_buy_vs_control_metrics():
    activation = BASE - timedelta(minutes=1)
    turn = snapshot(1, flow_state="TURNING_BUY_AGGRESSION", rs1h=2.0)
    control = snapshot(2, flow_state="SELL_AGGRESSION", rs1h=-1.0, bos15=False)

    out = m.evaluate_forward_cohort(
        causal_snapshots=[turn, control],
        a2_outcomes=[a2(turn, mfe6=9.0), a2(control, mfe6=2.0)],
        r4_outcomes=[r4(turn, "TP1_FIRST"), r4(control, "STOP_FIRST")],
        activation_at=activation,
        evaluated_at=BASE + timedelta(hours=12),
    )
    m.validate_evaluation(out)

    assert out["joined_row_count"] == 2
    assert out["flow_state_counts"]["TURNING_BUY_AGGRESSION"] == 1
    turning = out["turning_buy_vs_control"]["TURNING_BUY_AGGRESSION"]
    ctrl = out["turning_buy_vs_control"]["NON_TURNING_BUY_CONTROL"]
    assert turning["horizons"]["6h"]["median_mfe_pct"] == 9.0
    assert turning["horizons"]["6h"]["plus_4pct_hit_rate"] == 100.0
    assert turning["horizons"]["6h"]["plus_8pct_hit_rate"] == 100.0
    assert ctrl["horizons"]["6h"]["plus_4pct_hit_rate"] == 0.0
    assert turning["r4"]["TP1_FIRST"] == 1
    assert ctrl["r4"]["STOP_FIRST"] == 1
    assert turning["plus_4pct"]["median_time_to_hit_min"] == 45.0
    assert out["decision_authority"] == "NONE"
    assert out["automatic_promotion"] is False


def test_a2_decision_timestamp_mismatch_fails_closed():
    row = snapshot(3, flow_state="BUY_AGGRESSION")
    outcome = a2(row, mfe6=5.0)
    outcome["decision"]["ready_at"] = iso(
        datetime.fromisoformat(row["decision"]["decision_at"].replace("Z", "+00:00"))
        + timedelta(seconds=1)
    )

    try:
        m.evaluate_forward_cohort(
            causal_snapshots=[row],
            a2_outcomes=[outcome],
            activation_at=BASE - timedelta(minutes=1),
            evaluated_at=BASE + timedelta(hours=12),
        )
    except ValueError as exc:
        assert "FLOW_EVALUATOR_A2_DECISION_AT_MISMATCH" in str(exc)
    else:
        raise AssertionError("timestamp mismatch must fail closed")


def test_preactivation_and_missing_a2_are_explicit_exclusions():
    pre = snapshot(
        4,
        flow_state="TURNING_BUY_AGGRESSION",
        decision=BASE - timedelta(hours=1),
    )
    missing = snapshot(5, flow_state="BUY_AGGRESSION")
    out = m.evaluate_forward_cohort(
        causal_snapshots=[pre, missing],
        a2_outcomes=[a2(pre, mfe6=6.0)],
        activation_at=BASE - timedelta(minutes=1),
        evaluated_at=BASE + timedelta(hours=12),
    )
    assert out["joined_row_count"] == 0
    assert out["exclusions"]["PRE_ACTIVATION"] == 1
    assert out["exclusions"]["A2_EXACT_OUTCOME_MISSING"] == 1


def test_conflicting_duplicate_a2_identity_fails_closed():
    row = snapshot(6, flow_state="NEUTRAL")
    one = a2(row, mfe6=4.0)
    two = copy.deepcopy(one)
    two["horizons"]["6h"]["mfe_pct"] = 7.0

    try:
        m.evaluate_forward_cohort(
            causal_snapshots=[row],
            a2_outcomes=[one, two],
            activation_at=BASE - timedelta(minutes=1),
            evaluated_at=BASE + timedelta(hours=12),
        )
    except ValueError as exc:
        assert "FLOW_EVALUATOR_A2_CONFLICTING_EXACT_IDENTITY" in str(exc)
    else:
        raise AssertionError("conflicting exact A2 identity must fail closed")


def test_review_gate_requires_30_mature_6h_rows_per_arm_and_never_promotes():
    activation = BASE - timedelta(minutes=1)
    snapshots = []
    outcomes = []
    for idx in range(10, 70):
        flow = "TURNING_BUY_AGGRESSION" if idx < 40 else "BUY_AGGRESSION"
        row = snapshot(idx, flow_state=flow)
        snapshots.append(row)
        outcomes.append(a2(row, mfe6=5.0 if idx < 40 else 3.0))

    out = m.evaluate_forward_cohort(
        causal_snapshots=snapshots,
        a2_outcomes=outcomes,
        activation_at=activation,
        evaluated_at=BASE + timedelta(hours=24),
    )
    assert out["review_gate"]["turning_buy_rows"] == 30
    assert out["review_gate"]["control_rows"] == 30
    assert out["review_gate"]["met"] is True
    assert out["review_gate"]["promotion_authorized"] is False
    assert out["status"] == "READY_FOR_RESEARCH_REVIEW"
    assert out["automatic_promotion"] is False


def test_horizon_contract_reuses_existing_a2_and_does_not_invent_2h():
    row = snapshot(80, flow_state="MIXED_UNCALIBRATED")
    out = m.evaluate_forward_cohort(
        causal_snapshots=[row],
        a2_outcomes=[a2(row, mfe6=3.0)],
        activation_at=BASE - timedelta(minutes=1),
        evaluated_at=BASE + timedelta(hours=12),
    )
    assert out["horizon_contract"]["available_reuse_first"] == [
        "1h", "3h", "6h", "12h"
    ]
    assert out["horizon_contract"]["requested_but_not_existing_a2"] == ["2h"]
    assert out["horizon_contract"]["new_2h_market_fetch_added"] is False
    assert out["new_market_request"] is False


def test_flow_authority_drift_is_rejected():
    row = snapshot(90, flow_state="BUY_AGGRESSION")
    row["spot_taker_flow_evidence"]["decision_authority"] = "BUY"

    try:
        m.evaluate_forward_cohort(
            causal_snapshots=[row],
            a2_outcomes=[a2(row, mfe6=5.0)],
            activation_at=BASE - timedelta(minutes=1),
            evaluated_at=BASE + timedelta(hours=12),
        )
    except ValueError as exc:
        assert "FLOW_EVALUATOR_FLOW_AUTHORITY_INVALID" in str(exc)
    else:
        raise AssertionError("flow authority drift must fail closed")
