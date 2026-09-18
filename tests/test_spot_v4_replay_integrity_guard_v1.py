from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"


def load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


guard = load("replay_guard_test", RESEARCH / "spot_v4_replay_integrity_guard_v1.py")
sys.modules["spot_v4_replay_integrity_guard_v1"] = guard
rep = load(
    "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1",
    RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py",
)
runner = load(
    "manifest_runner_v2_test",
    RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v2.py",
)


def test_horizon_guard_fails_before_full_24h_elapsed():
    with pytest.raises(guard.ReplayHorizonIncomplete):
        guard.require_complete_horizon(
            decision_at="2026-09-18T00:00:00Z",
            horizon_hours=24,
            observed_at="2026-09-18T23:59:59Z",
        )


def test_horizon_guard_accepts_complete_24h():
    end = guard.require_complete_horizon(
        decision_at="2026-09-18T00:00:00Z",
        horizon_hours=24,
        observed_at="2026-09-19T00:00:00Z",
    )
    assert end == pd.Timestamp("2026-09-19T00:00:00Z")


def test_clip_closed_frame_removes_open_bar():
    frame = pd.DataFrame([
        {"close_time": "2026-09-18T01:34:59.999Z", "value": 1},
        {"close_time": "2026-09-18T01:39:59.999Z", "value": 2},
    ])
    out = guard.clip_closed_frame(frame, "2026-09-18T01:38:00Z")
    assert out["value"].tolist() == [1]


def test_closed_client_caps_requested_future_end_to_observed_at():
    class Base:
        def __init__(self):
            self.end = None

        def get_klines_between(self, symbol, interval, start, end, limit=1000):
            self.end = pd.Timestamp(end)
            return pd.DataFrame([
                {"close_time": "2026-09-18T01:34:59.999Z", "open_time": "2026-09-18T01:30:00Z"},
                {"close_time": "2026-09-18T01:39:59.999Z", "open_time": "2026-09-18T01:35:00Z"},
            ])

    base = Base()
    client = guard.ClosedCandleClient(base, "2026-09-18T01:38:00Z")
    out = client.get_klines_between(
        "TESTUSDT",
        "5m",
        pd.Timestamp("2026-09-18T01:00:00Z"),
        pd.Timestamp("2026-09-19T01:00:00Z"),
    )
    assert base.end == pd.Timestamp("2026-09-18T01:38:00Z")
    assert len(out) == 1


def test_manifest_runner_v2_preserves_exact_candidate_v4_planner():
    assert runner.recovered.replay_v4 is rep.replay_v4
    assert runner.SAFETY["planner_logic_change"] is False
    assert runner.SAFETY["closed_candle_guard"] is True
    assert runner.SAFETY["complete_horizon_required"] is True
