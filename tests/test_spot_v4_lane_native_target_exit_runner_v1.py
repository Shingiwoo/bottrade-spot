from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def _load_runner():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_lane_native_target_exit_v1.py"
    )
    spec = importlib.util.spec_from_file_location("lane_native_target_exit_runner_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_s8_runner_defaults_are_isolated_research_state():
    runner = _load_runner()
    assert runner.DEFAULT_STATE_ROOT.name == "spot_v4_lane_native_target_exit_v1"
    assert runner.DEFAULT_S7_STATE.name == "latest.json"
    assert runner.DEFAULT_PHASE7_STATE.name == "latest.json"
    assert runner.DEFAULT_EVIDENCE_STATE.name == "latest.json"


def test_s8_scheduler_runs_after_phase7_before_ready_without_gating_ready():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    )
    text = path.read_text(encoding="utf-8")

    phase7 = text.index("target_exit_sidecar = _run_final_target_exit_plan_sidecar")
    s8 = text.index("lane_native_target_exit_sidecar = _run_lane_native_target_exit_sidecar")
    ready = text.index("canonical_plan_sidecar = _run_canonical_bs_plan_ready_sidecar")
    assert phase7 < s8 < ready

    s8_block = text[s8:ready]
    assert 's7_status=str(lane_regime_room_sidecar.get("status") or "")' in s8_block
    assert 'phase7_status=str(target_exit_sidecar.get("status") or "")' in s8_block

    ready_block = text[ready:ready + 700]
    assert 'upstream_status=str(target_exit_sidecar.get("status") or "")' in ready_block
    assert "lane_native_target_exit_sidecar.get" not in ready_block


def test_s8_sidecar_is_research_only_and_fail_open():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    )
    text = path.read_text(encoding="utf-8")
    start = text.index("def _run_lane_native_target_exit_sidecar")
    end = text.index("def _run_canonical_bs_plan_ready_sidecar")
    fn = text[start:end]

    assert '"status": "FAIL_OPEN"' in fn
    assert '"decision_authority": "RESEARCH_TARGET_EXIT_ONLY"' in fn
    assert '"ready_mutation": False' in fn
    assert '"paper_mutation": False' in fn
    assert '"telegram_mutation": False' in fn
    assert '"be_mutation": False' in fn
    assert '"live_order_change": False' in fn


def test_s8_runner_has_no_market_fetch_or_historical_reconstruction():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_lane_native_target_exit_v1.py"
    )
    text = path.read_text(encoding="utf-8")
    assert '"market_fetch": False' in text
    assert '"historical_reconstruction": False' in text
    assert "BinancePublicClient" not in text
