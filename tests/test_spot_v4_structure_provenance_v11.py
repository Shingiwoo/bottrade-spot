from __future__ import annotations

from screener_v33.spot_v4.structure_provenance_observability_v1 import (
    DECISION_TIME_TRIGGER_TYPE,
    SCHEMA_VERSION,
    build_structure_provenance,
)


def _event(kind: str, at: str, close: float, level: float) -> dict:
    return {
        "direction": "BULLISH",
        "kind": kind,
        "event_at": at,
        "close": close,
        "level": level,
        "break_pct": 0.5,
        "pivot_confirmed_at": "2026-09-10T07:00:00Z",
    }


def _smc() -> dict:
    return {
        "internal_execution": {
            "fresh_bullish_choch_then_bos": True,
            "bullish_choch": _event("CHOCH", "2026-09-10T07:10:00Z", 1.00, 0.99),
            "bullish_bos_after_choch": _event("BOS", "2026-09-10T07:20:00Z", 1.02, 1.01),
        },
        "setup_structure": {
            "fresh_bullish_choch_then_bos": True,
            "bullish_choch": _event("CHOCH", "2026-09-10T06:30:00Z", 0.98, 0.97),
            "bullish_bos_after_choch": _event("BOS", "2026-09-10T07:00:00Z", 1.00, 0.995),
        },
    }


def _base(**kwargs):
    params = {
        "smc_confluence": _smc(),
        "decision_at": "2026-09-10T07:30:00Z",
        "execution_tf": "5m",
        "setup_tf": "15m",
        "entry_trigger_tf": "5m",
        "identity": {"symbol": "TESTUSDT", "detection_id": "DET-test"},
    }
    params.update(kwargs)
    return build_structure_provenance(**params)


def test_schema_v11_and_macro_decision_boundary_fallback_are_explicit() -> None:
    result = _base()
    assert SCHEMA_VERSION == "1.1.0"
    assert result["entry_trigger_tf"] == "5m"
    assert result["entry_trigger_type"] == DECISION_TIME_TRIGGER_TYPE
    assert result["entry_trigger_at"] == "2026-09-10T07:30:00Z"
    assert result["entry_trigger_at_source"] == "DECISION_AT_CALLER_TRIGGER_BOUNDARY"
    assert result["structure_provenance_complete"] is True


def test_continuation_explicit_type_is_preserved_with_caller_timestamp() -> None:
    result = _base(entry_trigger_type="CLOSED_5M_BREAKOUT")
    assert result["entry_trigger_type"] == "CLOSED_5M_BREAKOUT"
    assert result["entry_trigger_at"] == "2026-09-10T07:30:00Z"
    assert result["entry_trigger_at_source"] == "DECISION_AT_CALLER_TRIGGER_BOUNDARY"
    assert result["structure_provenance_complete"] is True


def test_explicit_trigger_timestamp_is_preserved() -> None:
    result = _base(
        entry_trigger_type="CLOSED_5M_BREAKOUT",
        entry_trigger_at="2026-09-10T07:25:00Z",
    )
    assert result["entry_trigger_at"] == "2026-09-10T07:25:00Z"
    assert result["entry_trigger_at_source"] == "EXPLICIT_ENTRY_TRIGGER_AT"
    assert result["provenance_errors"] == []


def test_explicit_trigger_after_decision_fails_closed() -> None:
    result = _base(entry_trigger_at="2026-09-10T07:35:00Z")
    assert "ENTRY_TRIGGER_AFTER_DECISION" in result["provenance_errors"]
    assert result["structure_provenance_complete"] is False


def test_trigger_before_first_bos_fails_closed() -> None:
    result = _base(entry_trigger_at="2026-09-10T06:55:00Z")
    assert "ENTRY_TRIGGER_BEFORE_BOS" in result["provenance_errors"]
    assert result["structure_provenance_complete"] is False


def test_missing_structure_stays_incomplete_even_with_trigger_timestamp() -> None:
    result = _base(smc_confluence={})
    assert result["entry_trigger_at"] == "2026-09-10T07:30:00Z"
    assert result["structure_provenance_complete"] is False
    assert "first_choch_at" in result["missing_provenance_fields"]
    assert "first_bos_at" in result["missing_provenance_fields"]


def test_safety_and_outcome_firewall_remain_non_mutating() -> None:
    result = _base()
    assert result["execution_effect"] == "NONE"
    assert result["production_mutation"] is False
    assert result["strategy_mutation"] is False
    assert result["ready_mutation"] is False
    assert result["paper_execution_mutation"] is False
    assert result["telegram_mutation"] is False
    assert result["live_order_change"] is False
    assert result["selection_uses_outcome"] is False
    assert result["historical_reconstruction"] is False
    forbidden = {"mfe_pct", "mae_pct", "highest_tp_hit", "first_hit_at"}
    assert forbidden.isdisjoint(result)
