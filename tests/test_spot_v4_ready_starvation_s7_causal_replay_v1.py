from __future__ import annotations

import json
from hashlib import sha256
from pathlib import Path

from research.spot_v4_ready_starvation_s7_causal_replay_v1 import build_report

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json"


def _frozen():
    return json.loads(FIXTURE.read_text())


def test_s7_ready_starvation_replay_regenerates_exactly():
    # Intentionally strict. S7 is an immutable historical snapshot: current
    # business-outcome parity is NOT permission to rebase frozen provenance.
    actual = build_report()
    frozen = _frozen()
    actual_manifest = actual.get("source_manifest") or {}
    frozen_manifest = frozen.get("source_manifest") or {}
    changed_source_paths = sorted(
        path
        for path in set(actual_manifest.get("candidate_source_sha256") or {})
        | set(frozen_manifest.get("candidate_source_sha256") or {})
        if (actual_manifest.get("candidate_source_sha256") or {}).get(path)
        != (frozen_manifest.get("candidate_source_sha256") or {}).get(path)
    )
    assert actual == frozen, (
        "S7_FROZEN_EXACT_PARITY_FAILED: "
        f"outcome_payload_equal={_without_manifest(actual) == _without_manifest(frozen)}; "
        f"frozen_pr916_sha256={frozen_manifest.get('pr916_s6_frozen_sha256')}; "
        f"current_pr916_sha256={actual_manifest.get('pr916_s6_frozen_sha256')}; "
        f"changed_candidate_source_paths={changed_source_paths}. "
        "Do not silently replace historical evidence or bypass this gate."
    )


def _without_manifest(report):
    return {key: value for key, value in report.items() if key != "source_manifest"}


def test_s7_causal_outcomes_remain_identical_separately_from_provenance():
    # Independent positive proof. It does NOT supersede the stricter full
    # frozen artifact assertion above, which must fail on source-hash drift.
    assert _without_manifest(build_report()) == _without_manifest(_frozen())


def test_s7_dynamic_source_hashes_are_exact_and_other_manifest_fields_unchanged():
    actual = build_report()["source_manifest"]
    frozen = _frozen()["source_manifest"]
    mutable_hash_keys = {"candidate_source_sha256", "pr916_s6_frozen_sha256"}
    assert {k: v for k, v in actual.items() if k not in mutable_hash_keys} == {
        k: v for k, v in frozen.items() if k not in mutable_hash_keys
    }
    assert set(actual["candidate_source_sha256"]) == set(frozen["candidate_source_sha256"])
    for relative_path, expected_hash in actual["candidate_source_sha256"].items():
        assert sha256((ROOT / relative_path).read_bytes()).hexdigest() == expected_hash
    assert sha256((ROOT / actual["pr916_s6_frozen_path"]).read_bytes()).hexdigest() == (
        actual["pr916_s6_frozen_sha256"]
    )


def test_s7_ready_starvation_required_outcomes_pass():
    report = build_report()
    assert report["verdict"] == "PASS_READY_STARVATION_S7_CAUSAL_REPLAY"
    assert all(report["required_outcomes"].values())
    assert report["decision_logic_reads_historical_outcome"] is False
    assert report["future_source_read"] is False


def test_s7_healthy_and_wait_controls_are_both_present():
    controls = build_report()["historical_controls"]
    assert controls["ATOM807"]["canonical_admission"] == "CANONICAL_MEDIUM_SWING_ADMISSION_PASS"
    assert controls["NOM812"]["decision_cut"] == "READY"
    assert controls["NOM812"]["admission_cut"] == "WAIT_ACTIVE_RESISTANCE"
    assert controls["PHA803"]["timing_admission"] == "LANE_ENTRY_TIMING_NOT_OPEN"
    assert controls["RLC806"]["timing_admission"] == "LANE_ENTRY_TIMING_NOT_OPEN"


def test_s7_lineage_controls_preserved():
    controls = build_report()["historical_controls"]
    assert controls["ALICE"]["g1_admission"] == "STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN"
    assert controls["ALICE"]["g2_admission"] == "CANONICAL_MEDIUM_SWING_ADMISSION_PASS"
    assert controls["LSK"]["admission"] == "PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED"


def test_s7_replay_is_nonexecuting():
    report = build_report()
    for key in ("ready_mutation", "paper_mutation", "telegram_mutation", "be_mutation", "live_order_change"):
        assert report[key] is False
