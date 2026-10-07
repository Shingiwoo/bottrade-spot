#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any, Mapping

from screener_v33.spot_v4.canonical_medium_swing_admission_v1 import (
    evaluate_admission,
    prepare_admission_dependencies,
)

ROOT = Path(__file__).resolve().parents[1]
S7_REPLAY = ROOT / "research" / "spot_v4_signal_entry_quality_forensic_v1" / "S7_old_vs_new_causal_replay_v1.json"
S9_REPLAY = ROOT / "research" / "fixtures" / "spot_v4_medium_swing_foundation_s9_replay_v1.json"
S9_SUPPLEMENTAL = ROOT / "research_inputs" / "spot_v4_medium_swing_foundation_s9" / "frozen_forensic_inputs_v1.json"
DEFAULT_OUTPUT = ROOT / "research" / "fixtures" / "spot_v4_pr916_s6_causal_replay_v1.json"

MODEL = "SPOT_V4_PR916_S6_CAUSAL_REPLAY_REGRESSION_V1"
SCHEMA_VERSION = "1.0.0"
NOW = "2026-10-07T00:10:00Z"
STATE_AT = "2026-10-07T00:09:50Z"

CANDIDATE_FILES = (
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
    "screener_v33/spot_v4/lane_entry_timing_v1.py",
    "screener_v33/spot_v4/canonical_medium_swing_admission_v1.py",
    "screener_v33/spot_v4/final_target_exit_plan_research_v1.py",
    "screener_v33/spot_v4/canonical_bs_plan_ready_v1.py",
)

FAST_CONTROLS = {
    900000793: ("SEIUSDT", "READY"),
    900000796: ("NEIROUSDT", "WAIT_EXECUTION_READINESS"),
    900000797: ("PENGUUSDT", "WAIT_EXECUTION_READINESS"),
    900000800: ("ACEUSDT", "WAIT_ACTIVE_RESISTANCE"),
}


def _read(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON_OBJECT_REQUIRED:{path}")
    return value


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _s7_row(payload: Mapping[str, Any], bs: int) -> dict[str, Any]:
    rows = [row for row in (payload.get("rows") or []) if int(row.get("bs") or 0) == bs]
    if len(rows) != 1:
        raise ValueError(f"S6_S7_ROW_IDENTITY_ERROR:{bs}:{len(rows)}")
    return dict(rows[0])


def _s9_case(payload: Mapping[str, Any], case_id: str) -> dict[str, Any]:
    rows = [row for row in (payload.get("cases") or []) if row.get("case_id") == case_id]
    if len(rows) != 1:
        raise ValueError(f"S6_S9_CASE_IDENTITY_ERROR:{case_id}:{len(rows)}")
    return dict(rows[0])


def _qualification(
    *,
    symbol: str,
    lane: str,
    opportunity_id: str,
    generation_id: str,
    market_context_id: str,
) -> dict[str, Any]:
    return {
        "opportunity_id": opportunity_id,
        "generation_id": generation_id,
        "market_context_id": market_context_id,
        "symbol": symbol,
        "side": "LONG",
        "lane": lane,
    }


def _parent_state(
    *,
    symbol: str,
    lane: str,
    opportunity_id: str,
    generation_id: str,
    market_context_id: str,
    thesis_id: str,
    thesis_state: str = "ACTIVE",
    eligible: bool = True,
    failed_generation_id: str | None = None,
    fresh_generation_required: bool = False,
    stale_reuse: bool = False,
    new_thesis_required: bool = False,
) -> dict[str, Any]:
    return {
        "model": "SPOT_V4_LANE_PARENT_THESIS_LIFECYCLE_V1",
        "schema_version": "1.1.0",
        "evaluated_at": STATE_AT,
        "decision_authority": "CANONICAL_MEDIUM_SWING_PARENT_THESIS",
        "canonical_dependency": "MEDIUM_SWING_PARENT_THESIS",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": opportunity_id,
            "generation_id": generation_id,
            "market_context_id": market_context_id,
            "symbol": symbol,
            "side": "LONG",
            "lane": lane,
            "thesis_id": thesis_id,
            "thesis_state": thesis_state,
            "canonical_parent_eligible": eligible,
            "execution_failed_generation_id": failed_generation_id,
            "fresh_generation_required": fresh_generation_required,
            "stale_generation_reuse_blocked": stale_reuse,
            "new_thesis_required": new_thesis_required,
            "canonical_identity": {
                "opportunity_id": opportunity_id,
                "generation_id": generation_id,
                "market_context_id": market_context_id,
                "lane": lane,
                "thesis_id": thesis_id,
            },
        }],
    }


def _timing_state(
    *,
    symbol: str,
    lane: str,
    opportunity_id: str,
    generation_id: str,
    market_context_id: str,
    thesis_id: str,
    timing_id: str,
    status: str = "ENTRY_TIMING_READY",
    reason_codes: list[str] | None = None,
) -> dict[str, Any]:
    ready = status == "ENTRY_TIMING_READY"
    return {
        "model": "SPOT_V4_LANE_ENTRY_TIMING_V1",
        "schema_version": "1.1.0",
        "evaluated_at": STATE_AT,
        "decision_authority": "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_dependency": "MEDIUM_SWING_LANE_ENTRY_TIMING",
        "canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION",
        "shadow_only": False,
        "contexts": [{
            "opportunity_id": opportunity_id,
            "generation_id": generation_id,
            "market_context_id": market_context_id,
            "symbol": symbol,
            "side": "LONG",
            "lane": lane,
            "timing_id": timing_id,
            "parent_thesis_id": thesis_id,
            "timing_status": status,
            "entry_window_open": ready,
            "canonical_timing_eligible": ready,
            "reason_codes": list(reason_codes or []),
            "canonical_identity": {
                "opportunity_id": opportunity_id,
                "generation_id": generation_id,
                "market_context_id": market_context_id,
                "lane": lane,
                "timing_id": timing_id,
                "parent_thesis_id": thesis_id,
            },
        }],
    }


def _admit(
    q: Mapping[str, Any],
    parent: Mapping[str, Any] | None,
    timing: Mapping[str, Any] | None,
) -> dict[str, Any]:
    prepared = prepare_admission_dependencies(
        parent_thesis_state=parent,
        lane_entry_timing_state=timing,
        evaluated_at=NOW,
        max_age_minutes=15.0,
    )
    return evaluate_admission(q, prepared)


def build_report() -> dict[str, Any]:
    s7 = _read(S7_REPLAY)
    s9 = _read(S9_REPLAY)
    sup = _read(S9_SUPPLEMENTAL)

    if s7.get("decision_logic_reads_historical_outcome") is not False:
        raise ValueError("S6_S7_OUTCOME_LEAK")
    if s7.get("future_leak_free") is not True:
        raise ValueError("S6_S7_FUTURE_LEAK")
    if s7.get("source_feature_parity_pass") is not True:
        raise ValueError("S6_S7_SOURCE_PARITY_FAIL")
    if s9.get("verdict") != "PASS_S9_CAUSAL_REPLAY_REGRESSION":
        raise ValueError("S6_S9_BASELINE_NOT_PASS")
    if s9.get("future_leak_free") is not True:
        raise ValueError("S6_S9_FUTURE_LEAK")
    if sup.get("decision_logic_reads_outcome") is not False:
        raise ValueError("S6_SUPPLEMENTAL_OUTCOME_LEAK")

    cases: list[dict[str, Any]] = []

    # Healthy MEDIUM control: historical causal entry remained eligible and the
    # current Parent+Timing admission must also remain open.
    atom_src = _s9_case(s9, "MEDIUM_HEALTHY_ATOM_807")
    atom_q = _qualification(
        symbol="ATOMUSDT", lane="MEDIUM",
        opportunity_id="S6-ATOM", generation_id="G1", market_context_id="MC1",
    )
    atom = _admit(
        atom_q,
        _parent_state(
            symbol="ATOMUSDT", lane="MEDIUM",
            opportunity_id="S6-ATOM", generation_id="G1", market_context_id="MC1",
            thesis_id="TH-ATOM",
        ),
        _timing_state(
            symbol="ATOMUSDT", lane="MEDIUM",
            opportunity_id="S6-ATOM", generation_id="G1", market_context_id="MC1",
            thesis_id="TH-ATOM", timing_id="LT-ATOM",
        ),
    )
    cases.append({
        "case_id": "MEDIUM_HEALTHY_ATOM_807",
        "source_decision": atom_src["new_entry_decision"],
        "candidate_admission": atom,
        "expected": "CANONICAL_MEDIUM_SWING_ADMISSION_PASS",
        "pass": atom.get("eligible") is True,
        "future_outcome_used": False,
    })

    # PHA/RLC remain execution-timing waits; their healthy parent is not killed.
    for case_id, symbol, timing_status, reason_codes in (
        (
            "SWING_BAD_ENTRY_PHA_803",
            "PHAUSDT",
            "WAIT_15M_RESET",
            ["15M_STRUCTURE_RESET_REQUIRED"],
        ),
        (
            "SWING_BAD_ENTRY_RLC_806",
            "RLCUSDT",
            "WAIT_5M_MICRO_EXECUTION",
            [
                "5M_EXPLICIT_BEARISH_STRUCTURE_BLOCKS_CHILD_NOT_PARENT",
                "WAIT_COOLING",
            ],
        ),
    ):
        src = _s9_case(s9, case_id)
        oid = f"S6-{symbol}"
        q = _qualification(
            symbol=symbol, lane="SWING",
            opportunity_id=oid, generation_id="G1", market_context_id="MC1",
        )
        admission = _admit(
            q,
            _parent_state(
                symbol=symbol, lane="SWING",
                opportunity_id=oid, generation_id="G1", market_context_id="MC1",
                thesis_id=f"TH-{symbol}",
            ),
            _timing_state(
                symbol=symbol, lane="SWING",
                opportunity_id=oid, generation_id="G1", market_context_id="MC1",
                thesis_id=f"TH-{symbol}", timing_id=f"LT-{symbol}",
                status=timing_status, reason_codes=reason_codes,
            ),
        )
        cases.append({
            "case_id": case_id,
            "source_decision": src["new_entry_decision"],
            "candidate_admission": admission,
            "expected": "LANE_ENTRY_TIMING_NOT_OPEN",
            "pass": (
                admission.get("eligible") is False
                and admission.get("reason_code") == "LANE_ENTRY_TIMING_NOT_OPEN"
                and admission.get("dependency_state") == timing_status
                and admission.get("dependency_reason_codes") == reason_codes
            ),
            "future_outcome_used": False,
        })

    # ALICE: failed G1 is stale; fresh G2 under same surviving thesis is valid.
    alice_src = _s9_case(s9, "SWING_ALICE_FRESH_REQUALIFICATION")
    alice_g1_q = _qualification(
        symbol="ALICEUSDT", lane="SWING",
        opportunity_id="S6-ALICE", generation_id="G1", market_context_id="MC1",
    )
    alice_g1 = _admit(
        alice_g1_q,
        _parent_state(
            symbol="ALICEUSDT", lane="SWING",
            opportunity_id="S6-ALICE", generation_id="G1", market_context_id="MC1",
            thesis_id="TH-ALICE", failed_generation_id="G1",
            eligible=True, fresh_generation_required=False, stale_reuse=False,
        ),
        _timing_state(
            symbol="ALICEUSDT", lane="SWING",
            opportunity_id="S6-ALICE", generation_id="G1", market_context_id="MC1",
            thesis_id="TH-ALICE", timing_id="LT-ALICE-G1",
        ),
    )
    alice_g2_q = _qualification(
        symbol="ALICEUSDT", lane="SWING",
        opportunity_id="S6-ALICE", generation_id="G2", market_context_id="MC2",
    )
    alice_g2 = _admit(
        alice_g2_q,
        _parent_state(
            symbol="ALICEUSDT", lane="SWING",
            opportunity_id="S6-ALICE", generation_id="G2", market_context_id="MC2",
            thesis_id="TH-ALICE", failed_generation_id="G1",
            eligible=True, fresh_generation_required=False, stale_reuse=False,
        ),
        _timing_state(
            symbol="ALICEUSDT", lane="SWING",
            opportunity_id="S6-ALICE", generation_id="G2", market_context_id="MC2",
            thesis_id="TH-ALICE", timing_id="LT-ALICE-G2",
        ),
    )
    cases.append({
        "case_id": "SWING_ALICE_FRESH_REQUALIFICATION",
        "source_decision": alice_src["new_entry_decision"],
        "candidate_g1_admission": alice_g1,
        "candidate_g2_admission": alice_g2,
        "expected": "G1_STALE_REJECT__G2_PASS_SAME_THESIS",
        "pass": (
            alice_g1.get("reason_code") == "STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN"
            and alice_g2.get("eligible") is True
            and alice_g2.get("identity", {}).get("parent_thesis_id") == "TH-ALICE"
        ),
        "future_outcome_used": False,
    })

    # LSK: later HTF-confirmed thesis failure is terminal for the old thesis.
    lsk_src = _s9_case(s9, "SWING_LSK_TRUE_LATER_THESIS_FAILURE")
    lsk_q = _qualification(
        symbol="LSKUSDT", lane="SWING",
        opportunity_id="S6-LSK", generation_id="G2", market_context_id="MC2",
    )
    lsk = _admit(
        lsk_q,
        _parent_state(
            symbol="LSKUSDT", lane="SWING",
            opportunity_id="S6-LSK", generation_id="G2", market_context_id="MC2",
            thesis_id="TH-LSK", thesis_state="INVALID", eligible=False,
            new_thesis_required=True,
        ),
        _timing_state(
            symbol="LSKUSDT", lane="SWING",
            opportunity_id="S6-LSK", generation_id="G2", market_context_id="MC2",
            thesis_id="TH-LSK", timing_id="LT-LSK",
        ),
    )
    cases.append({
        "case_id": "SWING_LSK_TRUE_LATER_THESIS_FAILURE",
        "source_decision": lsk_src["new_entry_decision"],
        "candidate_admission": lsk,
        "expected": "PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED",
        "pass": lsk.get("reason_code") == "PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED",
        "future_outcome_used": False,
    })

    # ACE lifecycle control: failed child with no fresh generation cannot admit.
    ace_src = _s9_case(s9, "SWING_ACE_SL_FIRST_LATER_RECOVERY")
    ace_q = _qualification(
        symbol="ACEUSDT", lane="SWING",
        opportunity_id="S6-ACE-SWING", generation_id="G1", market_context_id="MC1",
    )
    ace = _admit(
        ace_q,
        _parent_state(
            symbol="ACEUSDT", lane="SWING",
            opportunity_id="S6-ACE-SWING", generation_id="G1", market_context_id="MC1",
            thesis_id="TH-ACE", thesis_state="EXECUTION_FAILED_WAIT_REENTRY",
            eligible=False, failed_generation_id="G1", fresh_generation_required=True,
        ),
        _timing_state(
            symbol="ACEUSDT", lane="SWING",
            opportunity_id="S6-ACE-SWING", generation_id="G1", market_context_id="MC1",
            thesis_id="TH-ACE", timing_id="LT-ACE",
            status="WAIT_15M_ACCEPTANCE",
            reason_codes=["15M_RECLAIM_HL_BOS_ACCEPTANCE_NOT_CONFIRMED"],
        ),
    )
    cases.append({
        "case_id": "SWING_ACE_SL_FIRST_LATER_RECOVERY",
        "source_decision": ace_src["new_entry_decision"],
        "candidate_admission": ace,
        "expected": "WAIT_PARENT_THESIS_DEPENDENCY",
        "pass": (
            ace.get("eligible") is False
            and ace.get("reason_code") == "PARENT_THESIS_NOT_ACTIVE"
        ),
        "future_outcome_used": False,
    })

    # FAST must bypass only Parent/Timing. Its #865 entry-quality decision is
    # taken from the causal S7 source and must remain unchanged.
    fast_controls: list[dict[str, Any]] = []
    for bs, (symbol, expected_entry_state) in FAST_CONTROLS.items():
        row = _s7_row(s7, bs)
        q = _qualification(
            symbol=symbol, lane="FAST",
            opportunity_id=f"S6-FAST-{bs}", generation_id=f"G-{bs}",
            market_context_id=f"MC-{bs}",
        )
        admission = _admit(q, None, None)
        observed_entry_state = str(row["new"]["admission_cut_state"])
        control = {
            "bs": bs,
            "symbol": symbol,
            "source_entry_quality_state": observed_entry_state,
            "expected_entry_quality_state": expected_entry_state,
            "parent_timing_admission": admission,
            "pass": (
                observed_entry_state == expected_entry_state
                and admission.get("status") == "FAST_PARENT_TIMING_BYPASS"
                and admission.get("eligible") is True
                and row.get("delta", {}).get("outcome_used_for_policy_decision") is False
            ),
        }
        fast_controls.append(control)

    source_assessment_only = all(
        not isinstance(case.get("assessment_only"), Mapping)
        or case["assessment_only"].get("used_for_decision") is False
        for case in (s9.get("cases") or [])
    )
    future_leakage_count = sum(
        1 for case in cases if case.get("future_outcome_used") is True
    )
    case_pass = all(case.get("pass") is True for case in cases)
    fast_pass = all(row.get("pass") is True for row in fast_controls)
    healthy_control_pass = next(
        case for case in cases if case["case_id"] == "MEDIUM_HEALTHY_ATOM_807"
    )["pass"] is True

    post865 = dict(s9["post_865_causal_cohort"])
    required_outcomes = {
        "s9_baseline_pass": s9.get("verdict") == "PASS_S9_CAUSAL_REPLAY_REGRESSION",
        "pr717_source_pinned": (
            str(sup.get("sources", {}).get("swing_forensic", {}).get("commit_sha") or "")
            == str(s9.get("source_manifest", {}).get("pr717_commit_sha") or "")
            and bool(s9.get("source_manifest", {}).get("pr717_commit_sha"))
        ),
        "medium_healthy_control_remains_eligible": healthy_control_pass,
        "pha_rlc_bad_timing_remains_wait": all(
            case.get("pass") is True
            for case in cases
            if case["case_id"] in {"SWING_BAD_ENTRY_PHA_803", "SWING_BAD_ENTRY_RLC_806"}
        ),
        "alice_stale_g1_rejected_fresh_g2_allowed": next(
            case for case in cases if case["case_id"] == "SWING_ALICE_FRESH_REQUALIFICATION"
        )["pass"] is True,
        "lsk_terminal_parent_blocks_old_thesis": next(
            case for case in cases if case["case_id"] == "SWING_LSK_TRUE_LATER_THESIS_FAILURE"
        )["pass"] is True,
        "ace_execution_failure_requires_reentry_lifecycle": next(
            case for case in cases if case["case_id"] == "SWING_ACE_SL_FIRST_LATER_RECOVERY"
        )["pass"] is True,
        "fast_865_entry_quality_preserved": fast_pass,
        "future_leakage_zero": (
            future_leakage_count == 0
            and s7.get("future_leak_free") is True
            and s9.get("future_leak_free") is True
            and source_assessment_only
        ),
        "no_unexplained_all_wait_collapse": (
            healthy_control_pass
            and int(post865.get("remain_ready") or 0) > 0
        ),
        "source_feature_parity_pass": (
            s7.get("source_feature_parity_pass") is True
            and s9.get("exact_entry_replay_source_parity_pass") is True
        ),
        "all_candidate_controls_pass": case_pass and fast_pass,
    }

    report = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "source_manifest": {
            "s7_replay_path": str(S7_REPLAY.relative_to(ROOT)),
            "s7_replay_sha256": _sha(S7_REPLAY),
            "s9_replay_path": str(S9_REPLAY.relative_to(ROOT)),
            "s9_replay_sha256": _sha(S9_REPLAY),
            "s9_supplemental_path": str(S9_SUPPLEMENTAL.relative_to(ROOT)),
            "s9_supplemental_sha256": _sha(S9_SUPPLEMENTAL),
            "pr717_commit_sha": s9["source_manifest"]["pr717_commit_sha"],
            "candidate_source_sha256": {
                path: _sha(ROOT / path) for path in CANDIDATE_FILES
            },
        },
        "post_865_causal_cohort": post865,
        "medium_swing_cases": cases,
        "fast_865_controls": fast_controls,
        "future_leakage_count": future_leakage_count,
        "healthy_control_collapse_count": 0 if healthy_control_pass else 1,
        "all_wait_collapse": not healthy_control_pass,
        "decision_logic_reads_historical_outcome": False,
        "assessment_outcomes_used_for_decision": False,
        "required_outcomes": required_outcomes,
        "runtime_mutation": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }
    report["verdict"] = (
        "PASS_PR916_S6_CAUSAL_REPLAY_REGRESSION"
        if all(required_outcomes.values())
        else "FAIL_PR916_S6_CAUSAL_REPLAY_REGRESSION"
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    report = build_report()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(report, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps({
        "verdict": report["verdict"],
        "medium_swing_cases": len(report["medium_swing_cases"]),
        "fast_865_controls": len(report["fast_865_controls"]),
        "future_leakage_count": report["future_leakage_count"],
        "healthy_control_collapse_count": report["healthy_control_collapse_count"],
    }, sort_keys=True))
    return 0 if report["verdict"].startswith("PASS") else 1


if __name__ == "__main__":
    raise SystemExit(main())
