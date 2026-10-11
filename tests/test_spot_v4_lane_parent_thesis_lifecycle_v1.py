from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.lane_parent_thesis_lifecycle_v1 import (
    MODEL,
    build_parent_thesis_registry,
    classify_parent_thesis_changes,
)


NOW = datetime(2026, 10, 6, 13, 30, tzinfo=UTC)


def _generation(
    generation_id: str,
    *,
    seq: int = 1,
    origin: float = 100.0,
):
    return {
        "generation_id": generation_id,
        "generation_seq": seq,
        "parent_generation_id": None,
        "started_at": NOW.isoformat(),
        "origin_reference": origin,
        "generation_anchor_5m": {
            "price": origin * 0.99,
            "timeframe": "5m",
        },
        "thesis_anchor_15m": {
            "price": origin * 0.97,
            "timeframe": "15m",
        },
        "status": "ACTIVE_RESEARCH",
        "terminal_at": None,
        "terminal_reason": None,
    }


def _generation_row(
    *,
    generation_id: str | None = "UG-1",
    lifecycle: str = "GENERATION_ACTIVE_RESEARCH",
    reference: float = 100.0,
    terminal_id: str | None = None,
    terminal_reason: str = "GENERATION_INVALIDATED_5M",
    market_context_id: str = "MC-1",
):
    generation = _generation(generation_id) if generation_id else None
    terminal = None
    if terminal_id:
        terminal = _generation(terminal_id)
        terminal["status"] = "TERMINAL_RESEARCH"
        terminal["terminal_at"] = (NOW + timedelta(minutes=5)).isoformat()
        terminal["terminal_reason"] = terminal_reason
    return {
        "opportunity_id": "UO-1",
        "market_context_id": market_context_id,
        "symbol": "ALICEUSDT",
        "side": "LONG",
        "lifecycle_state": lifecycle,
        "entry_reference_observed": reference,
        "generation_seq": 1 if generation_id else 1,
        "generation": generation,
        "last_terminal_generation": terminal,
    }


def _generation_state(row, *, at=NOW):
    return {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "schema_version": "1.4.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row],
    }


def _qualification_row(
    *,
    generation_id: str | None = "UG-1",
    lane: str | None = "SWING",
    status: str = "QUALIFIED_RESEARCH_CANDIDATE",
    passed: bool = True,
    market_context_id: str = "MC-1",
    thesis_price: float | None = 95.0,
    thesis_tf: str = "4h",
):
    thesis = None
    if thesis_price is not None:
        thesis = {
            "scope": "THESIS",
            "source_scope": "NATIVE_HTF_STRUCTURE",
            "timeframe": thesis_tf,
            "anchor": {
                "price": thesis_price,
                "timeframe": thesis_tf,
                "confirmed_at": (NOW - timedelta(hours=1)).isoformat(),
            },
            "provenance": "S2_NATIVE_HTF_SNR_BUFFERED_STRUCTURE",
            "causal_boundary_verified": True,
            "canonical_sl": False,
            "stop_widening": "FORBIDDEN",
        }
    return {
        "opportunity_id": "UO-1",
        "generation_id": generation_id,
        "market_context_id": market_context_id,
        "symbol": "ALICEUSDT",
        "side": "LONG",
        "lane": lane,
        "qualification_status": status,
        "qualification_pass": passed,
        "thesis_invalidation": thesis,
    }


def _qualification_state(row, *, at=NOW):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "schema_version": "1.8.0",
        "evaluated_at": at.isoformat(),
        "contexts": [row],
    }


def _evidence_state(qualification_row, *, at=NOW):
    generation_id = qualification_row.get("generation_id")
    contexts = []
    if generation_id:
        contexts.append({
            "opportunity_id": qualification_row.get("opportunity_id"),
            "generation_id": generation_id,
            "market_context_id": qualification_row.get("market_context_id"),
            "native_htf_structure": _htf(),
        })
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
        "schema_version": "1.5.0",
        "evaluated_at": at.isoformat(),
        "contexts": contexts,
    }


def _htf(*, close_4h=98.0, close_1h=99.0, close_1d=101.0):
    def snap(close, tf):
        return {
            "status": "PASS",
            "available": True,
            "causal_boundary_verified": True,
            "latest_close": close,
            "closed_bar_cutoff": (NOW - timedelta(minutes=1)).isoformat(),
            "timeframe": tf,
        }

    return {
        "status": "PASS",
        "complete": True,
        "causal_boundary_verified": True,
        "timeframes": {
            "1h": snap(close_1h, "1h"),
            "4h": snap(close_4h, "4h"),
            "1d": snap(close_1d, "1d"),
        },
    }


def _build(
    *,
    generation_row=None,
    qualification_row=None,
    prior=None,
    htf=None,
    at=NOW,
):
    generation_row = generation_row or _generation_row()
    qualification_row = qualification_row or _qualification_row()
    return build_parent_thesis_registry(
        generation_state=_generation_state(
            generation_row,
            at=at,
        ),
        qualification_state=_qualification_state(
            qualification_row,
            at=at,
        ),
        qualification_evidence_state=_evidence_state(
            qualification_row,
            at=at,
        ),
        prior_state=prior,
        current_htf_by_symbol=(
            {"ALICEUSDT": htf}
            if htf is not None
            else None
        ),
        evaluated_at=at + timedelta(seconds=5),
    )


def test_s5_initial_swing_parent_opens_active_with_frozen_htf_thesis():
    state = _build()
    row = state["contexts"][0]

    assert state["model"] == MODEL
    assert row["thesis_state"] == "ACTIVE"
    assert row["lane"] == "SWING"
    assert row["generation_id"] == "UG-1"
    assert row["root_generation_id"] == "UG-1"
    assert row["thesis_invalidation"]["timeframe"] == "4h"
    assert row["thesis_invalidation"]["anchor"]["price"] == 95.0
    assert row["thesis_invalidation_frozen"] is True
    assert row["execution_attempt_count"] == 1
    assert row["fresh_generation_required"] is False
    assert row["ready_mutation"] is False
    assert row["paper_mutation"] is False
    assert row["live_order_change"] is False


def test_alice_style_execution_failure_preserves_parent_and_requires_fresh_generation():
    first = _build()
    thesis_id = first["contexts"][0]["thesis_id"]

    later = NOW + timedelta(minutes=10)
    failed_generation = _generation_row(
        generation_id=None,
        lifecycle="WAIT_REQUALIFICATION",
        reference=97.0,
        terminal_id="UG-1",
    )
    wait_qualification = _qualification_row(
        generation_id=None,
        lane=None,
        status="WAIT_ENTRY_POLICY",
        passed=False,
        thesis_price=None,
    )
    second = _build(
        generation_row=failed_generation,
        qualification_row=wait_qualification,
        prior=first,
        htf=_htf(close_4h=98.0),
        at=later,
    )
    row = second["contexts"][0]

    assert row["thesis_id"] == thesis_id
    assert row["thesis_state"] == "EXECUTION_FAILED_WAIT_REENTRY"
    assert row["generation_id"] is None
    assert row["execution_failed_generation_id"] == "UG-1"
    assert row["last_execution_generation_id"] == "UG-1"
    assert row["reentry_eligible"] is True
    assert row["fresh_generation_required"] is True
    assert row["new_thesis_required"] is False
    assert "CHILD_EXECUTION_FAILED_PARENT_THESIS_PRESERVED" in row["reason_codes"]


def test_alice_style_fresh_generation_reentry_keeps_same_parent_thesis_id():
    first = _build()
    failed = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=97.0,
            terminal_id="UG-1",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=first,
        htf=_htf(close_4h=98.0),
        at=NOW + timedelta(minutes=10),
    )

    fresh_row = _generation_row(
        generation_id="UG-2",
        lifecycle="GENERATION_ACTIVE_RESEARCH",
        reference=99.0,
        market_context_id="MC-2",
    )
    fresh_row["generation"]["generation_seq"] = 2
    fresh_row["generation"]["parent_generation_id"] = "UG-1"
    fresh_qualification = _qualification_row(
        generation_id="UG-2",
        lane="SWING",
        status="QUALIFIED_RESEARCH_CANDIDATE",
        passed=True,
        market_context_id="MC-2",
        thesis_price=95.0,
        thesis_tf="4h",
    )
    third = _build(
        generation_row=fresh_row,
        qualification_row=fresh_qualification,
        prior=failed,
        htf=_htf(close_4h=99.0),
        at=NOW + timedelta(minutes=20),
    )
    row = third["contexts"][0]

    assert row["thesis_id"] == first["contexts"][0]["thesis_id"]
    assert row["thesis_state"] == "ACTIVE"
    assert row["generation_id"] == "UG-2"
    assert row["last_execution_generation_id"] == "UG-2"
    assert row["successful_reentry_count"] == 1
    assert row["execution_attempt_count"] == 2
    assert row["fresh_generation_required"] is False
    assert row["stale_generation_reuse_blocked"] is False
    assert "FRESH_CHILD_EXECUTION_REENTRY_ACCEPTED" in row["reason_codes"]


def test_stale_generation_cannot_be_reused_after_execution_failure():
    first = _build()
    failed = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=97.0,
            terminal_id="UG-1",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=first,
        htf=_htf(close_4h=98.0),
        at=NOW + timedelta(minutes=10),
    )

    stale = _build(
        generation_row=_generation_row(
            generation_id="UG-1",
            lifecycle="GENERATION_ACTIVE_RESEARCH",
            reference=99.0,
        ),
        qualification_row=_qualification_row(
            generation_id="UG-1",
            lane="SWING",
            passed=True,
        ),
        prior=failed,
        htf=_htf(close_4h=99.0),
        at=NOW + timedelta(minutes=20),
    )
    row = stale["contexts"][0]

    assert row["thesis_state"] == "EXECUTION_FAILED_WAIT_REENTRY"
    assert row["stale_generation_reuse_blocked"] is True
    assert row["reentry_eligible"] is False
    assert row["fresh_generation_required"] is True
    assert row["reason_codes"] == [
        "STALE_GENERATION_REUSE_BLOCKED",
        "FRESH_GENERATION_REQUIRED_FOR_REENTRY",
    ]


def test_legacy_phase4_15m_thesis_failure_is_not_parent_swing_invalidation():
    first = _build()

    legacy_terminal = _generation_row(
        generation_id=None,
        lifecycle="THESIS_INVALIDATED_RESEARCH",
        reference=96.0,
        terminal_id="UG-1",
        terminal_reason="THESIS_INVALIDATED_15M",
    )
    current = _build(
        generation_row=legacy_terminal,
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_THESIS_RESET",
            passed=False,
            thesis_price=None,
        ),
        prior=first,
        htf=_htf(close_4h=98.0),
        at=NOW + timedelta(minutes=10),
    )
    row = current["contexts"][0]

    assert row["thesis_state"] == "EXECUTION_FAILED_WAIT_REENTRY"
    assert row["thesis_health"]["state"] == "HEALTHY"
    assert row["reentry_eligible"] is True
    assert "LEGACY_15M_THESIS_FAILURE_NOT_PARENT_HTF_INVALIDATION" in row["reason_codes"]


def test_lsk_style_later_4h_close_invalidates_parent_and_blocks_reentry():
    first = _build()
    failed = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=97.0,
            terminal_id="UG-1",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=first,
        htf=_htf(close_4h=98.0),
        at=NOW + timedelta(minutes=10),
    )

    invalid = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=94.0,
            terminal_id="UG-1",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=failed,
        htf=_htf(close_4h=94.0),
        at=NOW + timedelta(hours=4),
    )
    row = invalid["contexts"][0]

    assert row["thesis_state"] == "INVALID"
    assert row["thesis_id"] == first["contexts"][0]["thesis_id"]
    assert row["thesis_health"]["confirmed_invalid"] is True
    assert row["thesis_health"]["timeframe"] == "4h"
    assert row["reentry_eligible"] is False
    assert row["new_thesis_required"] is True
    assert row["thesis_invalidated_at"] is not None
    assert "NO_REENTRY_FROM_TERMINAL_PARENT_THESIS" in row["reason_codes"]


def test_price_breach_without_htf_close_confirmation_only_degrades_parent():
    first = _build()
    degraded = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=94.0,
            terminal_id="UG-1",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=first,
        htf=None,
        at=NOW + timedelta(minutes=10),
    )
    row = degraded["contexts"][0]

    assert row["thesis_state"] == "DEGRADED"
    assert row["thesis_health"]["confirmed_invalid"] is False
    assert row["thesis_health"]["reason"] == "PRICE_BREACHED_THESIS_BOUNDARY_AWAIT_HTF_CLOSE"
    assert row["reentry_eligible"] is False
    assert row["new_thesis_required"] is False


def test_terminal_parent_never_resurrects_from_fresh_child_without_new_thesis():
    first = _build()
    invalid = deepcopy(first)
    invalid_row = invalid["contexts"][0]
    invalid_row["thesis_state"] = "INVALID"
    invalid_row["thesis_invalidated_at"] = (NOW + timedelta(hours=4)).isoformat()
    invalid_row["new_thesis_required"] = True

    fresh = _build(
        generation_row=_generation_row(
            generation_id="UG-2",
            lifecycle="GENERATION_ACTIVE_RESEARCH",
            reference=99.0,
        ),
        qualification_row=_qualification_row(
            generation_id="UG-2",
            lane="SWING",
            passed=True,
        ),
        prior=invalid,
        htf=_htf(close_4h=99.0),
        at=NOW + timedelta(hours=5),
    )
    row = fresh["contexts"][0]

    assert row["thesis_state"] == "INVALID"
    assert row["generation_id"] is None
    assert row["reentry_eligible"] is False
    assert row["new_thesis_required"] is True
    assert row["reason_codes"] == ["PARENT_THESIS_ALREADY_TERMINAL_NEW_THESIS_REQUIRED"]


def test_stale_initial_qualification_identity_cannot_create_parent_thesis():
    state = _build(
        generation_row=_generation_row(generation_id="UG-1"),
        qualification_row=_qualification_row(
            generation_id="UG-OLD",
            lane="SWING",
            passed=True,
        ),
    )
    assert state["contexts"] == []


def test_fresh_generation_requires_exact_market_context_before_reentry():
    first = _build()
    failed = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=97.0,
            terminal_id="UG-1",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=first,
        htf=_htf(close_4h=98.0),
        at=NOW + timedelta(minutes=10),
    )

    fresh_row = _generation_row(
        generation_id="UG-2",
        lifecycle="GENERATION_ACTIVE_RESEARCH",
        reference=99.0,
        market_context_id="MC-2",
    )
    current = _build(
        generation_row=fresh_row,
        qualification_row=_qualification_row(
            generation_id="UG-2",
            lane="SWING",
            passed=True,
            market_context_id="MC-STALE",
        ),
        prior=failed,
        htf=_htf(close_4h=99.0),
        at=NOW + timedelta(minutes=20),
    )
    row = current["contexts"][0]
    assert row["thesis_state"] == "WAIT_ENTRY"
    assert row["generation_id"] == "UG-2"
    assert row["reentry_eligible"] is False
    assert row["reason_codes"] == ["CURRENT_CHILD_GENERATION_NOT_EXACTLY_QUALIFIED"]


def test_fast_lane_does_not_create_parent_thesis_context():
    state = _build(
        qualification_row=_qualification_row(
            lane="FAST",
            thesis_price=None,
        )
    )
    assert state["contexts"] == []
    assert state["counts"]["parent_theses"] == 0


def test_parent_thesis_events_distinguish_execution_failure_reentry_and_terminal_thesis():
    first = _build()
    failed = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=97.0,
            terminal_id="UG-1",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=first,
        htf=_htf(close_4h=98.0),
        at=NOW + timedelta(minutes=10),
    )
    events = classify_parent_thesis_changes(first, failed)
    assert [event["event"] for event in events] == ["EXECUTION_FAILED_PARENT_THESIS_ALIVE"]

    fresh_row = _generation_row(generation_id="UG-2", reference=99.0, market_context_id="MC-2")
    fresh_row["generation"]["generation_seq"] = 2
    fresh = _build(
        generation_row=fresh_row,
        qualification_row=_qualification_row(
            generation_id="UG-2",
            lane="SWING",
            passed=True,
            market_context_id="MC-2",
        ),
        prior=failed,
        htf=_htf(close_4h=99.0),
        at=NOW + timedelta(minutes=20),
    )
    events = classify_parent_thesis_changes(failed, fresh)
    assert [event["event"] for event in events] == ["FRESH_CHILD_EXECUTION_REENTRY_OPENED"]

    terminal = _build(
        generation_row=_generation_row(
            generation_id=None,
            lifecycle="WAIT_REQUALIFICATION",
            reference=94.0,
            terminal_id="UG-2",
        ),
        qualification_row=_qualification_row(
            generation_id=None,
            lane=None,
            status="WAIT_ENTRY_POLICY",
            passed=False,
            thesis_price=None,
        ),
        prior=fresh,
        htf=_htf(close_4h=94.0),
        at=NOW + timedelta(hours=4),
    )
    events = classify_parent_thesis_changes(fresh, terminal)
    assert [event["event"] for event in events] == ["PARENT_THESIS_INVALIDATED"]


def test_c1_medium_healthy_4h_thesis_persists_while_15m_child_waits_then_qualifies():
    """C1: HTF parent persists through child WAIT; only later qualification activates it."""
    wait_qualification = _qualification_row(
        lane="MEDIUM",
        status="WAIT_EXECUTION_READINESS",
        passed=False,
        thesis_tf="1h",
    )
    initial = _build(qualification_row=wait_qualification)
    parent = initial["contexts"][0]
    assert parent["thesis_health"]["state"] == "HEALTHY"
    assert parent["thesis_state"] == "WAIT_ENTRY"
    assert parent["thesis_invalidation_frozen"] is True
    assert parent["canonical_parent_eligible"] is False
    assert parent["execution_attempt_count"] == 0

    waiting = _build(
        qualification_row=wait_qualification,
        prior=initial,
        htf=_htf(close_1h=99.0, close_4h=98.0),
        at=NOW + timedelta(minutes=10),
    )["contexts"][0]
    assert waiting["thesis_id"] == parent["thesis_id"]
    assert waiting["thesis_state"] == "WAIT_ENTRY"
    assert waiting["canonical_parent_eligible"] is False
    assert waiting["thesis_invalidation"] == parent["thesis_invalidation"]

    fresh_accepted = _qualification_row(
        lane="MEDIUM",
        status="QUALIFIED_RESEARCH_CANDIDATE",
        passed=True,
        thesis_tf="1h",
    )
    opened = _build(
        qualification_row=fresh_accepted,
        prior={"contexts": [waiting]},
        htf=_htf(close_1h=99.0, close_4h=98.0),
        at=NOW + timedelta(minutes=20),
    )["contexts"][0]
    assert opened["thesis_id"] == parent["thesis_id"]
    assert opened["thesis_state"] == "ACTIVE"
    assert opened["canonical_parent_eligible"] is True
    assert opened["ready_mutation"] is False


def test_c1_swing_child_wait_does_not_activate_or_hide_HTF_invalidation():
    """C1 negative: waiting 15M child cannot grant READY or override closed 4H failure."""
    wait_qualification = _qualification_row(
        lane="SWING",
        status="WAIT_EXECUTION_READINESS",
        passed=False,
        thesis_tf="4h",
    )
    initial = _build(qualification_row=wait_qualification)
    parent = initial["contexts"][0]
    assert parent["thesis_state"] == "WAIT_ENTRY"
    assert parent["thesis_invalidation_frozen"] is True
    assert parent["canonical_parent_eligible"] is False

    invalidated = _build(
        qualification_row=_qualification_row(lane="SWING", passed=True, thesis_tf="4h"),
        prior=initial,
        htf=_htf(close_4h=94.0),
        at=NOW + timedelta(minutes=10),
    )["contexts"][0]
    assert invalidated["thesis_id"] == parent["thesis_id"]
    assert invalidated["thesis_state"] == "INVALID"
    assert invalidated["new_thesis_required"] is True
    assert invalidated["canonical_parent_eligible"] is False
    assert invalidated["ready_mutation"] is False
