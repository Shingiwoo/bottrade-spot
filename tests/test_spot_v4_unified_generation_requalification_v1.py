from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
from pathlib import Path
import sys

import pytest

from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    MODEL,
    build_generation_registry,
    classify_generation_changes,
)

NOW = datetime(2026, 9, 22, 5, 30, tzinfo=UTC)


def _point(kind, label, price, at):
    return {
        "kind": kind,
        "label": label,
        "price": price,
        "time": at.isoformat(),
        "confirmed_at": at.isoformat(),
    }


def _phase3_row(
    *,
    oid="UO-A",
    symbol="AAAUSDT",
    reference=105.0,
    generation_anchor=100.0,
    thesis_anchor=95.0,
    disposition="GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE",
    observed=NOW,
    points5=None,
    points15=None,
    geometry_complete=True,
    support_geometry=None,
):
    return {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "schema_version": "1.0.0",
        "invalidation_research_id": "INV-" + oid,
        "opportunity_id": oid,
        "market_context_id": "MC-" + oid,
        "symbol": symbol,
        "side": "LONG",
        "source_class": "PURE_BS_ONLY",
        "sources": ["PURE_BS"],
        "market_data_as_of": observed.isoformat(),
        "entry_reference_observed": reference,
        "geometry_complete": geometry_complete,
        "research_disposition": disposition,
        "micro_invalidation_guard": {"state": "CLEAR"},
        "momentum_flow_guard": {
            "policy": "FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1",
            "gate_pass": True,
            "state": "MOMENTUM_FLOW_HEALTHY",
            "closed_bar_only": True,
            "uses_oi_or_funding_as_hard_gate": False,
        },
        "execution_readiness": {
            "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
            "gate_pass": True,
            "state": "EXECUTION_READY_NORMAL_RETEST",
            "mode": "NORMAL_RETEST",
            "causal_boundary_verified": True,
            "latest_15m_low_label": "HL",
            "latest_5m_high_label": "HH",
            "latest_5m_low_label": "HL",
            "uses_flow_or_momentum_inputs": False,
        },
        "support_resistance_geometry": support_geometry or {
            "schema_version": "1.1.0",
            "policy": "SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1",
            "available": True,
            "causal_boundary_verified": True,
            "nearest_support": {
                "bottom": 94.0,
                "top": 96.0,
                "timeframe": "15m",
                "zone_id": "15m:SUPPORT:test",
            },
            "structural_invalid_long": 93.5,
            "long_invalidation_buffer": 0.5,
            "inside_active_resistance": False,
            "nearest_resistance_room_pct": 8.0,
            "resistance_entry_gate": {
                "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
                "gate_pass": True,
                "state": "CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT",
                "inside_active_resistance": False,
            },
        },
        "generation_invalidation": {
            "scope": "GENERATION",
            "timeframe": "5m",
            "anchor": {
                "timeframe": "5m",
                "price": generation_anchor,
                "label": "HL",
                "pivot_at": (observed - timedelta(minutes=20)).isoformat(),
                "confirmed_at": (observed - timedelta(minutes=10)).isoformat(),
                "policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1",
            },
        },
        "thesis_invalidation": {
            "scope": "THESIS",
            "timeframe": "15m",
            "anchor": {
                "timeframe": "15m",
                "price": thesis_anchor,
                "label": "HL",
                "pivot_at": (observed - timedelta(minutes=45)).isoformat(),
                "confirmed_at": (observed - timedelta(minutes=30)).isoformat(),
                "policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1",
            },
        },
        "structure": {
            "5m": {"latest_points": points5 or []},
            "15m": {"latest_points": points15 or []},
        },
    }


def _phase3_state(*rows, observed=NOW):
    return {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": observed.isoformat(),
        "market_data_as_of": observed.isoformat(),
        "contexts": list(rows),
    }


def _opp(oid="UO-A", symbol="AAAUSDT", first_seen=None, current_move=1.0, peak_move=2.0):
    first_seen = first_seen or (NOW - timedelta(hours=1))
    return {
        "opportunity_id": oid,
        "symbol": symbol,
        "side": "LONG",
        "first_seen_at": first_seen.isoformat(),
        "sources": ["PURE_BS"],
        "source_provenance": [{
            "source": "PURE_BS",
            "price": 100.0,
            "payload": {
                "generation_id": "SG-upstream",
                "generation_trigger_at": first_seen.isoformat(),
                "current_move_pct": current_move,
                "peak_move_pct": peak_move,
            },
        }],
    }


def _opp_state(*rows):
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.0.0",
        "evaluated_at": NOW.isoformat(),
        "opportunities": list(rows),
    }


def _build(row=None, prior=None, opportunity=None, now=None):
    row = row or _phase3_row()
    opportunity = opportunity or _opp()
    return build_generation_registry(
        invalidation_state=_phase3_state(row, observed=_dt(row["market_data_as_of"])),
        opportunity_state=_opp_state(opportunity),
        prior_state=prior,
        evaluated_at=now or _dt(row["market_data_as_of"]) + timedelta(seconds=5),
    )


def _dt(value):
    return datetime.fromisoformat(str(value).replace("Z", "+00:00"))


def test_phase4_initializes_generation_without_authority():
    state = _build()
    assert state["model"] == MODEL
    row = state["contexts"][0]
    assert row["lifecycle_state"] == "GENERATION_ACTIVE_RESEARCH"
    assert row["generation_seq"] == 1
    assert row["generation_alive"] is True
    assert row["opportunity_persistent"] is True
    assert state["stop_widening"] == "FORBIDDEN"
    for key in (
        "opportunity_mutation", "strategy_mutation", "entry_mutation",
        "invalidation_mutation", "ready_mutation", "paper_mutation",
        "telegram_mutation", "be_mutation", "live_order_change",
    ):
        assert state[key] is False


def test_phase4_freezes_phase3_anchors_no_stop_widening():
    state = _build()
    gen = state["contexts"][0]["generation"]
    assert gen["generation_anchor_5m"]["price"] == pytest.approx(100.0)
    assert gen["thesis_anchor_15m"]["price"] == pytest.approx(95.0)
    assert gen["support_resistance_at_birth"]["structural_invalid_long"] == pytest.approx(93.5)
    assert gen["support_resistance_at_birth"]["nearest_support"]["timeframe"] == "15m"
    assert state["contexts"][0]["current_support_resistance_geometry"]["resistance_entry_gate"]["gate_pass"] is True
    assert state["contexts"][0]["current_execution_readiness"]["state"] == "EXECUTION_READY_NORMAL_RETEST"
    assert state["contexts"][0]["current_momentum_flow_guard"]["state"] == "MOMENTUM_FLOW_HEALTHY"
    assert gen["origin_reference"] == pytest.approx(105.0)


def test_phase4_generation_break_keeps_opportunity_alive():
    first = _build()
    later = NOW + timedelta(minutes=5)
    row = _phase3_row(reference=99.0, observed=later, generation_anchor=98.0, thesis_anchor=95.0)
    state = _build(row=row, prior=first, now=later + timedelta(seconds=5))
    cur = state["contexts"][0]
    assert cur["lifecycle_state"] == "WAIT_REQUALIFICATION"
    assert cur["generation_alive"] is False
    assert cur["thesis_alive"] is True
    assert cur["opportunity_persistent"] is True
    assert cur["last_terminal_generation"]["terminal_reason"] == "GENERATION_INVALIDATED_5M"


def test_phase4_thesis_break_is_separate_from_generation_break():
    first = _build()
    later = NOW + timedelta(minutes=5)
    row = _phase3_row(reference=94.0, observed=later, generation_anchor=93.0, thesis_anchor=92.0)
    state = _build(row=row, prior=first, now=later + timedelta(seconds=5))
    cur = state["contexts"][0]
    assert cur["lifecycle_state"] == "THESIS_INVALIDATED_RESEARCH"
    assert cur["thesis_alive"] is False
    assert cur["opportunity_persistent"] is True
    assert cur["last_terminal_generation"]["terminal_reason"] == "THESIS_INVALIDATED_15M"


def _wait_requalification_state(origin=100.0, terminal_at=None):
    terminal_at = terminal_at or NOW
    return {
        "model": MODEL,
        "schema_version": "1.0.0",
        "evaluated_at": terminal_at.isoformat(),
        "contexts": [{
            "opportunity_id": "UO-A",
            "symbol": "AAAUSDT",
            "generation_seq": 1,
            "generation": None,
            "last_terminal_generation": {
                "generation_id": "UG-old",
                "generation_seq": 1,
                "origin_reference": origin,
                "generation_anchor_5m": {"price": 98.0, "timeframe": "5m"},
                "thesis_anchor_15m": {"price": 95.0, "timeframe": "15m"},
                "status": "TERMINAL_RESEARCH",
                "terminal_at": terminal_at.isoformat(),
                "terminal_reason": "GENERATION_INVALIDATED_5M",
            },
            "generation_alive": False,
            "thesis_alive": True,
            "opportunity_persistent": True,
            "wait_since": terminal_at.isoformat(),
            "lifecycle_state": "WAIT_REQUALIFICATION",
        }],
    }


def test_phase4_fresh_5m_requalification_opens_next_generation():
    prior = _wait_requalification_state(origin=100.0)
    later = NOW + timedelta(minutes=20)
    low = _point("LOW", "LL", 97.5, NOW + timedelta(minutes=5))
    hh = _point("HIGH", "HH", 101.0, NOW + timedelta(minutes=10))
    row = _phase3_row(
        reference=101.5, generation_anchor=97.5, thesis_anchor=95.0,
        observed=later, points5=[low, hh],
    )
    state = _build(row=row, prior=prior, now=later + timedelta(seconds=5))
    cur = state["contexts"][0]
    assert cur["generation_seq"] == 2
    assert cur["generation_alive"] is True
    assert cur["generation"]["parent_generation_id"] == "UG-old"
    assert cur["lifecycle_state"] == "GENERATION_ACTIVE_RESEARCH"


def test_phase4_anti_chase_holds_reentry_without_fresh_15m_rebase():
    prior = _wait_requalification_state(origin=100.0)
    later = NOW + timedelta(minutes=20)
    low = _point("LOW", "HL", 101.0, NOW + timedelta(minutes=5))
    hh = _point("HIGH", "HH", 104.0, NOW + timedelta(minutes=10))
    row = _phase3_row(
        reference=104.0, generation_anchor=101.0, thesis_anchor=96.0,
        observed=later, points5=[low, hh], points15=[],
    )
    state = _build(row=row, prior=prior, now=later + timedelta(seconds=5))
    cur = state["contexts"][0]
    assert cur["lifecycle_state"] == "WAIT_REBASE_CANDIDATE"
    assert cur["generation_alive"] is False
    assert cur["anti_chase"]["state"] == "CHASE_PREMIUM_WITHOUT_REBASE"
    assert cur["anti_chase"]["reentry_premium_pct"] == pytest.approx(4.0)


def test_phase4_fresh_15m_rebase_allows_premium_reentry_candidate():
    prior = _wait_requalification_state(origin=100.0)
    later = NOW + timedelta(minutes=35)
    low5 = _point("LOW", "HL", 101.0, NOW + timedelta(minutes=5))
    hh5 = _point("HIGH", "HH", 104.0, NOW + timedelta(minutes=10))
    low15 = _point("LOW", "HL", 99.5, NOW + timedelta(minutes=15))
    hh15 = _point("HIGH", "HH", 104.5, NOW + timedelta(minutes=30))
    row = _phase3_row(
        reference=104.0, generation_anchor=101.0, thesis_anchor=99.5,
        observed=later, points5=[low5, hh5], points15=[low15, hh15],
    )
    state = _build(row=row, prior=prior, now=later + timedelta(seconds=5))
    cur = state["contexts"][0]
    assert cur["generation_seq"] == 2
    assert cur["generation_alive"] is True
    assert cur["anti_chase"]["state"] == "REBASED_AFTER_EXPANSION"


def test_phase4_wait_retest_blocks_fresh_generation():
    prior = _wait_requalification_state(origin=100.0)
    later = NOW + timedelta(minutes=20)
    low = _point("LOW", "HL", 97.5, NOW + timedelta(minutes=5))
    hh = _point("HIGH", "HH", 101.0, NOW + timedelta(minutes=10))
    row = _phase3_row(
        reference=101.5, generation_anchor=97.5, thesis_anchor=90.0,
        observed=later, points5=[low, hh],
        disposition="WAIT_RETEST_CANDIDATE",
    )
    state = _build(row=row, prior=prior, now=later + timedelta(seconds=5))
    assert state["contexts"][0]["lifecycle_state"] == "WAIT_RETEST_CANDIDATE"
    assert state["contexts"][0]["generation_alive"] is False


def test_phase4_identity_parity_mismatch_fails_closed():
    with pytest.raises(ValueError, match="PHASE4_OPPORTUNITY_ID_PARITY_MISMATCH"):
        build_generation_registry(
            invalidation_state=_phase3_state(_phase3_row(oid="UO-A")),
            opportunity_state=_opp_state(_opp(oid="UO-B")),
            evaluated_at=NOW + timedelta(seconds=5),
        )


def test_phase4_stale_upstream_fails_closed():
    old = NOW - timedelta(hours=1)
    with pytest.raises(ValueError, match="PHASE4_UPSTREAM_STALE"):
        build_generation_registry(
            invalidation_state=_phase3_state(_phase3_row(observed=old), observed=old),
            opportunity_state=_opp_state(_opp()),
            evaluated_at=NOW,
        )


def test_phase4_event_semantics_track_lifecycle_not_jitter():
    first = _build()
    events = classify_generation_changes(None, first)
    assert [event["event"] for event in events] == ["GENERATION_LIFECYCLE_INITIALIZED"]

    second = deepcopy(first)
    second["evaluated_at"] = (NOW + timedelta(minutes=5)).isoformat()
    second["contexts"][0]["entry_reference_observed"] = 105.01
    assert classify_generation_changes(first, second) == []

    second["contexts"][0]["lifecycle_state"] = "WAIT_REQUALIFICATION"
    changed = classify_generation_changes(first, second)
    assert changed[0]["event"] == "GENERATION_INVALIDATED"


def _load_runner_module():
    path = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_unified_generation_requalification_v1.py"
    )
    spec = importlib.util.spec_from_file_location("phase4_runner_lock_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_phase4_runner_serializes_state_writers(tmp_path):
    runner = _load_runner_module()
    with runner._exclusive_state_lock(tmp_path):
        lock_path = tmp_path / ".runner.lock"
        with lock_path.open("a+", encoding="utf-8") as second:
            with pytest.raises(BlockingIOError):
                fcntl.flock(second.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
