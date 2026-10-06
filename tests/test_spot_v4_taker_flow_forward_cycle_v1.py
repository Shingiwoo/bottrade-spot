from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "scripts" / "spot_v4_taker_flow_forward_cycle_v1.py"
spec = importlib.util.spec_from_file_location("flow_cycle", MODULE)
assert spec and spec.loader
cycle = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = cycle
spec.loader.exec_module(cycle)


def test_cycle_contract_is_research_only():
    assert cycle.MODEL == "SPOT_V4_TAKER_FLOW_FORWARD_CYCLE_V1"
    assert cycle.SCHEMA_VERSION == "1.0.0"
    assert cycle.SAFETY["research_only"] is True
    assert cycle.SAFETY["decision_authority"] == "NONE"
    assert cycle.SAFETY["execution_effect"] == "NONE"
    assert cycle.SAFETY["a2_owner_changed"] is False
    assert cycle.SAFETY["ready_mutation"] is False
    assert cycle.SAFETY["paper_mutation"] is False
    assert cycle.SAFETY["telegram_mutation"] is False
    assert cycle.SAFETY["be_mutation"] is False
    assert cycle.SAFETY["live_order_change"] is False


def test_cycle_commands_use_incremental_collection_and_existing_a2():
    runtime = Path("/tmp/runtime")
    app = runtime / "app"
    forward = runtime / "research" / "spot_v4_taker_flow_forward_cohort_v1"
    causal, evaluator = cycle.build_commands(
        app_root=app,
        forward_root=forward,
        activation_at="2026-10-05T13:16:30Z",
        source_git_sha="abc123",
        max_signals=20,
        runtime_max_sec=180,
        sleep_seconds=0.05,
        request_timeout=8.0,
    )
    assert "--incremental" in causal
    assert causal[causal.index("--selection-order") + 1] == "oldest"
    assert causal[causal.index("--max-signals") + 1] == "20"
    assert causal[causal.index("--runtime-max-sec") + 1] == "180"
    assert "--activation-at" in causal
    assert "spot_v4_taker_flow_forward_evaluator_v1.py" in evaluator[1]
    assert "--a2-outcomes" in evaluator
    assert all("multi_horizon_outcome_incremental_refresh" not in x for x in causal + evaluator)
