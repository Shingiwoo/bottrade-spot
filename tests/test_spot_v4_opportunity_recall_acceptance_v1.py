from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "scripts" / "spot_v4_opportunity_recall_acceptance_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_opportunity_recall_acceptance_v1", MODULE_PATH)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def _episode(
    symbol: str,
    key: str,
    *,
    peak: float,
    detected: str = "2026-08-13T12:00:00Z",
    watch: str | None = None,
    armed: str | None = None,
    ready: str | None = None,
) -> dict:
    return {
        "symbol": symbol,
        "episode_key": key,
        "identity_quality": "EPISODE_ID",
        "first_internal_detected_at": detected,
        "first_watch_at": watch,
        "first_armed_at": armed,
        "first_ready_at": ready,
        "peak_move_pct": peak,
        "generation_ids_observed": [f"{key}-g1"],
    }


def _valid_rows() -> list[dict]:
    return [
        _episode(
            "VETUSDT",
            "vet",
            peak=32.0,
            watch="2026-08-13T13:00:00Z",
            armed="2026-08-19T15:30:00Z",
        ),
        _episode("FFUSDT", "ff", peak=27.0, watch="2026-09-06T23:00:00Z"),
        _episode("TUTUSDT", "tut", peak=99.0),
        _episode("BICOUSDT", "bico", peak=52.0),
        _episode("MOVRUSDT", "movr", peak=54.0),
        _episode("ONGUSDT", "ong", peak=209.0, ready="2026-08-18T13:00:00Z"),
        _episode("CTRLUSDT", "ctrl", peak=1.0),
    ]


def test_phase1_acceptance_passes_valid_winner_control_fixture_dataset():
    result = MODULE.validate_dataset(
        {
            "schema": "SPOT_OPPORTUNITY_RECALL_DATASET_V1",
            "schema_version": "1.0.0",
            "episodes": _valid_rows(),
        }
    )
    assert result["checks"]["PHASE1_ACCEPTANCE"] == "PASS"
    assert result["checks"]["VET_FIXTURE"] == "PASS"
    assert result["summary"]["winner_ge4_count"] == 6
    assert result["summary"]["control_lt4_count"] == 1


def test_phase1_acceptance_rejects_duplicate_episode_key():
    rows = _valid_rows()
    result = MODULE.validate_dataset({"episodes": rows + [dict(rows[0])]})
    assert result["checks"]["DEDUP"] == "FAIL"
    assert result["checks"]["PHASE1_ACCEPTANCE"] == "FAIL"


def test_phase1_acceptance_rejects_stage_time_regression():
    rows = _valid_rows()
    rows[0] = dict(rows[0], first_watch_at="2026-08-12T00:00:00Z")
    result = MODULE.validate_dataset({"episodes": rows})
    assert result["checks"]["CAUSAL_ORDERING"] == "FAIL"
    assert result["summary"]["causal_error_count"] == 1
