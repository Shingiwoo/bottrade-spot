from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def _load_runner():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_lane_regime_remaining_move_v1.py"
    )
    spec = importlib.util.spec_from_file_location("lane_regime_room_runner_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_s7_runner_defaults_are_isolated_research_state():
    runner = _load_runner()
    assert runner.DEFAULT_STATE_ROOT.name == "spot_v4_lane_regime_remaining_move_v1"
    assert runner.DEFAULT_TIMING_STATE.name == "latest.json"
    assert runner.DEFAULT_MARKET_STATE.name == "latest.json"
    assert runner.DEFAULT_EVIDENCE_STATE.name == "latest.json"
    assert runner.DEFAULT_QUALIFICATION_STATE.name == "latest.json"


def test_s7_scheduler_runs_after_s6_before_phase7_without_gating_phase7():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    )
    text = path.read_text(encoding="utf-8")

    timing = text.index("lane_entry_timing_sidecar = _run_lane_entry_timing_sidecar")
    regime = text.index("lane_regime_room_sidecar = _run_lane_regime_remaining_move_sidecar")
    target = text.index("target_exit_sidecar = _run_final_target_exit_plan_sidecar")
    assert timing < regime < target

    regime_block = text[regime:target]
    assert 'upstream_status=str(lane_entry_timing_sidecar.get("status") or "")' in regime_block

    target_end = text.index(
        'print("FINAL_TARGET_EXIT_PLAN_SIDECAR="',
        target,
    )
    target_block = text[target:target_end]
    assert 'upstream_status=str(qualification_sidecar.get("status") or "")' in target_block
    assert "lane_regime_room_sidecar.get" not in target_block


def test_s7_sidecar_is_research_only_and_fail_open():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    )
    text = path.read_text(encoding="utf-8")
    start = text.index("def _run_lane_regime_remaining_move_sidecar")
    end = text.index("def _run_final_target_exit_plan_sidecar")
    fn = text[start:end]

    assert '"status": "FAIL_OPEN"' in fn
    assert '"decision_authority": "RESEARCH_REGIME_ROOM_ONLY"' in fn
    assert '"ready_mutation": False' in fn
    assert '"paper_mutation": False' in fn
    assert '"telegram_mutation": False' in fn
    assert '"be_mutation": False' in fn
    assert '"live_order_change": False' in fn


def test_s7_runner_has_no_market_fetch_or_historical_reconstruction():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_lane_regime_remaining_move_v1.py"
    )
    text = path.read_text(encoding="utf-8")
    assert '"market_fetch": False' in text
    assert '"historical_reconstruction": False' in text
    assert "BinancePublicClient" not in text
