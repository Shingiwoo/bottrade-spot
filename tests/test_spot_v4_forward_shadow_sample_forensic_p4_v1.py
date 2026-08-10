from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "check_spot_v4_forward_shadow_sample_p4_v1.py"
SPEC = importlib.util.spec_from_file_location("check_spot_v4_forward_shadow_sample_p4_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)

SNAPSHOT_ID = "P4F-test123"
POLICIES = [
    "PREVIOUS_MILESTONE_LOCK",
    "HALF_REACHED_R_LOCK",
    "QUARTER_REACHED_R_LOCK",
]


def frozen() -> dict:
    return {
        "schema_version": "1.0.0",
        "version": "SPOT_V4_FORWARD_PRE_ENTRY_FROZEN_SHADOW_P4_V1",
        "execution_effect": "NONE",
        "valid": True,
        "snapshot_id": SNAPSHOT_ID,
        "cohort_provenance": "FORWARD_PRE_ENTRY_FROZEN",
        "frozen_at": "2026-08-10T14:05:30+00:00",
        "symbol": "TESTUSDT",
        "generation_id": "GEN-1",
        "signal_id": "SIG-1",
        "trigger_at": "2026-08-10T14:05:00+00:00",
        "entry_reference": 100.0,
        "entry_zone": [99.5, 100.5],
        "invalid_below": 98.0,
        "canonical_tp1": 104.0,
        "p2_target_ladder": {
            "valid": True,
            "canonical_tp1_preserved": True,
            "canonical_tp1": 104.0,
            "target_count": 3,
            "target_profile": {"profile": "CONTINUATION"},
            "runner": {"eligible_shadow": True},
            "p1_fields_used": [],
            "targets": [
                {"level": 1, "price": 104.0, "kind": "CANONICAL_TP1"},
                {"level": 2, "price": 108.0},
                {"level": 3, "price": 112.0},
            ],
        },
        "policy_pack": {
            "policies": POLICIES,
            "tp1_fraction": 0.5,
            "fee_rate": 0.001,
        },
        "policy_hash": "policy-hash",
        "source_fingerprint": "source-hash",
        "outcome_fields_present_at_freeze": [],
        "p1_ranking_used": False,
        "ready_mutated": False,
        "canonical_tp1_mutated": False,
    }


def settlement(*, resolution_state: str = "WINDOW_OPEN", finalized: bool = False, scored: bool = False) -> dict:
    resolved = resolution_state in {"TP1_FIRST", "STOP_FIRST"}
    data = {
        "execution_effect": "NONE",
        "snapshot_id": SNAPSHOT_ID,
        "cohort_provenance": "FORWARD_PRE_ENTRY_FROZEN",
        "evaluated_at": "2026-08-10T15:00:00+00:00",
        "horizon_complete": False,
        "canonical_resolution": {
            "state": resolution_state,
            "resolved": resolved,
            "filled": resolution_state != "NO_FILL_YET",
            "fill_bar_index": 1 if resolution_state != "NO_FILL_YET" else None,
            "fill_price_proxy": 100.0 if resolution_state != "NO_FILL_YET" else None,
        },
        "policy_hash": "policy-hash",
        "frozen_source_fingerprint": "source-hash",
        "policies": {},
        "finalized": finalized,
        "scored": scored,
        "state": resolution_state,
        "runner_bar_scope": "STRICTLY_AFTER_CANONICAL_FILL_BAR",
    }
    if resolution_state == "STOP_FIRST":
        data["state"] = "FINAL_STOP_FIRST"
        data["finalized"] = True
        data["scored"] = True
        data["policies"] = {
            policy: {"state": "NOT_ACTIVATED_STOP_FIRST", "finalized": True}
            for policy in POLICIES
        }
    if resolution_state == "TP1_FIRST":
        data["state"] = "RUNNER_OPEN"
        data["policies"] = {policy: {"state": "WINDOW_OPEN", "finalized": False} for policy in POLICIES}
    return data


def state(tmp_path: Path, frozen_row: dict | None = None, settlement_row: dict | None = None) -> Path:
    root = tmp_path / "state"
    (root / "frozen").mkdir(parents=True)
    (root / "settlements").mkdir(parents=True)
    (root / "CUTOVER_AT").write_text("2026-08-10T14:00:17Z\n", encoding="utf-8")
    (root / "frozen" / f"{SNAPSHOT_ID}.json").write_text(json.dumps(frozen_row or frozen()), encoding="utf-8")
    (root / "settlements" / f"{SNAPSHOT_ID}.json").write_text(json.dumps(settlement_row or settlement()), encoding="utf-8")
    return root


def test_open_forward_sample_passes_forensic_verifier(tmp_path) -> None:
    report = MOD.verify_sample(state_dir=state(tmp_path), snapshot_id=SNAPSHOT_ID)
    assert report["forensic_status"] == "PASS"
    assert report["freeze_latency_minutes"] == 0.5
    assert report["p2_target_count"] == 3
    assert report["canonical_resolution_state"] == "WINDOW_OPEN"
    assert report["finalized"] is False
    assert report["fee_rate"] == 0.001
    assert report["violations"] == []


def test_tp1_runner_open_requires_strict_post_fill_scope(tmp_path) -> None:
    row = settlement(resolution_state="TP1_FIRST")
    row["runner_bar_scope"] = "WHOLE_WINDOW"
    report = MOD.verify_sample(state_dir=state(tmp_path, settlement_row=row), snapshot_id=SNAPSHOT_ID)
    assert report["forensic_status"] == "FAIL"
    assert "RUNNER_BAR_SCOPE_INVALID" in report["violations"]


def test_stop_first_must_not_activate_runner(tmp_path) -> None:
    row = settlement(resolution_state="STOP_FIRST")
    row["policies"][POLICIES[0]]["state"] = "RUNNER_LOCK_EXIT"
    report = MOD.verify_sample(state_dir=state(tmp_path, settlement_row=row), snapshot_id=SNAPSHOT_ID)
    assert report["forensic_status"] == "FAIL"
    assert "STOP_FIRST_RUNNER_ACTIVATED" in report["violations"]


def test_hash_linkage_mismatch_fails_closed(tmp_path) -> None:
    row = settlement()
    row["policy_hash"] = "different"
    row["frozen_source_fingerprint"] = "different-source"
    report = MOD.verify_sample(state_dir=state(tmp_path, settlement_row=row), snapshot_id=SNAPSHOT_ID)
    assert "POLICY_HASH_LINK_MISMATCH" in report["violations"]
    assert "SOURCE_FINGERPRINT_LINK_MISMATCH" in report["violations"]


def test_p2_or_policy_pack_mutation_fails(tmp_path) -> None:
    row = frozen()
    row["p2_target_ladder"]["targets"][0]["price"] = 105.0
    row["p2_target_ladder"]["p1_fields_used"] = ["p1_score"]
    row["policy_pack"]["fee_rate"] = 0.002
    report = MOD.verify_sample(state_dir=state(tmp_path, frozen_row=row), snapshot_id=SNAPSHOT_ID)
    assert "P2_TP1_VALUE_MISMATCH" in report["violations"]
    assert "P2_P1_FIELDS_USED" in report["violations"]
    assert "P3_FEE_RATE_MISMATCH" in report["violations"]


def test_trigger_before_cutover_or_stale_freeze_fails(tmp_path) -> None:
    row = frozen()
    row["trigger_at"] = "2026-08-10T13:59:00+00:00"
    row["frozen_at"] = "2026-08-10T14:20:00+00:00"
    report = MOD.verify_sample(state_dir=state(tmp_path, frozen_row=row), snapshot_id=SNAPSHOT_ID)
    assert "TRIGGER_BEFORE_CUTOVER" in report["violations"]
    assert "FREEZE_LATENCY_EXCEEDS_FORWARD_WINDOW" in report["violations"]
