from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.lane_parent_thesis_lifecycle_v1 import (
    DECISION_AUTHORITY,
    build_parent_thesis_registry,
)

NOW = datetime(2026, 10, 7, 0, 0, tzinfo=UTC)


def _htf(cutoff=None, close=98.0):
    cutoff = cutoff or NOW - timedelta(minutes=1)
    snap = {
        "status": "PASS",
        "available": True,
        "causal_boundary_verified": True,
        "latest_close": close,
        "closed_bar_cutoff": cutoff.isoformat(),
        "timeframe": "4h",
    }
    return {
        "status": "PASS",
        "complete": True,
        "causal_boundary_verified": True,
        "timeframes": {"4h": snap},
    }


def _generation(gid="UG-1", market_context_id="MC-1"):
    return {
        "opportunity_id": "UO-1",
        "market_context_id": market_context_id,
        "symbol": "ALICEUSDT",
        "side": "LONG",
        "lifecycle_state": "GENERATION_ACTIVE_RESEARCH",
        "entry_reference_observed": 100.0,
        "generation": {
            "generation_id": gid,
            "generation_seq": 1,
            "status": "ACTIVE_RESEARCH",
        },
        "last_terminal_generation": None,
    }


def _qualification(gid="UG-1", market_context_id="MC-1", passed=True):
    return {
        "opportunity_id": "UO-1",
        "generation_id": gid,
        "market_context_id": market_context_id,
        "symbol": "ALICEUSDT",
        "side": "LONG",
        "lane": "SWING",
        "qualification_status": (
            "QUALIFIED_RESEARCH_CANDIDATE" if passed else "WAIT_ENTRY_POLICY"
        ),
        "qualification_pass": passed,
        "thesis_invalidation": {
            "scope": "THESIS",
            "timeframe": "4h",
            "anchor": {"price": 95.0, "timeframe": "4h"},
        },
    }


def _state(generation, qualification, evidence, prior=None, now=NOW):
    return build_parent_thesis_registry(
        generation_state={
            "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
            "evaluated_at": now.isoformat(),
            "contexts": [generation],
        },
        qualification_state={
            "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
            "evaluated_at": now.isoformat(),
            "contexts": [qualification],
        },
        qualification_evidence_state=evidence,
        prior_state=prior,
        evaluated_at=now + timedelta(seconds=5),
    )


def _evidence(gid="UG-1", market_context_id="MC-1", packet=None, now=NOW):
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
        "evaluated_at": now.isoformat(),
        "contexts": [{
            "opportunity_id": "UO-1",
            "generation_id": gid,
            "market_context_id": market_context_id,
            "native_htf_structure": packet or _htf(),
        }],
    }


def test_parent_thesis_is_promoted_dependency_but_does_not_mutate_ready():
    state = _state(_generation(), _qualification(), _evidence())
    row = state["contexts"][0]

    assert DECISION_AUTHORITY == "CANONICAL_MEDIUM_SWING_PARENT_THESIS"
    assert state["shadow_only"] is False
    assert state["canonical_consumer_gate"] == "PHASE7_PHASE8_CANONICAL_ADMISSION"
    assert state["ready_mutation"] is False
    assert row["canonical_parent_eligible"] is True
    assert row["canonical_dependency_status"] == "PARENT_THESIS_ACTIVE_EXACT_CHILD"


def test_parent_thesis_missing_evidence_fails_closed():
    try:
        _state(_generation(), _qualification(), None)
    except ValueError as exc:
        assert str(exc) == "PARENT_THESIS_EVIDENCE_REQUIRED"
    else:
        raise AssertionError("missing evidence must fail closed")


def test_parent_thesis_market_context_mismatch_is_not_eligible():
    state = _state(
        _generation(market_context_id="MC-1"),
        _qualification(market_context_id="MC-1"),
        _evidence(market_context_id="MC-STALE"),
    )
    row = state["contexts"][0]

    assert row["thesis_state"] == "WAIT_ENTRY"
    assert row["canonical_parent_eligible"] is False
    assert row["thesis_health"]["source"] == "UNAVAILABLE"


def test_parent_thesis_future_htf_cutoff_is_not_eligible():
    first = _state(_generation(), _qualification(), _evidence())
    future_packet = _htf(cutoff=NOW + timedelta(hours=1), close=99.0)
    evidence = _evidence(packet=future_packet, now=NOW + timedelta(minutes=10))

    current = build_parent_thesis_registry(
        generation_state={
            "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
            "evaluated_at": (NOW + timedelta(minutes=10)).isoformat(),
            "contexts": [_generation()],
        },
        qualification_state={
            "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
            "evaluated_at": (NOW + timedelta(minutes=10)).isoformat(),
            "contexts": [_qualification()],
        },
        qualification_evidence_state=evidence,
        prior_state=deepcopy(first),
        evaluated_at=NOW + timedelta(minutes=10, seconds=5),
    )
    row = current["contexts"][0]

    assert row["thesis_state"] == "WAIT_ENTRY"
    assert row["canonical_parent_eligible"] is False
    assert row["thesis_health"]["reason"] == "THESIS_TIMEFRAME_CAUSAL_CUTOFF_INVALID"
