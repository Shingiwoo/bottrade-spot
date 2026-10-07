from __future__ import annotations

import json
from pathlib import Path

from research.spot_v4_ready_starvation_s7_causal_replay_v1 import build_report

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json"


def _frozen():
    return json.loads(FIXTURE.read_text())


def test_s7_ready_starvation_replay_regenerates_exactly():
    assert build_report() == _frozen()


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
