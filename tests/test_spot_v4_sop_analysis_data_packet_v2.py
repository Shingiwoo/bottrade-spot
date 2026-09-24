from __future__ import annotations

import pytest

from screener_v33.spot_v4.sop_analysis_data_packet_v2 import (
    MODEL,
    PACKET_CLASS,
    SCHEMA_VERSION,
    SECTION_ORDER,
    build_packet,
    validate_packet,
)


def live_fixture():
    payload = {}
    for key in SECTION_ORDER:
        payload[key] = {"status": "COMPLETE", "fixture": key}
    payload["technical_smc"] = {
        "status": "COMPLETE",
        "required_order": ["D1", "12H", "8H", "6H", "4H", "1H", "15M", "5M"],
        "timeframes": {"1H": {"status": "COMPLETE"}},
    }
    return payload


def web_fixture():
    return {
        "ui": {
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "be_connected": False,
            "model": "SPOT_V4_CANONICAL_PRESENTATION_V1",
        },
        "rotation_candidates": [{"symbol": "TESTUSDT", "status": "EARLY_ROTATION"}],
        "open_positions": [],
        "ready_pending_positions": [],
        "observation_monitoring": [],
        "active_signals": [],
        "signal_history": [],
        "canonical_ready_count": 3,
        "market_movers": {"windows": {}},
    }


def test_packet_is_directly_bound_to_sop_v2_requirements_and_read_only():
    packet = build_packet(
        symbol="testusdt",
        live_data=live_fixture(),
        web_snapshot=web_fixture(),
        generated_at="2026-09-25T00:00:00Z",
        generated_at_wib="2026-09-25T07:00:00+07:00",
    )
    validate_packet(packet)

    assert packet["packet_version"] == MODEL
    assert packet["schema_version"] == SCHEMA_VERSION
    assert packet["packet_class"] == PACKET_CLASS
    assert packet["symbol"] == "TESTUSDT"
    assert packet["requirements"]["document"] == "SOP-ANALISIS-CRYPTO-v2.0.md"
    assert packet["requirements"]["section_order"] == list(SECTION_ORDER)
    assert packet["authority"]["read_only"] is True
    assert packet["authority"]["data_only"] is True
    assert packet["authority"]["reasoning_authority"] == "ASSISTANT"
    assert packet["authority"]["decision_authority"] == "NONE"
    assert packet["authority"]["execution_effect"] == "NONE"
    assert packet["completeness"]["complete_count"] == len(SECTION_ORDER)
    assert packet["completeness"]["analysis_ready"] is True
    assert len(packet["provenance"]["packet_sha256"]) == 64


def test_unified_bs_is_supplemental_only_and_symbol_bounded():
    packet = build_packet(
        symbol="TESTUSDT",
        live_data=live_fixture(),
        web_snapshot=web_fixture(),
    )
    context = packet["unified_bs_context"]
    assert context["role"] == "SUPPLEMENTAL_CONTEXT_ONLY"
    assert len(context["rotation_candidates"]) == 1
    assert context["rotation_candidates"][0]["symbol"] == "TESTUSDT"
    assert packet["source_policy"]["primary_live_market_source"] == (
        "BINANCE_PUBLIC_SPOT_AND_USDM_FUTURES"
    )


def test_external_research_sections_are_explicit_not_inferred():
    live = live_fixture()
    live["fundamental_catalyst"] = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION",
        "catalyst": None,
    }
    live["astro_bazi"] = {
        "status": "REQUIRES_EXTERNAL_VERIFICATION",
        "main_window": None,
    }
    packet = build_packet(symbol="TESTUSDT", live_data=live, web_snapshot=web_fixture())

    assert "fundamental_catalyst" in packet["completeness"]["incomplete_or_external_sections"]
    assert "astro_bazi" in packet["completeness"]["incomplete_or_external_sections"]
    assert packet["completeness"]["analysis_ready"] is True


def test_missing_required_section_fails_closed():
    live = live_fixture()
    del live["flow_positioning"]
    with pytest.raises(ValueError, match="SOP_DATA_PACKET_REQUIRED_SECTIONS_MISSING"):
        build_packet(symbol="TESTUSDT", live_data=live)


def test_supplemental_web_authority_drift_fails_closed():
    web = web_fixture()
    web["ui"]["decision_authority"] = "ACTIVE"
    with pytest.raises(ValueError, match="SOP_DATA_PACKET_WEB_DECISION_AUTHORITY_INVALID"):
        build_packet(symbol="TESTUSDT", live_data=live_fixture(), web_snapshot=web)
