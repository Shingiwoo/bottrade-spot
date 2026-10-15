from __future__ import annotations

import json
from copy import deepcopy
from hashlib import sha256
from pathlib import Path

import pytest

from research.spot_v4_ready_starvation_s7_causal_replay_v1 import build_report

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json"


# Historical evidence is immutable; source attestation is release-aware, never waived.
# Historical hashes checked against Git commit d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4.
# Candidate source hashes checked against merged S8 Git SHA be283fa96341a3cee5fc2bfcd6877699e547f0b3.
FROZEN_S7_FIXTURE_SHA256 = "006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb"
FROZEN_PR916_SHA256 = "e95d01b8ec7a45466debbf5619050c41a18df4762ac3134c3b94574f7792e69e"
CANDIDATE_PR916_SHA256 = "2ee2b7b4ea2511a0738f0e35fa3edf2be3137402a1eed09a1f627c74496c0b9f"
APPROVED_S8_SOURCE_REVISIONS = {
    # Explicit source-only L3/L4 parent-child WATCH integration review:
    # frozen S7 baseline byte-for-byte retained; no historical result changed.
    # New parent-attestation functions have NONE decision authority.
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py": (
        "63db21c42cd4d53b824b6befcd80b5d7d236a5e3fcc830b35173eea98065cd60",
        "f98b1975c1e0aeb3553f15832073bd6e5751922c5df5d7f2184433fde115dc36",
    ),
    "screener_v33/spot_v4/final_qualification_research_v1.py": (
        "df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e",
        # Revalidated against exact trusted 044de release and current S8 source.
        # The older be283/db637 release had 8f1e..., now superseded.
        "61f363e05155c958bf5ae020eedc3e0b936236a03eeaff620e6754af5f2420f5",
    ),
    "screener_v33/spot_v4/final_target_exit_plan_research_v1.py": (
        "8416fb4dcb7af0f0088fefa702a913eb35d409a1bb2492b534c3c4f72fd7fa8b",
        "64cacc9d75c02bff2765a41bd6242969ecda90cc630d70720f0f48af85eee5be",
    ),
    "screener_v33/spot_v4/canonical_bs_plan_ready_v1.py": (
        "b2b0ae571edc776a7935467b91f6f0618ef9ba2d8ce7c3b61935d64332472bdf",
        "faebfaf4b8a35787441181a3a14f0fb360b83dcd620a0143fa6bff3430e78938",
    ),
    # Exact reviewed, historical SOURCE drifts that predate S8 Telegram work.
    # STRK cutoff/source-provenance: ef5d5d72f5faa3c7af2d7f96cd729a46a2ff6669.
    "screener_v33/spot_v4/lane_entry_timing_v1.py": (
        "755641523b4104b7e9cb174133b32dea5fd04ac96c3ea6eee5aef55b79ff2ad3",
        "bdc6bec5ccec0fb375a025be19b2b18619ade168ee38aa17031a9a38e8e14fa1",
    ),
    # Fail-closed contradictory FAST provenance: 7ebbd23c...; frozen
    # as-of MEDIUM/SWING reasons: aa234cf7408d5c06298fb996c094d1b50df5ba21.
    "screener_v33/spot_v4/final_qualification_evidence_v1.py": (
        "c23097729ab63c77ffbc73c5f9114d38ec55a3ded30cccac62fe1bfbe94449b0",
        "f135c4db1d4997ee2a78380e342e3c9756eb4d94d48982affeffc1a8bc1060ff",
    ),
}


def _assert_reviewed_manifest_lineage(frozen: dict, candidate: dict) -> None:
    """Hard-fail for any drift outside the exact reviewed S7 -> merged-S8 revision."""
    assert set(frozen) == set(candidate)
    assert frozen["pr916_s6_frozen_sha256"] == FROZEN_PR916_SHA256
    assert candidate["pr916_s6_frozen_sha256"] == CANDIDATE_PR916_SHA256
    for key in set(frozen) - {"candidate_source_sha256", "pr916_s6_frozen_sha256"}:
        assert frozen[key] == candidate[key], key
    old = frozen["candidate_source_sha256"]
    new = candidate["candidate_source_sha256"]
    assert set(old) == set(new)
    actual_drift = {path for path in old if old[path] != new[path]}
    assert actual_drift == set(APPROVED_S8_SOURCE_REVISIONS)
    for path in old:
        if path in APPROVED_S8_SOURCE_REVISIONS:
            assert (old[path], new[path]) == APPROVED_S8_SOURCE_REVISIONS[path], path
        else:
            assert old[path] == new[path], path
        assert sha256((ROOT / path).read_bytes()).hexdigest() == new[path], path
    assert sha256((ROOT / candidate["pr916_s6_frozen_path"]).read_bytes()).hexdigest() == CANDIDATE_PR916_SHA256


def _frozen():
    return json.loads(FIXTURE.read_text())


def test_s7_ready_starvation_replay_regenerates_exactly_with_reviewed_release_lineage():
    assert sha256(FIXTURE.read_bytes()).hexdigest() == FROZEN_S7_FIXTURE_SHA256
    current = build_report()
    frozen = _frozen()
    _assert_reviewed_manifest_lineage(frozen["source_manifest"], current["source_manifest"])
    assert {k: v for k, v in current.items() if k != "source_manifest"} == {
        k: v for k, v in frozen.items() if k != "source_manifest"
    }


def test_s7_unreviewed_source_drift_still_fails_closed():
    old = _frozen()["source_manifest"]
    changed = deepcopy(build_report()["source_manifest"])
    path = "screener_v33/spot_v4/canonical_bs_plan_ready_v1.py"
    changed["candidate_source_sha256"][path] = "0" * 64
    with pytest.raises(AssertionError):
        _assert_reviewed_manifest_lineage(old, changed)


@pytest.mark.parametrize("path", [
    "screener_v33/spot_v4/lane_entry_timing_v1.py",
    "screener_v33/spot_v4/final_qualification_evidence_v1.py",
])
def test_s7_reviewed_source_lineage_still_blocks_any_future_unpinned_drift(path):
    historical = _frozen()["source_manifest"]
    candidate = deepcopy(build_report()["source_manifest"])
    # Newly declared SOURCE provenance is pinned to one exact hash each.
    candidate["candidate_source_sha256"][path] = "f" * 64
    with pytest.raises(AssertionError):
        _assert_reviewed_manifest_lineage(historical, candidate)


@pytest.mark.parametrize("path", [
    "screener_v33/spot_v4/final_qualification_research_v1.py",
    "screener_v33/spot_v4/lane_entry_timing_v1.py",
    "screener_v33/spot_v4/final_qualification_evidence_v1.py",
])
def test_s7_approved_revisions_are_pinned_not_generic_exceptions(path):
    old = _frozen()["source_manifest"]
    new = build_report()["source_manifest"]
    expected = APPROVED_S8_SOURCE_REVISIONS[path]
    assert (old["candidate_source_sha256"][path],
            new["candidate_source_sha256"][path]) == expected
    assert sha256((ROOT / path).read_bytes()).hexdigest() == expected[1]


def test_s7_unreviewed_historical_fixture_drift_still_fails_closed():
    old = deepcopy(_frozen()["source_manifest"])
    old["pr916_s6_frozen_sha256"] = "0" * 64
    with pytest.raises(AssertionError):
        _assert_reviewed_manifest_lineage(old, build_report()["source_manifest"])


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
