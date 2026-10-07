from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def _load_runner():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_lane_entry_timing_v1.py"
    )
    spec = importlib.util.spec_from_file_location("lane_entry_timing_runner_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_s6_runner_defaults_are_promoted_timing_dependency_state():
    runner = _load_runner()
    assert runner.DEFAULT_STATE_ROOT.name == "spot_v4_lane_entry_timing_v1"
    assert runner.DEFAULT_QUALIFICATION_STATE.name == "latest.json"
    assert runner.DEFAULT_EVIDENCE_STATE.name == "latest.json"
    assert runner.DEFAULT_PARENT_STATE.name == "latest.json"


def test_s6_scheduler_runs_after_parent_before_phase7_without_gating_phase7():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    )
    text = path.read_text(encoding="utf-8")

    parent = text.index("parent_thesis_sidecar = _run_lane_parent_thesis_lifecycle_sidecar")
    timing = text.index("lane_entry_timing_sidecar = _run_lane_entry_timing_sidecar")
    target = text.index("target_exit_sidecar = _run_final_target_exit_plan_sidecar")
    assert parent < timing < target

    timing_block = text[timing:target]
    assert 'upstream_status=str(parent_thesis_sidecar.get("status") or "")' in timing_block

    target_block = text[target:target + 600]
    assert 'upstream_status=str(qualification_sidecar.get("status") or "")' in target_block
    assert "lane_entry_timing_sidecar.get" not in target_block


def test_s6_sidecar_is_canonical_producer_connected_to_s4_admission_gate():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    )
    text = path.read_text(encoding="utf-8")
    start = text.index("def _run_lane_entry_timing_sidecar")
    end = text.index("def _run_final_target_exit_plan_sidecar")
    fn = text[start:end]

    assert '"status": "FAIL_OPEN"' in fn
    assert '"decision_authority": "CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING"' in fn
    assert '"canonical_dependency": "MEDIUM_SWING_LANE_ENTRY_TIMING"' in fn
    assert '"canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION"' in fn
    assert '"ready_mutation": False' in fn
    assert '"paper_mutation": False' in fn
    assert '"telegram_mutation": False' in fn
    assert '"be_mutation": False' in fn
    assert '"live_order_change": False' in fn


def test_s6_runner_declares_no_market_fetch_or_historical_reconstruction():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_lane_entry_timing_v1.py"
    )
    text = path.read_text(encoding="utf-8")
    assert '"market_fetch": False' in text
    assert '"historical_reconstruction": False' in text
    assert "BinancePublicClient" not in text
