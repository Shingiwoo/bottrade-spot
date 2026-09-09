from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
MODULE_PATH = SCRIPTS / "spot_v4_persistent_opportunity_shadow_runner_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_persistent_opportunity_shadow_runner_v1", MODULE_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_runner_persists_one_lineage_across_multiple_observations(tmp_path: Path):
    rows = [
        {
            "opportunity_id": "VETUSDT:20260813",
            "symbol": "VETUSDT",
            "detected_at": "2026-08-13T09:50:04.801511Z",
            "observed_at": "2026-08-13T09:50:04.801511Z",
            "generation_id": "g1",
            "dormant": True,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
        {
            "opportunity_id": "VETUSDT:20260813",
            "symbol": "VETUSDT",
            "observed_at": "2026-08-19T16:00:02Z",
            "generation_id": "g2",
            "pre_ignition": True,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
    ]
    source = tmp_path / "observations.jsonl"
    source.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")

    summary = MODULE.run(input_paths=[source], state_dir=tmp_path / "state")
    state_file = tmp_path / "state" / "opportunities" / "VETUSDT:20260813.json"
    saved = json.loads(state_file.read_text(encoding="utf-8"))

    assert summary["error_count"] == 0
    assert summary["touched_opportunities"] == 1
    assert saved["state"] == "PRE_IGNITION"
    assert set(saved["generation_ids"]) == {"g1", "g2"}
    assert saved["opportunity_id"] == "VETUSDT:20260813"


def test_runner_creates_entry_window_from_15m_plus_5m_without_1h(tmp_path: Path):
    rows = [
        {
            "opportunity_id": "X:1",
            "symbol": "XUSDT",
            "detected_at": "2026-09-01T00:00:00Z",
            "observed_at": "2026-09-01T00:00:00Z",
            "dormant": True,
        },
        {
            "opportunity_id": "X:1",
            "symbol": "XUSDT",
            "observed_at": "2026-09-01T01:00:00Z",
            "structure_15m": True,
            "execution_5m": True,
            "confirmation_1h": False,
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
    ]
    source = tmp_path / "observations.json"
    source.write_text(json.dumps(rows), encoding="utf-8")
    summary = MODULE.run(input_paths=[source], state_dir=tmp_path / "state")
    saved = json.loads((tmp_path / "state" / "opportunities" / "X:1.json").read_text())

    assert summary["entry_window_count"] == 1
    assert saved["state"] == "ENTRY_WINDOW"
    assert saved["first_1h_confirmation_at"] is None


def test_runner_rejects_identity_drift_without_mutating_existing_state(tmp_path: Path):
    first = tmp_path / "first.json"
    first.write_text(
        json.dumps(
            {
                "opportunity_id": "X:1",
                "symbol": "XUSDT",
                "detected_at": "2026-09-01T00:00:00Z",
            }
        ),
        encoding="utf-8",
    )
    assert MODULE.run(input_paths=[first], state_dir=tmp_path / "state")["error_count"] == 0

    bad = tmp_path / "bad.json"
    bad.write_text(
        json.dumps(
            {
                "opportunity_id": "X:1",
                "symbol": "YUSDT",
                "observed_at": "2026-09-01T01:00:00Z",
            }
        ),
        encoding="utf-8",
    )
    summary = MODULE.run(input_paths=[bad], state_dir=tmp_path / "state")
    saved = json.loads((tmp_path / "state" / "opportunities" / "X:1.json").read_text())

    assert summary["error_count"] == 1
    assert "SYMBOL_IDENTITY_DRIFT" in summary["errors"][0]["error"]
    assert saved["symbol"] == "XUSDT"
