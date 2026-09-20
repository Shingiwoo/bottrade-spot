from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"

for name, path in [
    ("spot_v4_replay_integrity_guard_v1", RESEARCH / "spot_v4_replay_integrity_guard_v1.py"),
    ("spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1", RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py"),
]:
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        sys.modules[name] = mod
        spec.loader.exec_module(mod)

spec = importlib.util.spec_from_file_location(
    "candidate_v4_runner_v3",
    RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v3.py",
)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_successor_target_uses_4pct_floor_when_2r_is_smaller():
    target = MOD.successor_target(entry=100.0, risk_pct=1.47)
    assert target["successor_tp1_distance_pct"] == 4.0
    assert target["successor_tp1"] == 104.0


def test_successor_target_uses_2r_when_structural_risk_requires_more():
    target = MOD.successor_target(entry=100.0, risk_pct=3.3177)
    assert round(target["successor_tp1_distance_pct"], 4) == 6.6354
    assert round(target["successor_tp1"], 4) == 106.6354


def test_successor_target_can_never_be_at_or_below_actual_entry():
    for risk in (0.1, 1.0, 2.0, 3.5):
        target = MOD.successor_target(entry=0.6454, risk_pct=risk)
        assert target["successor_tp1"] > 0.6454
        assert target["successor_tp1_distance_pct"] >= 4.0


def test_v3_preserves_exact_recovered_planner_source():
    import hashlib

    expected = RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py"
    assert Path(MOD.recovered.__file__).resolve() == expected.resolve()
    assert hashlib.sha256(expected.read_bytes()).hexdigest() == (
        "55d4e2348457067973cc4bc32a32bab38d730003caba72dc6735af499029c1b6"
    )
    assert MOD.recovered.AUDIT_PROVENANCE["logic_recovered_verbatim"] is True
    assert MOD.SAFETY["planner_logic_change"] is False
    assert MOD.SAFETY["outcome_scoring_change"] is True
    assert MOD.SAFETY["outcome_horizon_anchor_change"] is False


def test_scoring_does_not_count_target_below_successor_contract():
    import pandas as pd

    class Client:
        def get_klines_between(self, *args, **kwargs):
            return pd.DataFrame([
                {
                    "open_time": pd.Timestamp("2026-09-18T01:00:00Z"),
                    "close_time": pd.Timestamp("2026-09-18T01:04:59.999Z"),
                    "high": 101.0,
                    "low": 99.5,
                }
            ])

    scored = MOD.score_successor(
        client=Client(),
        symbol="TESTUSDT",
        entry_at="2026-09-18T01:00:00Z",
        entry=100.0,
        stop=98.0,
        target=104.0,
        horizon_end="2026-09-18T02:00:00Z",
    )
    assert scored["successor_outcome"] == "HORIZON"
    assert scored["successor_mfe_pct"] == 1.0
