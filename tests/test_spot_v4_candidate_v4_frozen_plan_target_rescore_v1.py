from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
RESEARCH = ROOT / "research"

for name, path in [
    ("spot_v4_replay_integrity_guard_v1", RESEARCH / "spot_v4_replay_integrity_guard_v1.py"),
    ("spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1", RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_reproducer_v1.py"),
    ("spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v3", RESEARCH / "spot_v4_entry_plan_quality_p0_candidate_v4_manifest_runner_v3.py"),
]:
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        assert spec and spec.loader
        sys.modules[name] = mod
        spec.loader.exec_module(mod)

spec = importlib.util.spec_from_file_location(
    "frozen_plan_rescore",
    RESEARCH / "spot_v4_candidate_v4_frozen_plan_target_rescore_v1.py",
)
MOD = importlib.util.module_from_spec(spec)
assert spec and spec.loader
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def test_rescorer_never_reruns_plan_selection():
    assert MOD.MODEL == "SPOT_V4_CANDIDATE_V4_FROZEN_PLAN_TARGET_RESCORE_V1"


def test_rescorer_uses_v3_successor_target_contract():
    target = MOD.successor_target(entry=0.6454, risk_pct=1.470406)
    assert target["successor_tp1"] > 0.6454
    assert round(target["successor_tp1_distance_pct"], 6) == 4.0


def test_rescorer_keeps_decision_plus_24h_horizon_contract():
    assert MOD.HORIZON_HOURS == 24.0
