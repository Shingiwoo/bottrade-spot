from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_multi_strategy_paper_v1.py"


def _load_runner():
    spec = importlib.util.spec_from_file_location("spot_v4_macro_terminal_test_runner", SCRIPT)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def _roots(tmp_path: Path, runner, *, terminal: bool, settled_at: datetime):
    now = datetime(2026, 9, 7, 12, 0, tzinfo=UTC)
    detection_id = "DET-MACRO-TERMINAL-1"
    early = tmp_path / "early"
    macro = tmp_path / "macro"
    state = tmp_path / "state"
    registration = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "observed_at": now.isoformat(),
        "registered_at": now.isoformat(),
        "checkpoint_price": 10.0,
    }
    current = {
        "detection_id": detection_id,
        "symbol": "TESTUSDT",
        "current_price": 10.0,
        "last_settled_at": settled_at.isoformat(),
        "terminal": terminal,
    }
    macro_row = {
        "detection_id": detection_id,
        "observed_at": now.isoformat(),
        "macro_regime": runner.MACRO_SCALP_REGIME,
    }
    _write(early / "registrations" / f"{detection_id}.json", registration)
    _write(early / "current" / f"{detection_id}.json", current)
    _write(macro / f"{detection_id}.json", macro_row)
    return now, early, macro, state


class _BlockedGeometry:
    def __init__(self, app_root: Path):
        self.client = object()

    def build(self, **kwargs):
        return {
            "source_continuation_plan": {"state": "BLOCKED", "failures": []},
            "plan": {
                "state": "BLOCKED",
                "failures": ["TEST_POLICY_BLOCK"],
                "policy_id": "TEST",
            },
        }

    def clear_cache(self):
        return None


def test_terminal_detection_is_not_counted_as_stale(tmp_path):
    runner = _load_runner()
    now, early, macro, state = _roots(
        tmp_path,
        runner,
        terminal=True,
        settled_at=datetime(2026, 9, 7, 10, 0, tzinfo=UTC),
    )
    runner.CausalGeometry = _BlockedGeometry
    summary = runner.run_cycle(
        app_root=ROOT,
        state_root=state,
        early_root=early,
        macro_root=macro,
        continuation_feed=tmp_path / "no-continuation-feed.json",
        observed_at=now,
    )
    pipe = summary["macro_pipeline"]
    assert pipe["regime_eligible"] == 1
    assert pipe["observer_skipped_terminal"] == 1
    assert pipe["active_regime_eligible"] == 0
    assert pipe["observer_rejected_stale"] == 0
    assert summary["macro_observer_candidate_policy"]["terminal_true"] == "TERMINAL_NOT_ACTIVE_CANDIDATE"
    assert summary["macro_observer_candidate_policy"]["active_candidate_freshness_max_seconds"] == 300


def test_active_stale_detection_remains_rejected_at_300_seconds(tmp_path):
    runner = _load_runner()
    now, early, macro, state = _roots(
        tmp_path,
        runner,
        terminal=False,
        settled_at=datetime(2026, 9, 7, 10, 0, tzinfo=UTC),
    )
    runner.CausalGeometry = _BlockedGeometry
    summary = runner.run_cycle(
        app_root=ROOT,
        state_root=state,
        early_root=early,
        macro_root=macro,
        continuation_feed=tmp_path / "no-continuation-feed.json",
        observed_at=now,
    )
    pipe = summary["macro_pipeline"]
    assert pipe["observer_skipped_terminal"] == 0
    assert pipe["active_regime_eligible"] == 1
    assert pipe["observer_rejected_stale"] == 1
    assert pipe["fresh_observer_price"] == 0


def test_active_fresh_detection_proceeds_to_geometry(tmp_path):
    runner = _load_runner()
    now, early, macro, state = _roots(
        tmp_path,
        runner,
        terminal=False,
        settled_at=datetime(2026, 9, 7, 11, 58, tzinfo=UTC),
    )
    runner.CausalGeometry = _BlockedGeometry
    summary = runner.run_cycle(
        app_root=ROOT,
        state_root=state,
        early_root=early,
        macro_root=macro,
        continuation_feed=tmp_path / "no-continuation-feed.json",
        observed_at=now,
    )
    pipe = summary["macro_pipeline"]
    assert pipe["active_regime_eligible"] == 1
    assert pipe["observer_rejected_stale"] == 0
    assert pipe["fresh_observer_price"] == 1
    assert pipe["geometry_build_complete"] == 1
    assert pipe["strategy_policy_blocked"] == 1
