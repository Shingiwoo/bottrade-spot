from __future__ import annotations
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_phase_b_h5_runner_v1.py"
spec=importlib.util.spec_from_file_location("h5b",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)


def test_target_config_covers_nine_preregistered_combos_and_three_years():
    cfg=json.loads((ROOT/"config"/"spot_v4_phase_b_h5_targets_v1.json").read_text())
    combos={tuple(c) for t in cfg["targets"] for c in t["expected_combos"]}
    years={int(str(t["target_at"])[:4]) for t in cfg["targets"]}
    assert cfg["phase"]=="PHASE_B_TOTAL40"
    assert cfg["target_count"]==7
    assert len(combos)==9
    assert years=={2024,2025,2026}


def test_previous_month_math():
    from datetime import datetime,UTC
    assert M.previous_month(datetime(2025,1,1,tzinfo=UTC))==(2024,12)
    assert M.previous_month(datetime(2026,8,1,tzinfo=UTC))==(2026,7)


def test_real_h4_final_manifest_hash_if_present():
    p=Path("/mnt/spot/ext/research/spot_v4_h4_phase_b_40_v1/final/manifest.json")
    if not p.exists():
        return
    assert M.sha_file(p)==M.EXPECTED_H4_MANIFEST_SHA256
    x=json.loads(p.read_text())
    assert x["h5_ready"] is True
    assert x["future_cutoff_violations"]==0
    assert x["exact_duplicate_decision_rows"]==0
