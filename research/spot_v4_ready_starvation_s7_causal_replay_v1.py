from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from research.spot_v4_pr916_s6_causal_replay_v1 import build_report as build_pr916_s6

ROOT = Path(__file__).resolve().parents[1]
MODEL = "SPOT_V4_READY_STARVATION_S7_CAUSAL_REPLAY_V1"
SCHEMA_VERSION = "1.0.0"

S7_PATH = ROOT / "research/spot_v4_signal_entry_quality_forensic_v1/S7_old_vs_new_causal_replay_v1.json"
S9_PATH = ROOT / "research/fixtures/spot_v4_medium_swing_foundation_s9_replay_v1.json"
PR916_PATH = ROOT / "research/fixtures/spot_v4_pr916_s6_causal_replay_v1.json"

SOURCE_FILES = [
    "screener_v33/spot_v4/final_qualification_evidence_v1.py",
    "screener_v33/spot_v4/final_qualification_research_v1.py",
    "screener_v33/spot_v4/final_target_exit_plan_research_v1.py",
    "screener_v33/spot_v4/canonical_bs_plan_ready_v1.py",
    "screener_v33/spot_v4/canonical_medium_swing_admission_v1.py",
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
    "screener_v33/spot_v4/lane_entry_timing_v1.py",
]


def _load(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text())


def _sha(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _without_candidate_hashes(report: dict[str, Any]) -> dict[str, Any]:
    out = deepcopy(report)
    manifest = out.get("source_manifest")
    if isinstance(manifest, dict):
        manifest.pop("candidate_source_sha256", None)
    return out


def _row_by_bs(state: dict[str, Any], bs: int) -> dict[str, Any]:
    for row in state.get("rows") or []:
        if isinstance(row, dict) and int(row.get("bs") or -1) == bs:
            return row
    raise KeyError(bs)


def _s6_case(state: dict[str, Any], case_id: str) -> dict[str, Any]:
    for row in state.get("medium_swing_cases") or []:
        if isinstance(row, dict) and row.get("case_id") == case_id:
            return row
    raise KeyError(case_id)


def build_report() -> dict[str, Any]:
    s7 = _load(S7_PATH)
    s9 = _load(S9_PATH)
    frozen_s6 = _load(PR916_PATH)
    current_s6 = build_pr916_s6()

    s7_rows = {
        "PHA803": _row_by_bs(s7, 900000803),
        "RLC806": _row_by_bs(s7, 900000806),
        "ATOM807": _row_by_bs(s7, 900000807),
        "NOM812": _row_by_bs(s7, 900000812),
    }
    s6_cases = {
        "ATOM": _s6_case(current_s6, "MEDIUM_HEALTHY_ATOM_807"),
        "PHA": _s6_case(current_s6, "SWING_BAD_ENTRY_PHA_803"),
        "RLC": _s6_case(current_s6, "SWING_BAD_ENTRY_RLC_806"),
        "ALICE": _s6_case(current_s6, "SWING_ALICE_FRESH_REQUALIFICATION"),
        "LSK": _s6_case(current_s6, "SWING_LSK_TRUE_LATER_THESIS_FAILURE"),
    }

    historical_controls = {
        "NOM812": {
            "lane": s7_rows["NOM812"].get("lane"),
            "old_decision": (s7_rows["NOM812"].get("old") or {}).get("decision"),
            "decision_cut": (s7_rows["NOM812"].get("new") or {}).get("decision_cut_state"),
            "admission_cut": (s7_rows["NOM812"].get("new") or {}).get("admission_cut_state"),
            "admission_blocker": ((s7_rows["NOM812"].get("new") or {}).get("admission_blocker") or {}).get("reason"),
            "future_leak_free": bool(((s7_rows["NOM812"].get("new") or {}).get("decision_cut") or {}).get("future_leak_free"))
                and bool(((s7_rows["NOM812"].get("new") or {}).get("admission_cut") or {}).get("future_leak_free")),
            "interpretation": "DECISION_READY_THEN_VALID_CURRENT_STATE_RESISTANCE_WAIT_AT_ADMISSION",
        },
        "ATOM807": {
            "lane": s7_rows["ATOM807"].get("lane"),
            "old_decision": (s7_rows["ATOM807"].get("old") or {}).get("decision"),
            "decision_cut": (s7_rows["ATOM807"].get("new") or {}).get("decision_cut_state"),
            "admission_cut": (s7_rows["ATOM807"].get("new") or {}).get("admission_cut_state"),
            "canonical_admission": (s6_cases["ATOM"].get("candidate_admission") or {}).get("status"),
            "future_leak_free": s6_cases["ATOM"].get("future_outcome_used") is False,
            "interpretation": "HEALTHY_MEDIUM_REACHABILITY_CONTROL",
        },
        "PHA803": {
            "lane": s7_rows["PHA803"].get("lane"),
            "old_decision": (s7_rows["PHA803"].get("old") or {}).get("decision"),
            "new_blocker": ((s7_rows["PHA803"].get("new") or {}).get("decision_blocker") or {}).get("reason"),
            "timing_admission": (s6_cases["PHA"].get("candidate_admission") or {}).get("reason_code"),
            "future_leak_free": s6_cases["PHA"].get("future_outcome_used") is False,
            "interpretation": "VALID_WAIT_PRESERVED",
        },
        "RLC806": {
            "lane": s7_rows["RLC806"].get("lane"),
            "old_decision": (s7_rows["RLC806"].get("old") or {}).get("decision"),
            "new_blocker": ((s7_rows["RLC806"].get("new") or {}).get("decision_blocker") or {}).get("reason"),
            "timing_admission": (s6_cases["RLC"].get("candidate_admission") or {}).get("reason_code"),
            "future_leak_free": s6_cases["RLC"].get("future_outcome_used") is False,
            "interpretation": "VALID_WAIT_PRESERVED",
        },
        "ALICE": {
            "lane": "SWING",
            "g1_admission": (s6_cases["ALICE"].get("candidate_g1_admission") or {}).get("reason_code"),
            "g2_admission": (s6_cases["ALICE"].get("candidate_g2_admission") or {}).get("reason_code"),
            "future_leak_free": s6_cases["ALICE"].get("future_outcome_used") is False,
            "interpretation": "STALE_GENERATION_REJECTED_FRESH_GENERATION_ALLOWED",
        },
        "LSK": {
            "lane": "SWING",
            "admission": (s6_cases["LSK"].get("candidate_admission") or {}).get("reason_code"),
            "future_leak_free": s6_cases["LSK"].get("future_outcome_used") is False,
            "interpretation": "TERMINAL_PARENT_THESIS_REUSE_BLOCKED",
        },
    }

    required = {
        "pr916_decision_payload_parity": _without_candidate_hashes(current_s6) == _without_candidate_hashes(frozen_s6),
        "source_feature_parity_pass": bool(s7.get("source_feature_parity_pass")) and bool(s9.get("exact_entry_replay_source_parity_pass")),
        "future_leakage_zero": bool(s7.get("future_leak_free")) and bool(s9.get("future_leak_free")) and int(current_s6.get("future_leakage_count") or 0) == 0,
        "healthy_control_collapse_zero": int(current_s6.get("healthy_control_collapse_count") or 0) == 0,
        "all_wait_collapse_false": current_s6.get("all_wait_collapse") is False,
        "atom_healthy_reachable": historical_controls["ATOM807"]["canonical_admission"] == "CANONICAL_MEDIUM_SWING_ADMISSION_PASS",
        "pha_wait_preserved": historical_controls["PHA803"]["timing_admission"] == "LANE_ENTRY_TIMING_NOT_OPEN",
        "rlc_wait_preserved": historical_controls["RLC806"]["timing_admission"] == "LANE_ENTRY_TIMING_NOT_OPEN",
        "alice_exact_lineage_preserved": (
            historical_controls["ALICE"]["g1_admission"] == "STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN"
            and historical_controls["ALICE"]["g2_admission"] == "CANONICAL_MEDIUM_SWING_ADMISSION_PASS"
        ),
        "lsk_terminal_parent_preserved": historical_controls["LSK"]["admission"] == "PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED",
        "nom_revalidation_preserved": (
            historical_controls["NOM812"]["decision_cut"] == "READY"
            and historical_controls["NOM812"]["admission_cut"] == "WAIT_ACTIVE_RESISTANCE"
        ),
    }

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "verdict": "PASS_READY_STARVATION_S7_CAUSAL_REPLAY" if all(required.values()) else "FAIL_READY_STARVATION_S7_CAUSAL_REPLAY",
        "source_manifest": {
            "s7_path": str(S7_PATH.relative_to(ROOT)),
            "s7_sha256": _sha(S7_PATH),
            "s9_path": str(S9_PATH.relative_to(ROOT)),
            "s9_sha256": _sha(S9_PATH),
            "pr916_s6_frozen_path": str(PR916_PATH.relative_to(ROOT)),
            "pr916_s6_frozen_sha256": _sha(PR916_PATH),
            "candidate_source_sha256": {path: _sha(ROOT / path) for path in SOURCE_FILES},
        },
        "historical_controls": historical_controls,
        "required_outcomes": required,
        "coverage": {
            "exact_frozen_controls": ["NOM812", "ATOM807", "PHA803", "RLC806", "ALICE", "LSK"],
            "current_runtime_controls_recorded_in_session_docs": ["VTHO", "ADX", "FIL", "MEGA", "SCR", "RAY"],
            "not_claimed_without_exact_frozen_evidence": ["MEME_CURRENT"],
            "strategy_profile_authority": "RESEARCH_ANNOTATION_ONLY",
            "target_exit_research_authority": "ANNOTATION_ONLY",
            "ready_identity_strategy_profile_dependency": "REMOVED_SCHEMA_2_6_0",
        },
        "decision_logic_reads_historical_outcome": False,
        "future_source_read": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def main() -> None:
    print(json.dumps(build_report(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
