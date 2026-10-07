from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


def _load_runner():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_lane_parent_thesis_lifecycle_v1.py"
    )
    spec = importlib.util.spec_from_file_location("parent_thesis_runner_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_s5_runner_defaults_are_promoted_parent_dependency_state():
    runner = _load_runner()
    assert runner.DEFAULT_STATE_ROOT.name == "spot_v4_lane_parent_thesis_lifecycle_v1"
    assert runner.DEFAULT_GENERATION_STATE.name == "latest.json"
    assert runner.DEFAULT_QUALIFICATION_STATE.name == "latest.json"
    assert runner.DEFAULT_EVIDENCE_STATE.name == "latest.json"


def test_s5_runner_refreshes_only_nonterminal_medium_swing_symbols():
    runner = _load_runner()
    prior = {
        "contexts": [
            {"symbol": "ALICEUSDT", "lane": "SWING", "thesis_state": "ACTIVE"},
            {"symbol": "MEDUSDT", "lane": "MEDIUM", "thesis_state": "WAIT_ENTRY"},
            {"symbol": "OLDUSDT", "lane": "SWING", "thesis_state": "INVALID"},
            {"symbol": "FASTUSDT", "lane": "FAST", "thesis_state": "ACTIVE"},
        ]
    }
    qualification = {
        "contexts": [
            {"symbol": "NEWUSDT", "lane": "SWING"},
            {"symbol": "FAST2USDT", "lane": "FAST"},
            {"symbol": "ALICEUSDT", "lane": "SWING"},
        ]
    }
    assert runner._symbols_for_htf(prior, qualification) == [
        "ALICEUSDT",
        "MEDUSDT",
        "NEWUSDT",
    ]


def test_s5_scheduler_runs_parent_after_phase6_but_does_not_gate_phase7():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    )
    text = path.read_text(encoding="utf-8")

    q = text.index("qualification_sidecar = _run_final_qualification_sidecar")
    p = text.index("parent_thesis_sidecar = _run_lane_parent_thesis_lifecycle_sidecar")
    t = text.index("target_exit_sidecar = _run_final_target_exit_plan_sidecar")
    assert q < p < t

    target_block = text[t:t + 500]
    assert 'upstream_status=str(qualification_sidecar.get("status") or "")' in target_block
    assert "parent_thesis_sidecar.get" not in target_block

    fn = text[text.index("def _run_lane_parent_thesis_lifecycle_sidecar"):text.index("def _run_final_target_exit_plan_sidecar")]
    assert '"decision_authority": "CANONICAL_MEDIUM_SWING_PARENT_THESIS"' in fn
    assert '"canonical_dependency": "MEDIUM_SWING_PARENT_THESIS"' in fn
    assert '"canonical_consumer_gate": "PHASE7_PHASE8_CANONICAL_ADMISSION"' in fn
    assert '"ready_mutation": False' in fn
    assert '"paper_mutation": False' in fn
    assert '"live_order_change": False' in fn
