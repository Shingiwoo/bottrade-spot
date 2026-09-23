from __future__ import annotations

from screener_v33.spot_v4.unified_market_context_v1 import (
    USDTD_TELEMETRY_ONLY_POLICY,
    _context_completeness,
)


def _btc(complete: bool = True):
    return {"btc_context_complete": complete}


def _strength(complete: bool = True):
    return {"relative_strength_complete": complete}


def _coin(complete: bool = True):
    return {"closed_bar_cutoff_at": "2026-09-23T09:00:00Z" if complete else None}


def _usdt(*, complete: bool, policy: str = USDTD_TELEMETRY_ONLY_POLICY):
    return {
        "usdt_d_context_complete": complete,
        "usdt_d_riskoff_policy": policy,
        "usdt_d_available": complete,
    }


def test_stale_usdtd_telemetry_only_does_not_block_required_context() -> None:
    state = _context_completeness(
        btc=_btc(),
        usdt=_usdt(complete=False),
        strength=_strength(),
        coin=_coin(),
    )
    assert state["context_complete"] is True
    assert state["core_context_complete"] is True
    assert state["telemetry_context_complete"] is False
    assert state["usdt_d_gate_applied"] is False
    assert state["required_components"] == [
        "BTC",
        "COIN_CLOSED_BAR",
        "RELATIVE_STRENGTH",
    ]
    assert state["telemetry_only_components"] == ["USDT.D"]


def test_required_usdtd_policy_still_fails_closed_when_incomplete() -> None:
    state = _context_completeness(
        btc=_btc(),
        usdt=_usdt(complete=False, policy="APPLIED_CANONICAL_GATE_V1"),
        strength=_strength(),
        coin=_coin(),
    )
    assert state["context_complete"] is False
    assert state["usdt_d_gate_applied"] is True
    assert "USDT.D" in state["required_components"]


def test_incomplete_btc_still_blocks_with_telemetry_only_usdtd() -> None:
    state = _context_completeness(
        btc=_btc(False),
        usdt=_usdt(complete=False),
        strength=_strength(),
        coin=_coin(),
    )
    assert state["context_complete"] is False
    assert state["core_context_complete"] is False


def test_incomplete_relative_strength_still_blocks() -> None:
    state = _context_completeness(
        btc=_btc(),
        usdt=_usdt(complete=False),
        strength=_strength(False),
        coin=_coin(),
    )
    assert state["context_complete"] is False


def test_missing_coin_closed_bar_still_blocks() -> None:
    state = _context_completeness(
        btc=_btc(),
        usdt=_usdt(complete=False),
        strength=_strength(),
        coin=_coin(False),
    )
    assert state["context_complete"] is False


def test_available_usdtd_remains_observable_without_changing_core_result() -> None:
    state = _context_completeness(
        btc=_btc(),
        usdt=_usdt(complete=True),
        strength=_strength(),
        coin=_coin(),
    )
    assert state["context_complete"] is True
    assert state["telemetry_context_complete"] is True
    assert state["usdt_d_gate_applied"] is False
