from __future__ import annotations
import json
from pathlib import Path
import importlib.util
import sys

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "research" / "spot_v4_skl_fast_momentum_entry_invalidation_repair_v1.py"
spec = importlib.util.spec_from_file_location("sklrepair", MOD)
M = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = M
spec.loader.exec_module(M)

PREREG = ROOT / "research" / "fixtures" / "spot_v4_skl_fast_momentum_entry_invalidation_repair_v1_preregister.json"
SCORE = ROOT / "research" / "fixtures" / "spot_v4_skl_fast_momentum_entry_invalidation_repair_v1_score.json"


def test_settle_excludes_fill_bar():
    bars = [
        {"open_time": "2026-09-17T22:35:00Z", "high": 10.1, "low": 9.9, "close": 10.0},
        {"open_time": "2026-09-17T22:40:00Z", "high": 11.1, "low": 10.0, "close": 11.0},
    ]
    out = M.settle_waiting_plan(
        bars, available_at="2026-09-17T22:32:00Z", entry=10.0, stop=9.5, tp1=11.0
    )
    assert out["state"] == "TP1_FIRST"
    assert out["fill_at"] == "2026-09-17T22:35:00Z"
    assert out["terminal_at"] == "2026-09-17T22:40:00Z"


def test_widened_stop_is_ex_ante_rejected_in_preregister():
    data = json.loads(PREREG.read_text())
    rows = {row["candidate_id"]: row for row in data["candidates"]}
    widened = rows["LATE_ENTRY_WITH_EARLY_STRUCTURAL_STOP"]
    assert widened["risk_pct"] > 3.0
    assert widened["preregister_admissible"] is False


def test_frozen_result_supports_research_not_promotion():
    data = json.loads(SCORE.read_text())
    assert data["early_candidate_result"]["state"] == "TP1_FIRST"
    assert data["late_control_result"]["state"] == "STOP_FIRST"
    assert data["diagnostic_support_early_materialization_repair"] is True
    assert data["production_promotion_authorized"] is False
    assert data["entry_policy_change_authorized"] is False
    assert data["invalidation_policy_change_authorized"] is False
    assert data["new_shadow_authorized"] is False


def test_skl_timing_is_explicit():
    data = json.loads(SCORE.read_text())
    t = data["timing_diagnostics"]
    assert t["causal_geometry_materialization_delay_min"] > 12.0
    assert t["detection_to_late_eplr_signal_min"] > 1700.0


def test_fixture_hashes_are_frozen():
    import hashlib
    bars = ROOT / "research" / "fixtures" / "spot_v4_skl_fast_momentum_entry_invalidation_repair_v1_bars.json"
    assert hashlib.sha256(PREREG.read_bytes()).hexdigest() == "d30bf4f61f92bb69bd8644f13003fece78ab0dc5b77f4faefdfb3c086211986d"
    assert hashlib.sha256(bars.read_bytes()).hexdigest() == "68c7298d38dc2788e2208f0ac6018d0e10fd5000ad983006151bbc76ea3b01a1"
    assert hashlib.sha256(SCORE.read_bytes()).hexdigest() == "2f6cc3a321064531e9ee57a9f58420f325a556f0c149c4cebb02ba098e274264"
    data = json.loads(SCORE.read_text())
    assert data["dataset_sha256"] == "9c968eabd0b8230f50cfd0a0d5bd63ee5a591045ed803906b5d00d39759918e1"
