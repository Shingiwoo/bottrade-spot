"""Source-only, **non-promoting** historic/current S7 provenance attestation.

QA helper in the existing S7 replay sector. Deliberately cannot issue a
successor approval, make the original frozen test green, or mutate artifacts.
Historical checkout and candidate checkout must be separate working trees.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

FROZEN_FIXTURE = "research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json"
PR916_FIXTURE = "research/fixtures/spot_v4_pr916_s6_causal_replay_v1.json"
MUTATION_FLAGS = ("ready_mutation", "paper_mutation", "telegram_mutation", "be_mutation", "live_order_change", "future_source_read", "decision_logic_reads_historical_outcome")
SOURCE_SET = (
    "screener_v33/spot_v4/final_qualification_evidence_v1.py",
    "screener_v33/spot_v4/final_qualification_research_v1.py",
    "screener_v33/spot_v4/final_target_exit_plan_research_v1.py",
    "screener_v33/spot_v4/canonical_bs_plan_ready_v1.py",
    "screener_v33/spot_v4/canonical_medium_swing_admission_v1.py",
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
    "screener_v33/spot_v4/lane_entry_timing_v1.py",
)


def _sha(path: Path) -> str:
    return sha256(path.read_bytes()).hexdigest()


def _load(path: Path):
    return json.loads(path.read_text())


def _git_head(directory: Path) -> str:
    return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=directory, text=True, timeout=6).strip()


def _build_report(directory: Path):
    # Hermetic module lookup for the selected tree; no cross-tree imports.
    env = dict(os.environ)
    env["PYTHONPATH"] = str(directory) + os.pathsep + env.get("PYTHONPATH", "")
    process = subprocess.run(
        [sys.executable, "-c", "import json;from research.spot_v4_ready_starvation_s7_causal_replay_v1 import build_report;print(json.dumps(build_report(),sort_keys=True))"],
        cwd=directory, env=env, text=True, capture_output=True, check=True, timeout=30,
    )
    return json.loads(process.stdout)


def audit(frozen: Path, current: Path):
    if frozen.resolve() == current.resolve():
        raise ValueError("HISTORICAL_AND_CANDIDATE_TREE_MUST_BE_SEPARATE")
    historic = _load(frozen / FROZEN_FIXTURE)
    current_historical_fixture = _load(current / FROZEN_FIXTURE)
    frozen_report = _build_report(frozen)
    current_report = _build_report(current)
    frozen_manifest = historic["source_manifest"]
    generated_manifest = current_report["source_manifest"]
    original_pr916 = _load(frozen / PR916_FIXTURE)
    present_pr916 = _load(current / PR916_FIXTURE)
    original_decision = dict(original_pr916)
    present_decision = dict(present_pr916)
    # PR916 S6 fixture supports its own source hashes; the nonmanifest decision
    # payload must be compared completely, without hiding actual result fields.
    for d in (original_decision, present_decision):
        # The S6 source hashes live under source_manifest, not at top level.
        manifest = dict(d.get("source_manifest") or {})
        manifest.pop("candidate_source_sha256", None)
        d["source_manifest"] = manifest
    current_outcomes = dict(current_report)
    historic_outcomes = dict(historic)
    current_outcomes.pop("source_manifest", None)
    historic_outcomes.pop("source_manifest", None)
    changed = []
    source_rows = []
    for path in SOURCE_SET:
        original = _sha(frozen / path)
        present = _sha(current / path)
        frozen_expected = frozen_manifest["candidate_source_sha256"][path]
        current_reported = generated_manifest["candidate_source_sha256"][path]
        exact = original == present
        if not exact:
            changed.append(path)
        source_rows.append({"path": path, "frozen_sha256": original, "current_sha256": present,
                            "frozen_manifest_match": original == frozen_expected,
                            "current_manifest_match": present == current_reported,
                            "unchanged": exact})
    non_source_manifest_frozen = {k: v for k, v in frozen_manifest.items() if k not in {"candidate_source_sha256", "pr916_s6_frozen_sha256"}}
    non_source_manifest_current = {k: v for k, v in generated_manifest.items() if k not in {"candidate_source_sha256", "pr916_s6_frozen_sha256"}}
    original_pr916_hash = _sha(frozen / PR916_FIXTURE)
    current_pr916_hash = _sha(current / PR916_FIXTURE)
    checks = {
        "historical_s7_fixture_unchanged": historic == current_historical_fixture,
        "historical_freeze_replay_exact": frozen_report == historic,
        "historic_source_manifest_matches_exact_git_tree": all(r["frozen_manifest_match"] for r in source_rows),
        "current_source_manifest_matches_exact_git_tree": all(r["current_manifest_match"] for r in source_rows),
        "pr916_original_frozen_manifest_parity": original_pr916_hash == frozen_manifest["pr916_s6_frozen_sha256"],
        "pr916_current_report_manifest_parity": current_pr916_hash == generated_manifest["pr916_s6_frozen_sha256"],
        "pr916_decision_payload_parity": original_decision == present_decision,
        "full_non_manifest_s7_outcome_parity": current_outcomes == historic_outcomes,
        "all_required_current_controls_true": all(current_report.get("required_outcomes", {}).values())
                                         and len(current_report.get("required_outcomes", {})) == 11,
        "no_mutating_or_future_reading_replay": all(current_report.get(k) is False for k in MUTATION_FLAGS)
                                            and all(frozen_report.get(k) is False for k in MUTATION_FLAGS),
        "unmodified_non_source_manifest": non_source_manifest_frozen == non_source_manifest_current,
    }
    if not all(checks.values()):
        verdict = "QA_INTEGRITY_FAILURE"
    elif not changed and original_pr916_hash == current_pr916_hash:
        verdict = "HISTORICALLY_IDENTICAL_SOURCE_NO_SUCCESSOR_REQUIRED"
    else:
        verdict = "VALID_HISTORICAL_FREEZE_CURRENT_PROVENANCE_DIFF_HOLDOUT_REQUIRED"
    return {
        "audit_model": "SPOT_V4_P8_S29_S7_DUAL_TREE_SOURCE_PROVENANCE_QA_ONLY",
        "evaluated_utc": datetime.now(timezone.utc).isoformat(),
        "frozen_git_sha": _git_head(frozen),
        "candidate_git_sha": _git_head(current),
        "historical_frozen_fixture_sha256": _sha(frozen / FROZEN_FIXTURE),
        "current_frozen_fixture_sha256": _sha(current / FROZEN_FIXTURE),
        "original_pr916_sha256": original_pr916_hash,
        "current_pr916_sha256": current_pr916_hash,
        "source_rows": source_rows,
        "changed_source_paths": changed,
        "required_outcomes": current_report.get("required_outcomes", {}),
        "checks": checks,
        "verdict": verdict,
        "holdout_status": "NOT_PERFORMED_NOT_AUTHORIZED",
        "successor_status": "NOT_CREATED_NOT_APPROVED",
        "release_gate": "BLOCKED_PENDING_APPROVED_INDEPENDENT_HOLDOUT_AND_FROZEN_S7_REVIEW",
        "ready_mutation": False,
        "paper_mutation": False,
        "be_mutation": False,
        "telegram_mutation": False,
        "live_order_change": False,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Compare exact S7 freeze and current source without promoting successor")
    parser.add_argument("--frozen-root", type=Path, required=True)
    parser.add_argument("--candidate-root", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, help="QA-only receipt path; no production file mutations")
    args = parser.parse_args(argv)
    try:
        result = audit(args.frozen_root, args.candidate_root)
    except (OSError, ValueError, KeyError, TypeError, json.JSONDecodeError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as e:
        result = {"verdict": "QA_INTEGRITY_FAILURE", "reason": type(e).__name__,
                  "holdout_status": "NOT_PERFORMED_NOT_AUTHORIZED",
                  "release_gate": "BLOCKED"}
    serialized = json.dumps(result, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
    if args.receipt:
        args.receipt.parent.mkdir(parents=True, exist_ok=True)
        args.receipt.write_text(serialized)
    print(serialized)
    # This script deliberately never reports approval of P8 release/holdout.
    return 3 if result["verdict"] == "QA_INTEGRITY_FAILURE" else 2


if __name__ == "__main__":
    raise SystemExit(main())
