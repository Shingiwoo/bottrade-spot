from __future__ import annotations

from copy import deepcopy

import pytest

from screener_v33.spot_v4.sop_analysis_packet_v2 import (
    MODEL,
    build_packet,
    symbol_view,
    validate_web_snapshot,
)


def fixture_snapshot():
    signal = {
        "signal_id": "BSP-1",
        "symbol": "TESTUSDT",
        "position_state": "OPEN",
        "lane": "FAST",
        "highest_tp_hit": 1,
        "mfe_pct": 6.2,
        "mae_pct": -1.1,
    }
    return {
        "metadata": {
            "captured_at_utc": "2026-09-25T00:00:00Z",
            "canonical_crypto_universe": 401,
            "top_n": 10,
        },
        "market_movers": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "changes_admission": False,
            "changes_score": False,
            "gainers": [{"symbol": "TESTUSDT", "change_24h_pct": 12.0}],
            "losers": [],
            "windows": {
                "1h": {
                    "gainers": [{"symbol": "TESTUSDT", "change_1h_pct": 3.0}],
                    "losers": [],
                }
            },
        },
        "candidates": [],
        "rotation_candidates": [
            {
                "symbol": "TESTUSDT",
                "opportunity_id": "OPP-1",
                "presentation_scope": "UNIFIED_OPPORTUNITY",
                "canonical_identity_available": True,
                "reserve_discovery": False,
            },
            {
                "symbol": "RESERVEUSDT",
                "opportunity_id": None,
                "presentation_scope": "FRESH_ROTATION_RESERVE",
                "canonical_identity_available": False,
                "reserve_discovery": True,
            },
        ],
        "active_signals": [signal],
        "observation_active_signals": [signal],
        "open_positions": [signal],
        "ready_pending_positions": [],
        "observation_monitoring": [],
        "signal_history": [signal],
        "unified_counts": {"opportunities": 10},
        "canonical_ready_count": 11,
        "ui": {
            "model": "SPOT_V4_CANONICAL_PRESENTATION_V1",
            "status": "FRESH",
            "source_evaluated_at": "2026-09-25T00:00:05Z",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "be_connected": False,
            "legacy_fallback": False,
        },
    }


def test_build_packet_preserves_exact_web_snapshot_and_authority_boundary():
    source = fixture_snapshot()
    packet = build_packet(source, generated_at="2026-09-25T00:00:10Z")

    assert packet["packet_version"] == MODEL
    assert packet["packet_class"] == "UNIFIED_WEB_PARITY_SNAPSHOT"
    assert packet["web_snapshot"] == source
    assert packet["web_snapshot"] is not source
    assert packet["authority"] == {
        "read_only": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "changes_bs_decision": False,
        "changes_canonical_ready": False,
        "changes_signal_lifecycle": False,
        "changes_paper_execution": False,
        "changes_be": False,
        "changes_live_order": False,
        "new_binance_request": False,
    }
    assert packet["summary"]["rotation_candidate_count"] == 2
    assert packet["summary"]["open_position_count"] == 1
    assert len(packet["provenance"]["web_snapshot_sha256"]) == 64
    assert len(packet["provenance"]["packet_sha256"]) == 64


def test_symbol_view_covers_rotation_position_history_and_market_movers():
    packet = build_packet(fixture_snapshot(), generated_at="2026-09-25T00:00:10Z")
    view = symbol_view(packet, "testusdt")

    assert view["symbol"] == "TESTUSDT"
    assert len(view["rotation_candidates"]) == 1
    assert len(view["open_positions"]) == 1
    assert len(view["active_signals"]) == 1
    assert len(view["signal_history"]) == 1
    assert len(view["market_movers"]["gainers"]) == 1
    assert len(view["market_mover_windows"]["1h"]["gainers"]) == 1
    assert view["provenance"]["decision_authority"] == "NONE"
    assert view["provenance"]["execution_effect"] == "NONE"


def test_rejects_authority_drift():
    source = fixture_snapshot()
    source["ui"]["decision_authority"] = "ACTIVE"
    with pytest.raises(ValueError, match="SOP_V2_WEB_DECISION_AUTHORITY_INVALID"):
        validate_web_snapshot(source)


def test_rejects_reserve_identity_drift():
    source = fixture_snapshot()
    source["rotation_candidates"][1]["canonical_identity_available"] = True
    with pytest.raises(ValueError, match="SOP_V2_RESERVE_IDENTITY_INVALID"):
        build_packet(source)


def test_build_packet_is_defensive_copy():
    source = fixture_snapshot()
    packet = build_packet(source)
    source["open_positions"][0]["symbol"] = "MUTATEDUSDT"
    assert packet["web_snapshot"]["open_positions"][0]["symbol"] == "TESTUSDT"
