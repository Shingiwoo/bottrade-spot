from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4 import telegram_monitoring_context_v5 as module


def test_discovery_context_bridge_is_causal_and_presentation_only(tmp_path: Path, monkeypatch) -> None:
    runtime = tmp_path / "runtime"
    run = runtime / "discovery" / "run_20260909T133002Z"
    run.mkdir(parents=True)
    row = {
        "phase": "SCREENED",
        "symbol": "ZECUSDT",
        "main": {
            "symbol": "ZECUSDT",
            "snapshot_as_of": "2026-09-09T13:30:02+00:00",
            "status": "NO_CANDIDATE_AT_CHECKPOINT",
            "smc_confluence": {
                "execution_readiness_score": 3,
                "setup_structure": {
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_choch": {
                        "direction": "BULLISH",
                        "kind": "CHOCH",
                        "event_at": "2026-09-09T12:50:00+00:00",
                    },
                    "bullish_bos_after_choch": {
                        "direction": "BULLISH",
                        "kind": "BOS",
                        "event_at": "2026-09-09T13:20:00+00:00",
                    },
                },
                "internal_execution": {"fresh_bullish_choch_then_bos": False},
            },
            "feature_snapshot": {
                "pre_pump_structure": {
                    "room_pct": 0.0,
                    "support_maturity_gate_pass": True,
                    "execution_readiness_score": 3,
                    "execution_readiness_min": 4,
                    "blockers": ["EXECUTION_READINESS_BELOW_MIN"],
                }
            },
        },
    }
    (run / "scan_incremental_v3_3.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setenv("SPOT_V4_RUNTIME_ROOT", str(runtime))

    text = module.format_monitoring_context(
        {"state": "V4_WATCH", "symbol": "ZECUSDT"},
        {
            "symbol": "ZECUSDT",
            "checkpoint_price": 1157.66,
            "first_discovered_at": "2026-09-08T12:03:00+00:00",
            "last_price": 1263.2,
            "last_observed_at": "2026-09-09T13:33:00+00:00",
        },
        hm_score=35.0,
        structure_text="BELUM MATANG",
        room=None,
        support_valid=False,
    )

    assert "CHoCH 15M" in text
    assert "BOS 15M" in text
    assert "Struktur     : CHOCH→BOS 15M TERKONFIRMASI" in text
    assert "Room         : +0.00%" in text
    assert "Support      : VALID" in text
    assert "execution readiness 3/4" in text
    assert "Signal entry: BELUM" in text


def test_future_discovery_snapshot_is_not_used(tmp_path: Path, monkeypatch) -> None:
    runtime = tmp_path / "runtime"
    run = runtime / "discovery" / "run_20260909T134502Z"
    run.mkdir(parents=True)
    row = {
        "phase": "SCREENED",
        "symbol": "ZECUSDT",
        "main": {
            "symbol": "ZECUSDT",
            "snapshot_as_of": "2026-09-09T13:45:02+00:00",
            "smc_confluence": {
                "setup_structure": {
                    "fresh_bullish_choch_then_bos": True,
                    "bullish_choch": {"event_at": "2026-09-09T13:40:00+00:00"},
                    "bullish_bos_after_choch": {"event_at": "2026-09-09T13:44:00+00:00"},
                }
            },
        },
    }
    (run / "scan_incremental_v3_3.jsonl").write_text(json.dumps(row) + "\n")
    monkeypatch.setenv("SPOT_V4_RUNTIME_ROOT", str(runtime))

    text = module.format_monitoring_context(
        {"state": "V4_WATCH", "symbol": "ZECUSDT"},
        {
            "symbol": "ZECUSDT",
            "checkpoint_price": 1157.66,
            "first_discovered_at": "2026-09-08T12:03:00+00:00",
            "last_price": 1263.2,
            "last_observed_at": "2026-09-09T13:33:00+00:00",
        },
        hm_score=35.0,
        structure_text="BELUM MATANG",
        room=None,
        support_valid=False,
    )

    assert "Struktur causal: BELUM TERSEDIA" in text
    assert "Support      : BELUM VALID" in text
