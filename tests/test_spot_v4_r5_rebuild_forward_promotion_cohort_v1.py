from __future__ import annotations

import importlib.util
import json
import sys
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_r5_rebuild_forward_promotion_cohort_v1.py"
SPEC = importlib.util.spec_from_file_location("r5", P)
assert SPEC and SPEC.loader
M = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = M
SPEC.loader.exec_module(M)


def r41_reg(*, sid="BSP-1", cell="FAST_BREAKOUT", strategy="BREAKOUT",
            decision="2026-09-28T03:30:00Z", eligible=True,
            semantics=True, profile_id="FAST_EXPLOSIVE", profile_ok=True):
    row = {
        "model": "SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1",
        "schema_version": "1.0.0",
        "status": "EXACT_EVALUATION_PLAN_FROZEN",
        "registered_at": "2026-09-28T03:31:00Z",
        "activated_at": "2026-09-28T03:27:42.367754Z",
        "signal_id": sid,
        "symbol": sid.replace("BSP-", "") + "USDT",
        "decision_at": decision,
        "signal_plan_hash": "PLAN-" + sid,
        "origin_event_id": "O-" + sid,
        "opportunity_id": "UO-" + sid,
        "generation_id": "UG-" + sid,
        "generation_instance_id": "GI-" + sid,
        "market_context_id": "MC-" + sid,
        "entry_plan_id": "EP-" + sid,
        "owner_cell": cell,
        "owner_lane": cell.split("_", 1)[0],
        "canonical_lane": cell.split("_", 1)[0],
        "origin_primary_strategy": strategy,
        "promotion_semantics_eligible": semantics,
        "target_count": 3,
        "target_ladder_sha256": "TARGET-" + sid,
        "r4_promotion_cohort_eligible": eligible,
        "r5_cohort_eligible": eligible,
        "r5_cohort_reason": (
            "POST_R4_1_ACTIVATION_EXACT_EVALUATION_PLAN"
            if eligible else "PRE_R4_1_ACTIVATION_VALIDATION_ONLY"
        ),
        "profile": {
            "profile_id": profile_id,
            "profile_evaluation_eligible": profile_ok,
            "profile_snapshot_sha256": "PROFILE-" + sid,
        },
        "network_fetch_by_r4_1": False,
    }
    row["registration_sha256"] = M.digest(row)
    return row


def eval_row(reg, *, outcome="WAIT_MATURITY", parity="PASS_WAIT_BOTH_NONTERMINAL",
             highest=0, profile_id=None, horizon=None):
    row = {
        "model": "SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1",
        "schema_version": "1.0.0",
        "observed_at": "2026-09-28T04:00:00Z",
        "identity": {
            "signal_id": reg["signal_id"],
            "signal_plan_hash": reg["signal_plan_hash"],
            "origin_event_id": reg["origin_event_id"],
            "opportunity_id": reg["opportunity_id"],
            "generation_id": reg["generation_id"],
            "generation_instance_id": reg["generation_instance_id"],
            "market_context_id": reg["market_context_id"],
            "entry_plan_id": reg["entry_plan_id"],
        },
        "strategy": {
            "owner_cell": reg["owner_cell"],
            "origin_primary_strategy": reg["origin_primary_strategy"],
            "owner_lane": reg["owner_lane"],
            "promotion_semantics_eligible": reg["promotion_semantics_eligible"],
        },
        "profile": {
            "profile_id": profile_id if profile_id is not None else reg["profile"]["profile_id"],
            "profile_evaluation_eligible": reg["profile"]["profile_evaluation_eligible"],
        },
        "first_edge": {
            "outcome": outcome,
            "event_at": "2026-09-28T03:45:59.999Z" if outcome != "WAIT_MATURITY" else None,
            "decisive": outcome in {"TP1_FIRST", "STOP_FIRST"},
            "reason": "TEST",
            "r4_parity": parity,
        },
        "target_depth": {
            "state": "COLLECTING",
            "terminal": False,
            "terminal_reason": None,
            "terminal_at": None,
            "ambiguous": outcome == "AMBIGUOUS",
            "highest_tp_hit": highest,
            "target_leader": f"TP{highest}" if highest else None,
            "highest_target_return_pct": float(highest * 4) if highest else None,
            "target_hits": [],
            "later_invalidation_at": None,
            "mfe_pct_until_depth_terminal_or_latest": 7.0,
            "mae_pct_until_depth_terminal_or_latest": -1.0,
        },
        "multi_horizon": {
            "a2_status": "A2_EXACT_IDENTITY_PASS",
            "horizons": horizon or {},
            "thresholds": {},
            "seven_day_complete": False,
        },
        "cohort": {
            "r4_promotion_cohort_eligible": reg["r4_promotion_cohort_eligible"],
            "r5_cohort_eligible": reg["r5_cohort_eligible"],
            "r5_cohort_reason": reg["r5_cohort_reason"],
            "profile_evaluation_eligible": reg["profile"]["profile_evaluation_eligible"],
            "historical_rows_count_as_forward_promotion_evidence": False,
        },
    }
    row["row_sha256"] = M.digest(row)
    return row


def test_member_freeze_uses_registration_only():
    reg = r41_reg()
    member = M.freeze_member(
        reg,
        captured_at=M.parse_dt("2026-09-28T03:31:00Z"),
        cutover_at=M.parse_dt("2026-09-28T03:27:42.367754Z"),
    )
    assert member["status"] == "R5_MEMBER_FROZEN"
    assert member["membership_reads_outcome"] is False
    assert member["owner_cell"] == "FAST_BREAKOUT"


def test_pre_cutover_or_ineligible_registration_rejected():
    reg = r41_reg(eligible=False, decision="2026-09-28T03:20:00Z")
    try:
        M.freeze_member(
            reg,
            captured_at=M.parse_dt("2026-09-28T03:31:00Z"),
            cutover_at=M.parse_dt("2026-09-28T03:27:42.367754Z"),
        )
    except RuntimeError as exc:
        assert "R5_ELIGIBILITY_FALSE" in str(exc)
    else:
        raise AssertionError("expected membership rejection")


def test_source_lag_is_non_decisive_not_integrity_failure():
    reg = r41_reg()
    member = M.freeze_member(reg, captured_at=M.parse_dt("2026-09-28T03:31:00Z"),
                             cutover_at=M.parse_dt("2026-09-28T03:27:42.367754Z"))
    row = eval_row(reg, outcome="WAIT_MATURITY", parity="WAIT_A2_SOURCE_LAG")
    obs = M.classify_observation(member, row)
    assert obs["state"] == "WAIT_SOURCE_SYNC"
    assert obs["decisive"] is False
    assert obs["integrity_errors"] == []


def test_decisive_requires_r4_r41_parity_pass():
    reg = r41_reg()
    member = M.freeze_member(reg, captured_at=M.parse_dt("2026-09-28T03:31:00Z"),
                             cutover_at=M.parse_dt("2026-09-28T03:27:42.367754Z"))
    good = M.classify_observation(member, eval_row(reg, outcome="TP1_FIRST", parity="PASS"))
    assert good["state"] == "TP1_FIRST" and good["decisive"] is True
    bad = M.classify_observation(member, eval_row(reg, outcome="TP1_FIRST", parity="FAIL"))
    assert bad["state"] == "INTEGRITY_ERROR" and bad["decisive"] is False


def test_gate_is_30_decisive_and_65pct():
    rows = []
    for i in range(30):
        rows.append({
            "state": "TP1_FIRST" if i < 20 else "STOP_FIRST",
            "decisive": True,
            "promotion_semantics_eligible": True,
            "highest_tp_hit": 2 if i < 12 else 1,
            "multi_horizon": {},
        })
    out = M.gate_row(rows)
    assert out["promotion_gate_decisive_count"] == 30
    assert out["tp1_first_rate_pct_decisive"] > 65
    assert out["gate_pass"] is True
    assert out["gate_status"] == "REVIEW_GATE_MET_NO_AUTOMATIC_PROMOTION"


def test_semantics_block_prevents_gate_even_with_good_outcomes():
    rows = [{
        "state": "TP1_FIRST",
        "decisive": True,
        "promotion_semantics_eligible": False,
        "highest_tp_hit": 3,
        "multi_horizon": {},
    } for _ in range(30)]
    out = M.gate_row(rows)
    assert out["gate_pass"] is False
    assert out["gate_status"] == "WAIT_STRATEGY_SEMANTICS"
    assert out["promotion_gate_decisive_count"] == 0


def test_target_leader_and_conversion_are_aggregated():
    rows = [
        {"state":"TP1_FIRST","decisive":True,"promotion_semantics_eligible":True,"highest_tp_hit":3,"multi_horizon":{}},
        {"state":"TP1_FIRST","decisive":True,"promotion_semantics_eligible":True,"highest_tp_hit":2,"multi_horizon":{}},
        {"state":"TP1_FIRST","decisive":True,"promotion_semantics_eligible":True,"highest_tp_hit":1,"multi_horizon":{}},
    ]
    out = M.gate_row(rows)
    assert out["tp_reach_counts"]["TP1"] == 3
    assert out["tp_reach_counts"]["TP2"] == 2
    assert out["tp_reach_counts"]["TP3"] == 1
    assert out["tp_conversion_from_tp1_pct"]["TP2"] == 66.666667


def test_profile_summary_is_observational_only():
    rows = [
        {"state":"TP1_FIRST","decisive":True,"highest_tp_hit":3},
        {"state":"STOP_FIRST","decisive":True,"highest_tp_hit":0},
    ]
    out = M.profile_summary(rows)
    assert out["decisive_count"] == 2
    assert out["tp1_first_rate_pct_decisive"] == 50.0
    assert out["promotion_authority"] is False


def test_horizon_medians_use_only_mature_complete():
    rows = [
        {
            "state":"TP1_FIRST","decisive":True,"promotion_semantics_eligible":True,"highest_tp_hit":1,
            "multi_horizon":{"horizons":{"1h":{"state":"MATURE_COMPLETE","data_complete":True,"mfe_pct":10,"mae_pct":-2,"close_return_pct":4}}},
        },
        {
            "state":"TP1_FIRST","decisive":True,"promotion_semantics_eligible":True,"highest_tp_hit":1,
            "multi_horizon":{"horizons":{"1h":{"state":"MATURE_COMPLETE","data_complete":True,"mfe_pct":20,"mae_pct":-4,"close_return_pct":8}}},
        },
        {
            "state":"TP1_FIRST","decisive":True,"promotion_semantics_eligible":True,"highest_tp_hit":1,
            "multi_horizon":{"horizons":{"1h":{"state":"PARTIAL","data_complete":False,"mfe_pct":99,"mae_pct":-99,"close_return_pct":99}}},
        },
    ]
    out = M.gate_row(rows)
    assert out["multi_horizon"]["1h"]["mature_complete_count"] == 2
    assert out["multi_horizon"]["1h"]["median_mfe_pct"] == 15.0
    assert out["multi_horizon"]["1h"]["median_mae_pct"] == -3.0


def test_eval_hash_mismatch_never_counts():
    reg = r41_reg()
    member = M.freeze_member(reg, captured_at=M.parse_dt("2026-09-28T03:31:00Z"),
                             cutover_at=M.parse_dt("2026-09-28T03:27:42.367754Z"))
    row = eval_row(reg, outcome="TP1_FIRST", parity="PASS")
    row["row_sha256"] = "bad"
    obs = M.classify_observation(member, row)
    assert obs["state"] == "INTEGRITY_ERROR"
    assert obs["decisive"] is False


def test_review_matrix_contains_all_14_cells():
    assert len(M.REVIEW_CELLS) == 14
    assert "FAST_PULLBACK" in M.REVIEW_CELLS
    assert "MEDIUM_TREND_FOLLOWING" in M.REVIEW_CELLS
    assert "SWING_REVERSAL_RECLAIM" in M.REVIEW_CELLS


def test_outcome_change_cannot_change_member_identity():
    reg = r41_reg()
    a = M.freeze_member(reg, captured_at=M.parse_dt("2026-09-28T03:31:00Z"),
                        cutover_at=M.parse_dt("2026-09-28T03:27:42.367754Z"))
    b = M.freeze_member(reg, captured_at=M.parse_dt("2026-09-28T03:31:00Z"),
                        cutover_at=M.parse_dt("2026-09-28T03:27:42.367754Z"))
    assert a["membership_sha256"] == b["membership_sha256"]


def test_no_automatic_promotion_or_mutation():
    assert M.DECISION_AUTHORITY == "NONE"
    assert M.EXECUTION_EFFECT == "NONE"
    assert M.SAFETY["automatic_promotion"] is False
    assert M.SAFETY["historical_backfill"] is False
    assert all(
        M.SAFETY[key] is False
        for key in (
            "production_mutation","strategy_mutation","profile_mutation","target_mutation",
            "ready_mutation","paper_mutation","telegram_mutation","be_mutation","live_order_change"
        )
    )


def dump(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def test_run_empty_cohort_is_valid_and_preserves_cutover(tmp_path):
    r41 = tmp_path / "r41"
    dump(r41 / "state.json", {
        "model":"SPOT_V4_R4_1_TARGET_DEPTH_PROFILE_EVIDENCE_V1",
        "activated_at":"2026-09-28T03:27:42.367754Z",
    })
    (r41 / "registrations").mkdir()
    (r41 / "evaluation_dataset.jsonl").write_text("", encoding="utf-8")
    out = M.run_once(
        r41_root=r41,
        state_root=tmp_path / "r5",
        now=M.parse_dt("2026-09-28T04:00:00Z"),
    )
    assert out["status"] == "PASS_R5_COHORT"
    assert out["member_count"] == 0
    assert out["cohort_cutover_at"] == "2026-09-28T03:27:42.367754Z"
    assert out["cells_passing_frozen_gate"] == []
