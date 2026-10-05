from __future__ import annotations

import importlib
import json
from pathlib import Path

import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")
from fastapi.testclient import TestClient


def _write(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def test_capital_rotation_ui_and_api_are_read_only(monkeypatch, tmp_path):
    module = importlib.import_module("spot_v4_web.app")
    cr_root = tmp_path / "capital"
    replay_root = tmp_path / "replay"

    authority = {
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "rotation_score_is_entry_authority": False,
        "downstream_decision_is_display_only": True,
    }
    candidate = {
        "symbol": "AAAUSDT",
        "sector_id": "L1_L2",
        "rotation_state": "HYPER_ARMED",
        "scores": {
            "rotation_potential": 82.0,
            "ignition_now": 68.0,
            "final_priority": 76.4,
            "confidence": "HIGH",
        },
        "history": {"return_30d_0": 30, "return_30d_1": 10},
        "relative_strength_history": {"rs30_accel_raw": 4.0},
        "live_context": {"live_rs_score": 80, "oi_reservoir_score": 70},
        "downstream": {
            "action": "WAIT_RETEST",
            "actionable_entry_shadow": False,
        },
    }
    latest = {
        "model": "SPOT_V4_CAPITAL_ROTATION_SHADOW_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-10-06T01:00:00Z",
        "source": {
            "memory_snapshot_at": "2026-10-05T23:59:59Z",
            "taxonomy_version": "TEST",
        },
        "authority": authority,
        "counts": {"candidates": 1, "sectors": 1, "states": {"HYPER_ARMED": 1}},
        "taxonomy_coverage_pct": 50.0,
        "sectors": [{"sector_id": "L1_L2", "label": "L1/L2"}],
        "candidates": [candidate],
        "unclassified_symbols": ["BBBUSDT"],
    }
    _write(cr_root / "latest.json", latest)
    _write(
        cr_root / "candidates.json",
        {
            "model": "SPOT_V4_CAPITAL_ROTATION_UI_CANDIDATES_V1",
            "evaluated_at": latest["evaluated_at"],
            "authority": authority,
            "candidates": [candidate],
        },
    )
    _write(
        cr_root / "sector_map.json",
        {
            "model": "SPOT_V4_CAPITAL_ROTATION_UI_SECTOR_MAP_V1",
            "evaluated_at": latest["evaluated_at"],
            "authority": authority,
            "sectors": latest["sectors"],
        },
    )
    _write(
        cr_root / "health.json",
        {
            "model": "SPOT_V4_CAPITAL_ROTATION_HEALTH_V1",
            "evaluated_at": latest["evaluated_at"],
            "authority": authority,
            "status": "FRESH",
        },
    )
    _write(
        replay_root / "summary" / "2026-05-01.json",
        {
            "snapshot_day": "2026-05-01",
            "no_lookahead": True,
            "future_outcome_read": False,
            "candidate_count": 4,
            "state_counts": {"PRE_HYPER_WATCH": 2},
            "top_rotation": [],
        },
    )

    monkeypatch.setattr(module, "CAPITAL_ROTATION_ROOT", cr_root)
    monkeypatch.setattr(module, "CAPITAL_ROTATION_REPLAY_ROOT", replay_root)
    client = TestClient(module.app)

    page = client.get("/capital-rotation")
    assert page.status_code == 200
    assert "Capital Rotation" in page.text

    response = client.get("/api/v2/capital-rotation")
    assert response.status_code == 200
    payload = response.json()
    assert payload["authority"]["decision_authority"] == "NONE"
    assert payload["ui"]["market_fetch"] is False
    assert payload["ui"]["rotation_score_is_entry_authority"] is False
    assert payload["candidates"][0]["downstream"]["action"] == "WAIT_RETEST"

    detail = client.get("/api/v2/capital-rotation/candidate/AAA")
    assert detail.status_code == 200
    assert detail.json()["row"]["symbol"] == "AAAUSDT"
    assert detail.json()["row"]["downstream"]["actionable_entry_shadow"] is False

    replay = client.get("/api/v2/capital-rotation/replay?day=2026-05-01")
    assert replay.status_code == 200
    assert replay.json()["ui"]["no_lookahead"] is True
    assert replay.json()["ui"]["future_outcome_read"] is False

    before_window = client.get("/api/v2/capital-rotation/replay?day=2025-12-31")
    assert before_window.status_code == 400
    assert before_window.json()["detail"] == "REPLAY_BEFORE_PRIMARY_WINDOW"


def test_capital_rotation_api_rejects_accidental_authority(monkeypatch, tmp_path):
    module = importlib.import_module("spot_v4_web.app")
    cr_root = tmp_path / "capital"
    _write(
        cr_root / "latest.json",
        {
            "model": "SPOT_V4_CAPITAL_ROTATION_SHADOW_V1",
            "evaluated_at": "2026-10-06T01:00:00Z",
            "authority": {"decision_authority": "BUY"},
            "candidates": [],
            "sectors": [],
        },
    )
    monkeypatch.setattr(module, "CAPITAL_ROTATION_ROOT", cr_root)
    response = TestClient(module.app).get("/api/v2/capital-rotation")
    assert response.status_code == 503
    assert response.json()["ui"]["decision_authority"] == "NONE"
