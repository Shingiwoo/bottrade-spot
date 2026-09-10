from __future__ import annotations

from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (
    format_invalid_entry_from_original,
    format_signal_entry,
    format_signal_update,
)


def _research_signal() -> dict:
    return {
        "model": "SPOT_V4_MULTI_STRATEGY_PAPER_LIFECYCLE_V1",
        "signal_id": "MSP-XEC-TEST",
        "symbol": "XECUSDT",
        "strategy_id": "MACRO_SCALP_V1",
        "state": "OPEN",
        "entry_reference": 7.54e-6,
        "invalid_below": 7.5086e-6,
        "fill_at": "2026-09-10T06:02:00Z",
        "highest_tp_hit": 0,
        "first_hit_at": {"TP1": None, "TP2": None, "TP3": None},
        "targets": [
            {"level": 1, "label": "TP1", "price": 7.6908e-6, "kind": "CANONICAL"},
            {"level": 2, "label": "TP2", "price": 8.0068e-6, "kind": "STRUCTURAL_OR_CANONICAL"},
            {"level": 3, "label": "TP3", "price": 8.4116e-6, "kind": "RESEARCH_EXTENSION"},
        ],
        "live_order_eligible": False,
    }


def test_legacy_msp_signal_fails_closed_to_research_presentation():
    signal = _research_signal()
    text = format_signal_entry(signal, rendered_at="2026-09-10T06:03:00Z")
    assert text.startswith("🧪 RESEARCH SIGNAL #MSP-XEC-TEST")
    assert "🔥 SIAP ENTRY" not in text
    assert "Status: 🧪 RESEARCH / PAPER" in text
    assert "Mode: SIMULATE ONLY" in text
    assert "TP3 [OBSERVASI]" in text


def test_canonical_ready_presentation_remains_unchanged():
    signal = _research_signal()
    signal.update(
        {
            "model": "SPOT_V4_CANONICAL_READY_FEED_ADAPTER_P4_V1",
            "signal_id": "V4R1-TEST",
            "signal_plane": "CANONICAL_READY",
            "canonical_execution_eligible": True,
        }
    )
    text = format_signal_entry(signal, rendered_at="2026-09-10T06:03:00Z")
    assert text.startswith("🔥 SIAP ENTRY #V4R1-TEST")
    assert "Status: ✅ READY" in text
    assert "Mode: PAPER TRADE" in text


def test_research_invalid_terminalizes_without_ready_semantics():
    signal = _research_signal()
    original = format_signal_entry(signal, rendered_at="2026-09-10T06:03:00Z")
    signal.update({"state": "INVALID", "invalid_at": "2026-09-10T06:12:00Z"})
    text = format_invalid_entry_from_original(
        original, signal, rendered_at="2026-09-10T06:13:00Z"
    )
    assert "Status: ❌ INVALID / CLOSED" in text
    assert "Status: 🧪 RESEARCH / PAPER" not in text
    assert "Mode: SIMULATE ONLY" in text


def test_research_update_uses_research_header():
    signal = _research_signal()
    signal["highest_tp_hit"] = 1
    signal["first_hit_at"]["TP1"] = "2026-09-10T06:05:00Z"
    text = format_signal_update(signal, rendered_at="2026-09-10T06:06:00Z")
    assert text.startswith("🧪 UPDATE RESEARCH #MSP-XEC-TEST")
    assert "🔥 UPDATE SIGNAL" not in text
