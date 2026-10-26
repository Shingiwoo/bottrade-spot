from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import fcntl
import importlib.util
from pathlib import Path
import sys

import pytest

from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    GENERATION_REQUEST_CONSUMED,
    GENERATION_REQUEST_MODEL,
    GENERATION_SOURCE_SONAR,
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


def _opp(
    oid="UO-A",
    symbol="AAAUSDT",
    first_seen=None,
    current_move=1.0,
    peak_move=2.0,
    fsi_episode_id=None,
):
    first_seen = first_seen or (NOW - timedelta(hours=1))
    provenance = [{
        "source": "PURE_BS",
        "price": 100.0,
        "payload": {
            "generation_id": "SG-upstream",
            "generation_trigger_at": first_seen.isoformat(),
            "current_move_pct": current_move,
            "peak_move_pct": peak_move,
        },
    }]
    sources = ["PURE_BS"]
    if fsi_episode_id:
        sources.append("FAST_STRENGTH")
        provenance.append({
            "source": "FAST_STRENGTH",
            "price": 100.0,
            "payload": {"episode_id": fsi_episode_id},
        })
    return {
        "opportunity_id": oid,
        "symbol": symbol,
        "side": "LONG",
        "first_seen_at": first_seen.isoformat(),
        "sources": sources,
        "source_provenance": provenance,
    }


def _opp_state(*rows):
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.0.0",
        "evaluated_at": NOW.isoformat(),
        "opportunities": list(rows),
    }


def _build(
    row=None,
    prior=None,
    opportunity=None,
    now=None,
    generation_request_state=None,
):
    row = row or _phase3_row()
    opportunity = opportunity or _opp()
    return build_generation_registry(
        invalidation_state=_phase3_state(row, observed=_dt(row["market_data_as_of"])),
        opportunity_state=_opp_state(opportunity),
        prior_state=prior,
        generation_request_state=generation_request_state,
        evaluated_at=now or _dt(row["market_data_as_of"]) + timedelta(seconds=5),
    )


def _request_state(
    *,
    request_id="SGR-A",
    oid="UO-A",
    symbol="AAAUSDT",
    episode_id="FSI-A",
    decision_id="SD-A",
    action="DIRECT_ENTRY",
    observed=NOW,
):
    payload = {
        "request_id": request_id,
        "symbol": symbol,
        "opportunity_id": oid,
        "fast_strength_episode_id": episode_id,
        "sonar_decision_id": decision_id,
        "sonar_decision_at": observed.isoformat(),
        "sonar_evaluated_at": observed.isoformat(),
        "sonar_action": action,
        "generation_source": GENERATION_SOURCE_SONAR,
    }
    return {
        "model": GENERATION_REQUEST_MODEL,
        "schema_version": "1.0.0",
        "evaluated_at": observed.isoformat(),
        "rows": [{
            "model": GENERATION_REQUEST_MODEL,
            "schema_version": "1.0.0",
            "evaluated_at": observed.isoformat(),
            "symbol": symbol,
            "state": "GENERATION_REQUEST_READY",
            "request_ready": True,
            "request_id": request_id,
            "opportunity_id": oid,
            "fast_strength_episode_id": episode_id,
            "sonar_decision_id": decision_id,
            "sonar_decision_at": observed.isoformat(),
            "sonar_evaluated_at": observed.isoformat(),
            "sonar_action": action,
            "generation_request": payload,
        }],
    }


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


def test_s3_exact_request_provenance_is_frozen_into_initial_generation():
    request = _request_state()
    state = _build(opportunity=_opp(fsi_episode_id="FSI-A"), generation_request_state=request)
    row = state["contexts"][0]
    generation = row["generation"]
    assert generation["generation_source"] == GENERATION_SOURCE_SONAR
    assert generation["request_id"] == "SGR-A"
    assert generation["sonar_decision_id"] == "SD-A"
    assert generation["fast_strength_episode_id"] == "FSI-A"
    assert row["sonar_generation_request"]["consumption_state"] == GENERATION_REQUEST_CONSUMED
    assert state["counts"]["sonar_generation_requests_ready"] == 1
    assert state["counts"]["sonar_generation_requests_consumed"] == 1
    assert state["ready_mutation"] is False
    assert state["paper_mutation"] is False
    assert state["live_order_change"] is False


def test_s3_same_request_is_idempotent_and_reuses_generation():
    request = _request_state()
    first = _build(opportunity=_opp(fsi_episode_id="FSI-A"), generation_request_state=request)
    later = NOW + timedelta(minutes=1)
    second = _build(
        row=_phase3_row(reference=105.2, observed=later),
        prior=first,
        opportunity=_opp(fsi_episode_id="FSI-A"),
        generation_request_state=_request_state(observed=later),
        now=later + timedelta(seconds=5),
    )
    assert second["contexts"][0]["generation_seq"] == 1
    assert second["contexts"][0]["generation"]["generation_id"] == first["contexts"][0]["generation"]["generation_id"]
    assert second["contexts"][0]["sonar_generation_request"]["reason"] == "IDEMPOTENT_EXISTING_GENERATION_REUSE"


def test_s3_new_actionable_episode_supersedes_active_generation_with_fresh_identity():
    first = _build(opportunity=_opp(fsi_episode_id="FSI-OLD"))
    old_generation_id = first["contexts"][0]["generation"]["generation_id"]
    later = NOW + timedelta(minutes=2)
    request = _request_state(request_id="SGR-B", episode_id="FSI-NEW", decision_id="SD-B", observed=later)
    second = _build(
        row=_phase3_row(reference=106.0, generation_anchor=101.0, thesis_anchor=96.0, observed=later),
        prior=first,
        opportunity=_opp(fsi_episode_id="FSI-NEW"),
        generation_request_state=request,
        now=later + timedelta(seconds=5),
    )
    row = second["contexts"][0]
    assert row["generation_seq"] == 2
    assert row["generation"]["generation_id"] != old_generation_id
    assert row["generation"]["parent_generation_id"] == old_generation_id
    assert row["generation"]["request_id"] == "SGR-B"
    assert row["last_terminal_generation"]["terminal_reason"] == "SUPERSEDED_BY_SONAR_ACTIONABLE_EPISODE"
    assert row["generation"]["generation_anchor_5m"]["price"] == pytest.approx(101.0)
    assert row["sonar_generation_request"]["consumption_state"] == GENERATION_REQUEST_CONSUMED


def test_s3_new_episode_does_not_bypass_existing_anti_chase_rebase_rule():
    first = _build(opportunity=_opp(fsi_episode_id="FSI-OLD"))
    old_generation_id = first["contexts"][0]["generation"]["generation_id"]
    later = NOW + timedelta(minutes=2)
    request = _request_state(request_id="SGR-CHASE", episode_id="FSI-NEW", decision_id="SD-CHASE", observed=later)
    second = _build(
        row=_phase3_row(reference=110.0, generation_anchor=104.0, thesis_anchor=99.0, observed=later, points15=[]),
        prior=first,
        opportunity=_opp(fsi_episode_id="FSI-NEW"),
        generation_request_state=request,
        now=later + timedelta(seconds=5),
    )
    row = second["contexts"][0]
    assert row["generation_seq"] == 1
    assert row["generation"]["generation_id"] == old_generation_id
    assert row["anti_chase"]["state"] == "CHASE_PREMIUM_WITHOUT_REBASE"
    assert row["sonar_generation_request"]["consumption_state"] == "WAIT_PHASE4_ANTI_CHASE"


def test_s3_request_cannot_symbol_only_rebind_to_current_opportunity():
    state = _build(
        opportunity=_opp(fsi_episode_id="FSI-OLD"),
        generation_request_state=_request_state(episode_id="FSI-NEW"),
    )
    row = state["contexts"][0]
    assert row["generation_seq"] == 1
    assert row["generation"].get("request_id") is None
    assert row["sonar_generation_request"]["consumption_state"] == "WAIT_CURRENT_OPPORTUNITY_BINDING"
    assert row["sonar_generation_request"]["reason"] == "SONAR_REQUEST_CURRENT_OPPORTUNITY_EPISODE_MISMATCH"


def test_s3_terminal_generation_still_requires_existing_fresh_5m_requalification():
    prior = _wait_requalification_state(origin=100.0)
    later = NOW + timedelta(minutes=1)
    waiting = _build(
        row=_phase3_row(reference=101.0, observed=later, points5=[]),
        prior=prior,
        opportunity=_opp(fsi_episode_id="FSI-A"),
        generation_request_state=_request_state(observed=later),
        now=later + timedelta(seconds=5),
    )
    assert waiting["contexts"][0]["generation_alive"] is False
    assert waiting["contexts"][0]["sonar_generation_request"]["consumption_state"] == "WAIT_PHASE4_REQUALIFICATION"

    later2 = NOW + timedelta(minutes=20)
    low = _point("LOW", "HL", 97.5, NOW + timedelta(minutes=5))
    hh = _point("HIGH", "HH", 101.0, NOW + timedelta(minutes=10))
    opened = _build(
        row=_phase3_row(reference=101.5, generation_anchor=97.5, thesis_anchor=95.0, observed=later2, points5=[low, hh]),
        prior=waiting,
        opportunity=_opp(fsi_episode_id="FSI-A"),
        generation_request_state=_request_state(observed=later2),
        now=later2 + timedelta(seconds=5),
    )
    row = opened["contexts"][0]
    assert row["generation_seq"] == 2
    assert row["generation"]["request_id"] == "SGR-A"
    assert row["sonar_generation_request"]["consumption_state"] == GENERATION_REQUEST_CONSUMED


def test_s3_duplicate_ready_requests_for_one_opportunity_fail_closed():
    request = _request_state()
    duplicate = deepcopy(request["rows"][0])
    duplicate["request_id"] = "SGR-B"
    duplicate["generation_request"] = dict(duplicate["generation_request"])
    duplicate["generation_request"]["request_id"] = "SGR-B"
    request["rows"].append(duplicate)
    with pytest.raises(ValueError, match="PHASE4_SONAR_REQUEST_OPPORTUNITY_DUPLICATE"):
        _build(opportunity=_opp(fsi_episode_id="FSI-A"), generation_request_state=request)


def test_s3_stale_request_is_ignored_without_mutating_native_generation():
    old = NOW - timedelta(minutes=10)
    state = _build(
        opportunity=_opp(fsi_episode_id="FSI-A"),
        generation_request_state=_request_state(observed=old),
    )
    row = state["contexts"][0]
    assert row["generation_alive"] is True
    assert row["generation"].get("request_id") is None
    assert state["counts"]["sonar_generation_requests_ready"] == 0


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


def test_s6_generation_freezes_exact_owner_and_birth_causal_binding():
    state = _build()
    row = state["contexts"][0]
    generation = row["generation"]
    assert generation["owner_opportunity_id"] == "UO-A"
    assert generation["birth_market_context_id"] == "MC-UO-A"
    assert generation["birth_invalidation_research_id"] == "INV-UO-A"
    assert generation["birth_market_data_as_of"] == NOW.isoformat().replace("+00:00", "Z")
    assert state["generation_ownership_policy"] == "EXACT_OPPORTUNITY_ID_V1"
    assert state["cross_opportunity_generation_reuse"] is False


def test_s6_new_opportunity_same_symbol_does_not_inherit_old_generation():
    first = _build(
        row=_phase3_row(oid="UO-A", symbol="AAAUSDT"),
        opportunity=_opp(oid="UO-A", symbol="AAAUSDT"),
    )
    old_generation_id = first["contexts"][0]["generation"]["generation_id"]
    later = NOW + timedelta(minutes=5)
    second = build_generation_registry(
        invalidation_state=_phase3_state(
            _phase3_row(oid="UO-B", symbol="AAAUSDT", observed=later),
            observed=later,
        ),
        opportunity_state=_opp_state(
            _opp(oid="UO-B", symbol="AAAUSDT", first_seen=later)
        ),
        prior_state=first,
        evaluated_at=later + timedelta(seconds=5),
    )
    row = second["contexts"][0]
    assert row["opportunity_id"] == "UO-B"
    assert row["generation_seq"] == 1
    assert row["generation"]["generation_id"] != old_generation_id
    assert row["generation"]["owner_opportunity_id"] == "UO-B"
    assert row["generation"]["parent_generation_id"] is None


def test_s6_prior_generation_owner_mismatch_fails_closed():
    first = _build()
    corrupted = deepcopy(first)
    corrupted["contexts"][0]["generation"]["owner_opportunity_id"] = "UO-WRONG"
    later = NOW + timedelta(minutes=5)
    with pytest.raises(ValueError, match="PHASE4_PRIOR_GENERATION_OWNER_MISMATCH"):
        _build(
            row=_phase3_row(observed=later),
            prior=corrupted,
            now=later + timedelta(seconds=5),
        )


def test_s6_active_generation_gets_explicit_historical_close_when_opportunity_leaves():
    first = _build()
    later = NOW + timedelta(minutes=5)
    second = build_generation_registry(
        invalidation_state=_phase3_state(
            _phase3_row(oid="UO-B", symbol="AAAUSDT", observed=later),
            observed=later,
        ),
        opportunity_state=_opp_state(
            _opp(oid="UO-B", symbol="AAAUSDT", first_seen=later)
        ),
        prior_state=first,
        evaluated_at=later + timedelta(seconds=5),
    )
    events = classify_generation_changes(first, second)
    assert [event["event"] for event in events] == [
        "GENERATION_OWNERSHIP_ENDED",
        "GENERATION_LIFECYCLE_INITIALIZED",
    ]
    closed = events[0]
    assert closed["opportunity_id"] == "UO-A"
    assert closed["generation_owner_opportunity_id"] == "UO-A"
    assert closed["generation_id"] == first["contexts"][0]["generation"]["generation_id"]
    assert closed["generation_birth_market_context_id"] == "MC-UO-A"
    assert closed["lifecycle_state"] == "HISTORICAL_ONLY"
    assert closed["terminal_reason"] == "OPPORTUNITY_NOT_CURRENT"
    assert closed["historical_only"] is True
    assert closed["decision_authority"] == "NONE"
    assert closed["execution_effect"] == "NONE"


def test_s6_inactive_context_exit_does_not_invent_generation_close():
    prior = _wait_requalification_state()
    later = NOW + timedelta(minutes=5)
    current = build_generation_registry(
        invalidation_state=_phase3_state(
            _phase3_row(oid="UO-B", symbol="AAAUSDT", observed=later),
            observed=later,
        ),
        opportunity_state=_opp_state(
            _opp(oid="UO-B", symbol="AAAUSDT", first_seen=later)
        ),
        prior_state=prior,
        evaluated_at=later + timedelta(seconds=5),
    )
    events = classify_generation_changes(prior, current)
    assert all(
        not (
            event["event"] == "GENERATION_OWNERSHIP_ENDED"
            and event["opportunity_id"] == "UO-A"
        )
        for event in events
    )
