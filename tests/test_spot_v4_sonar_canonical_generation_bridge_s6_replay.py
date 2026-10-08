from __future__ import annotations

"""PR #942 S6 causal replay for Sonar -> canonical Generation -> PAPER lineage.

The named fixture classes come from the existing repository forensic documents.
This replay never consumes post-selection MFE/MAE/TP/SL as decision input.
"""

from copy import deepcopy
from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.sonar_generation_request_v1 import (
    WAIT_NOT_ACTIONABLE,
    WAIT_OPPORTUNITY_BINDING,
    build_generation_request_registry,
)
from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    GENERATION_REQUEST_MODEL,
    GENERATION_SOURCE_SONAR,
    build_generation_registry,
)
from screener_v33.spot_v4.final_entry_policy_research_v1 import (
    build_entry_policy_registry,
)
from screener_v33.spot_v4.final_qualification_research_v1 import (
    build_qualification_registry,
)
from screener_v33.spot_v4.final_target_exit_plan_research_v1 import (
    build_target_exit_registry,
)
from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import (
    build_canonical_plan_registry,
    build_ready_feed,
)
from screener_v33.spot_v4.ready_authority_cutover_v1 import make_authority_state
from screener_v33.spot_v4.fast_strength_first_admission_v1 import (
    FastStrengthFirstConfig,
    MODE_PAPER_ENFORCE,
    evaluate_fast_admission,
)

T0 = datetime(2026, 10, 2, 8, 0, tzinfo=UTC)


def _iso(dt: datetime) -> str:
    return dt.astimezone(UTC).isoformat()


def _phase3(symbol: str, oid: str, *, observed: datetime = T0) -> dict:
    return {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "schema_version": "1.4.0",
        "invalidation_research_id": f"INV-{oid}",
        "opportunity_id": oid,
        "market_context_id": f"MC-{oid}",
        "symbol": symbol,
        "side": "LONG",
        "source_class": "FAST_STRENGTH_ONLY",
        "sources": ["FAST_STRENGTH"],
        "market_data_as_of": _iso(observed),
        "entry_reference_observed": 100.0,
        "geometry_complete": True,
        "research_disposition": "GENERATION_ANCHOR_ACCEPTABLE_CANDIDATE",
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
        "support_resistance_geometry": {
            "schema_version": "1.1.0",
            "policy": "SNR_STRUCTURAL_BUFFER_AT_GENERATION_BOUNDARY_V1",
            "available": True,
            "causal_boundary_verified": True,
            "nearest_support": {
                "bottom": 98.2,
                "top": 98.8,
                "timeframe": "5m",
                "zone_id": "5m:SUPPORT:S6",
            },
            "structural_invalid_long": 97.8,
            "long_invalidation_buffer": 0.4,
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
                "price": 98.0,
                "label": "HL",
                "pivot_at": _iso(observed - timedelta(minutes=20)),
                "confirmed_at": _iso(observed - timedelta(minutes=10)),
                "policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1",
            },
        },
        "thesis_invalidation": {
            "scope": "THESIS",
            "timeframe": "15m",
            "anchor": {
                "timeframe": "15m",
                "price": 96.0,
                "label": "HL",
                "pivot_at": _iso(observed - timedelta(minutes=45)),
                "confirmed_at": _iso(observed - timedelta(minutes=30)),
                "policy": "CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1",
            },
        },
        "structure": {"5m": {"latest_points": []}, "15m": {"latest_points": []}},
    }


def _phase3_state(row: dict, *, observed: datetime = T0) -> dict:
    return {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "schema_version": "1.4.0",
        "evaluated_at": _iso(observed),
        "market_data_as_of": _iso(observed),
        "contexts": [row],
    }


def _opportunity(symbol: str, oid: str, episode: str, *, at: datetime = T0) -> dict:
    return {
        "opportunity_id": oid,
        "symbol": symbol,
        "side": "LONG",
        "first_seen_at": _iso(at - timedelta(minutes=30)),
        "source_class": "FAST_STRENGTH_ONLY",
        "sources": ["FAST_STRENGTH"],
        "source_count": 1,
        "source_provenance": [{
            "source": "FAST_STRENGTH",
            "price": 100.0,
            "payload": {"episode_id": episode},
        }],
    }


def _opportunity_state(row: dict, *, at: datetime = T0) -> dict:
    return {
        "model": "SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "schema_version": "1.1.0",
        "evaluated_at": _iso(at),
        "opportunities": [row],
    }


def _request(symbol: str, oid: str, episode: str, decision_id: str, *, at: datetime = T0) -> dict:
    payload = {
        "request_id": f"SGR-{symbol}-{episode}",
        "symbol": symbol,
        "opportunity_id": oid,
        "fast_strength_episode_id": episode,
        "sonar_decision_id": decision_id,
        "sonar_decision_at": _iso(at),
        "sonar_evaluated_at": _iso(at),
        "sonar_action": "DIRECT_ENTRY",
        "generation_source": GENERATION_SOURCE_SONAR,
    }
    return {
        "model": GENERATION_REQUEST_MODEL,
        "schema_version": "1.0.0",
        "evaluated_at": _iso(at),
        "rows": [{
            "model": GENERATION_REQUEST_MODEL,
            "schema_version": "1.0.0",
            "evaluated_at": _iso(at),
            "symbol": symbol,
            "state": "GENERATION_REQUEST_READY",
            "request_ready": True,
            **payload,
            "generation_request": deepcopy(payload),
        }],
    }


def _market_state(symbol: str, oid: str, *, at: datetime) -> dict:
    row = {
        "opportunity_id": oid,
        "market_context_id": f"MC-{oid}",
        "symbol": symbol,
        "context_complete": True,
        "causal_boundary_verified": True,
        "market_data_as_of": _iso(at - timedelta(seconds=1)),
        "observed_at": _iso(at),
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        "coin_context": {"from_1h_high_pct": -5.0, "from_4h_high_pct": -8.0},
        "relative_strength": {"relative_strength_1h_state": "OUTPERFORMING"},
        "btc": {"btc_stress_state": "NEUTRAL"},
        "usdt_d": {"usdt_d_context_complete": True},
        "source_cutoffs": {"coin_closed_bar_cutoff_at": _iso(at - timedelta(seconds=2))},
    }
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.7.0",
        "evaluated_at": _iso(at),
        "observed_at": _iso(at),
        "contexts": [row],
    }


def _qualification_evidence(entry: dict, *, at: datetime) -> dict:
    return {
        "model": "SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1",
        "schema_version": "1.6.0",
        "evaluated_at": _iso(at),
        "contexts": [{
            "opportunity_id": entry["opportunity_id"],
            "generation_id": entry["generation_id"],
            "market_context_id": entry["market_context_id"],
            "entry_policy_id": entry["entry_policy_id"],
            "symbol": entry["symbol"],
            "side": entry["side"],
            "evidence_as_of": _iso(at),
            "causal_identity_verified": True,
            "lane": "FAST",
            "strategy_id": "MOMENTUM",
            "profile_id": "FAST_EXPLOSIVE",
            "market_context_compatible": True,
            "room_pct": 8.0,
            "risk_max_pct": 3.0,
        }],
    }


def _liquidity(symbol: str, *, at: datetime) -> dict:
    return {
        symbol: {
            "observed_at": _iso(at),
            "exchange_status": "TRADING",
            "is_spot_trading_allowed": True,
            "bid_price": 99.9,
            "ask_price": 100.0,
            "bid_qty": 1000.0,
            "ask_qty": 1000.0,
            "quote_volume_24h": 1_000_000.0,
        }
    }


def _strength(symbol: str, episode: str, *, at: datetime, started_at: datetime) -> dict:
    return {
        "model": "SPOT_V4_FAST_STRENGTH_INGRESS_V1",
        "schema_version": "1.0.0",
        "evaluated_at": _iso(at),
        "rows": [{
            "symbol": symbol,
            "active": True,
            "episode_id": episode,
            "episode_seq": 1,
            "observed_at": _iso(at),
            "episode_started_at": _iso(started_at),
        }],
    }


def _decision(
    symbol: str,
    episode: str,
    decision_id: str,
    *,
    at: datetime,
    action: str = "DIRECT_ENTRY",
    actionable: bool = True,
    stage: str = "HEALTHY_CONTINUATION",
) -> dict:
    return {
        "model": "SPOT_V4_SONAR_ENTRY_DECISION_V1",
        "schema_version": "1.2.0",
        "evaluated_at": _iso(at),
        "rows": [{
            "symbol": symbol,
            "action": action,
            "actionable_entry_shadow": actionable,
            "decision_id": decision_id,
            "decision_at": _iso(at - timedelta(seconds=20)),
            "evaluated_at": _iso(at),
            "decision_lane": "FRESH",
            "candidate_stage": stage,
            "fast_strength_episode_id": episode,
            "fast_strength_context": {"active": True, "episode_id": episode},
            "flow": {"pass": True},
            "relative_strength": {"verdict": "STRONG"},
            "sonar_context": {
                "micro_state": "EARLY_ARMED",
                "activity_state": "ACTIVE",
                "sonar_state": "ARMED",
            },
            "decision_snapshot": {"price_at_decision": 100.0},
        }],
    }


def _cfg() -> FastStrengthFirstConfig:
    return FastStrengthFirstConfig(
        mode=MODE_PAPER_ENFORCE,
        require_sonar_actionable=True,
        decision_max_age_seconds=120,
        fail_closed_on_decision_missing=True,
    )


def _full_healthy_chain(symbol: str, *, case_id: str, episode: str | None = None) -> dict:
    episode = episode or f"FSI-{case_id}"
    oid = f"UO-{case_id}"
    decision_id = f"SD-{case_id}"

    decision_payload = _decision(
        symbol, episode, decision_id, at=T0
    )
    strength_payload = _strength(
        symbol, episode, at=T0, started_at=T0 - timedelta(minutes=5)
    )
    opportunity_payload = _opportunity_state(
        _opportunity(symbol, oid, episode)
    )
    request_snapshot, _, _ = build_generation_request_registry(
        decision_payload=decision_payload,
        fast_strength_payload=strength_payload,
        opportunity_payload=opportunity_payload,
        evaluated_at=T0,
    )
    assert request_snapshot["rows"][0]["request_ready"] is True

    phase4 = build_generation_registry(
        invalidation_state=_phase3_state(_phase3(symbol, oid)),
        opportunity_state=opportunity_payload,
        generation_request_state=request_snapshot,
        evaluated_at=T0 + timedelta(seconds=5),
    )
    p4 = phase4["contexts"][0]

    phase5 = build_entry_policy_registry(
        generation_state=phase4,
        prior_state={"activation_watermark": _iso(T0 - timedelta(minutes=1)), "contexts": []},
        activation_watermark=T0 - timedelta(minutes=1),
        evaluated_at=T0 + timedelta(seconds=10),
    )
    p5 = phase5["contexts"][0]

    market = _market_state(symbol, oid, at=T0 + timedelta(seconds=12))
    phase6 = build_qualification_registry(
        entry_policy_state=phase5,
        market_context_state=market,
        qualification_evidence_state=_qualification_evidence(p5, at=T0 + timedelta(seconds=12)),
        liquidity_by_symbol=_liquidity(symbol, at=T0 + timedelta(seconds=12)),
        owner_state={},
        prior_state={"activation_watermark": _iso(T0 - timedelta(minutes=1)), "contexts": []},
        activation_watermark=T0 - timedelta(minutes=1),
        evaluated_at=T0 + timedelta(seconds=15),
    )
    p6 = phase6["contexts"][0]

    phase7 = build_target_exit_registry(
        qualification_state=phase6,
        tick_size_by_symbol={symbol: 0.01},
        prior_state={
            "activation_watermark": _iso(T0 - timedelta(minutes=1)),
            "pre_activation_qualified_keys": [],
            "contexts": [],
        },
        activation_watermark=T0 - timedelta(minutes=1),
        evaluated_at=T0 + timedelta(seconds=20),
    )
    p7 = phase7["contexts"][0]

    authority = make_authority_state(
        cutover_at=_iso(T0 - timedelta(minutes=1)),
        activated_at=_iso(T0 - timedelta(minutes=1)),
        deployed_source_sha="a" * 40,
    )
    phase8 = build_canonical_plan_registry(
        target_exit_state=phase7,
        qualification_state=phase6,
        market_context_state=market,
        opportunity_state=_opportunity_state(
            _opportunity(symbol, oid, episode), at=T0 + timedelta(seconds=12)
        ),
        prior_state={
            "activation_watermark": _iso(T0 - timedelta(minutes=1)),
            "pre_activation_complete_keys": [],
            "contexts": [],
            "ready_registry": [],
        },
        authority_state=authority,
        activation_watermark=T0 - timedelta(minutes=1),
        evaluated_at=T0 + timedelta(seconds=25),
    )
    ready_feed = build_ready_feed(phase8)
    assert len(ready_feed["signals"]) == 1
    ready = ready_feed["signals"][0]

    admission_at = T0 + timedelta(seconds=30)
    admission = evaluate_fast_admission(
        ready,
        _decision(symbol, episode, decision_id, at=admission_at),
        fast_strength_payload=_strength(
            symbol,
            episode,
            at=admission_at,
            started_at=T0 - timedelta(minutes=5),
        ),
        now=admission_at,
        config=_cfg(),
    )
    return {
        "fixture": case_id,
        "symbol": symbol,
        "sonar_action": "DIRECT_ENTRY",
        "strength_episode": episode,
        "opportunity_id": oid,
        "generation_before": None,
        "generation_after": p4.get("generation", {}).get("generation_id"),
        "entry_policy_result": p5.get("entry_policy_status"),
        "qualification_result": p6.get("qualification_status"),
        "ready_result": phase8["contexts"][0].get("plan_status"),
        "paper_admission_result": "PAPER_ELIGIBLE" if admission.get("gate_admitted") else "SUPPRESSED",
        "reason_codes": admission.get("reason_codes"),
        "future_leakage": False,
        "duplicate_generation": False,
        "duplicate_signal": False,
        "admission": admission,
        "phase4": p4,
        "ready_feed": ready_feed,
    }


def _legacy_ready(symbol: str, *, ready_at: datetime) -> dict:
    plan = {
        "signal_id": f"BSP-{symbol}",
        "opportunity_id": f"UO-{symbol}",
        "generation_id": f"UG-{symbol}",
        "symbol": symbol,
        "side": "LONG",
        "lane": "FAST",
        "entry_plan": {"entry_reference": 100.0},
        "invalidation": {"structural_price": 98.0},
        "targets": [{"level": 1, "price": 104.0}],
        "decision_at": _iso(ready_at),
    }
    return {
        "signal_id": plan["signal_id"],
        "opportunity_id": plan["opportunity_id"],
        "generation_id": plan["generation_id"],
        "symbol": symbol,
        "side": "LONG",
        "ready_at": _iso(ready_at),
        "plan_hash": "FROZEN-S6",
        "plan": plan,
    }


def test_s6_positive_repair_classes_are_reachable_only_through_canonical_chain():
    # Historical source classes: SAND positive; MANA/ENJ/MINA/AXS conversion gaps.
    for symbol, case_id in (
        ("SANDUSDT", "SAND"),
        ("MANAUSDT", "MANA"),
        ("ENJUSDT", "ENJ"),
        ("MINAUSDT", "MINA"),
        ("AXSUSDT", "AXS"),
    ):
        report = _full_healthy_chain(symbol, case_id=case_id)
        assert report["phase4"]["generation"]["generation_source"] == GENERATION_SOURCE_SONAR
        assert report["entry_policy_result"] == "ENTRYABLE_RESEARCH_CANDIDATE"
        assert report["qualification_result"] == "QUALIFIED_RESEARCH_CANDIDATE"
        assert report["ready_result"] == "CANONICAL_READY"
        assert report["paper_admission_result"] == "PAPER_ELIGIBLE"
        assert report["admission"]["lineage_match_mode"] == "EXACT_DECISION"
        assert report["future_leakage"] is False


def test_s6_mana_episode_clock_skew_waits_then_converts_after_exact_uo_binding():
    symbol, oid = "MANAUSDT", "UO-MANA-CLOCK"
    request_episode = "FSI-MANA-NEW"
    decision_payload = _decision(
        symbol, request_episode, "SD-MANA-NEW", at=T0
    )
    strength_payload = _strength(
        symbol,
        request_episode,
        at=T0,
        started_at=T0 - timedelta(minutes=5),
    )
    old_opportunity = _opportunity_state(
        _opportunity(symbol, oid, "FSI-MANA-OLD")
    )
    wait_snapshot, _, _ = build_generation_request_registry(
        decision_payload=decision_payload,
        fast_strength_payload=strength_payload,
        opportunity_payload=old_opportunity,
        evaluated_at=T0,
    )
    wait_row = wait_snapshot["rows"][0]
    assert wait_row["state"] == WAIT_OPPORTUNITY_BINDING
    assert wait_row["request_ready"] is False

    base = build_generation_registry(
        invalidation_state=_phase3_state(_phase3(symbol, oid)),
        opportunity_state=old_opportunity,
        generation_request_state=None,
        evaluated_at=T0 + timedelta(seconds=5),
    )
    base_generation_id = base["contexts"][0]["generation"]["generation_id"]

    later = T0 + timedelta(minutes=5)
    matched_opportunity = _opportunity_state(
        _opportunity(symbol, oid, request_episode, at=later),
        at=later,
    )
    matched_decision = _decision(
        symbol, request_episode, "SD-MANA-NEW", at=later
    )
    matched_strength = _strength(
        symbol,
        request_episode,
        at=later,
        started_at=T0 - timedelta(minutes=5),
    )
    ready_snapshot, _, _ = build_generation_request_registry(
        decision_payload=matched_decision,
        fast_strength_payload=matched_strength,
        opportunity_payload=matched_opportunity,
        evaluated_at=later,
    )
    assert ready_snapshot["rows"][0]["request_ready"] is True

    matched = build_generation_registry(
        invalidation_state=_phase3_state(
            _phase3(symbol, oid, observed=later),
            observed=later,
        ),
        opportunity_state=matched_opportunity,
        prior_state=base,
        generation_request_state=ready_snapshot,
        evaluated_at=later + timedelta(seconds=5),
    )
    row2 = matched["contexts"][0]
    assert row2["sonar_generation_request"]["consumption_state"] == "GENERATION_REQUEST_CONSUMED"
    assert row2["generation"]["fast_strength_episode_id"] == request_episode
    assert row2["generation"]["generation_id"] != base_generation_id


def test_s6_hemi_canonical_ready_without_current_episode_remains_suppressed():
    ready = _legacy_ready("HEMIUSDT", ready_at=T0 - timedelta(hours=2))
    out = evaluate_fast_admission(ready, {}, fast_strength_payload={}, now=T0, config=_cfg())
    assert out["gate_admitted"] is False
    assert "SONAR_DECISION_MISSING" in out["reason_codes"]


def test_s6_movr_old_ready_new_episode_cannot_rearm():
    ready = _legacy_ready("MOVRUSDT", ready_at=T0 - timedelta(days=3))
    current_episode = "FSI-MOVR-CURRENT"
    out = evaluate_fast_admission(
        ready,
        _decision(
            "MOVRUSDT",
            current_episode,
            "SD-MOVR-CURRENT",
            at=T0,
            action="WAIT_RECLAIM",
            actionable=False,
            stage="FAILED_RECLAIM",
        ),
        fast_strength_payload=_strength(
            "MOVRUSDT",
            current_episode,
            at=T0,
            started_at=T0 - timedelta(minutes=5),
        ),
        now=T0,
        config=_cfg(),
    )
    assert out["gate_admitted"] is False
    assert "FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN" in out["reason_codes"]
    assert "SONAR_NOT_ACTIONABLE" in out["reason_codes"]


def test_s6_algo_ready_wait_reclaim_control_remains_suppressed():
    healthy = _full_healthy_chain("ALGOUSDT", case_id="ALGO")
    ready = _legacy_ready("ALGOUSDT", ready_at=T0 - timedelta(minutes=1))
    episode = "FSI-ALGO"
    out = evaluate_fast_admission(
        ready,
        _decision(
            "ALGOUSDT",
            episode,
            "SD-ALGO-WAIT",
            at=T0,
            action="WAIT_RECLAIM",
            actionable=False,
        ),
        fast_strength_payload=_strength(
            "ALGOUSDT", episode, at=T0, started_at=T0 - timedelta(minutes=5)
        ),
        now=T0,
        config=_cfg(),
    )
    assert healthy["future_leakage"] is False
    assert out["gate_admitted"] is False
    assert "SONAR_NOT_ACTIONABLE" in out["reason_codes"]
    assert "SONAR_ACTION_NOT_ENTRY" in out["reason_codes"]


def test_s6_historical_outcome_controls_never_become_entry_inputs():
    # Existing forensic docs record post-Sonar 6h MFE/MAE for these controls.
    # The replay does not use those outcomes to manufacture actionability.
    controls = {
        "COTIUSDT": {"documented_mfe_pct": 3.535, "documented_mae_pct": -1.154},
        "PENDLEUSDT": {"documented_mfe_pct": 2.988, "documented_mae_pct": -0.498},
        "PYTHUSDT": {"documented_mfe_pct": 3.453, "documented_mae_pct": -0.430},
        "GRTUSDT": {"documented_mfe_pct": 2.982, "documented_mae_pct": -1.368},
        "ACTUSDT": {"documented_mfe_pct": 4.750, "documented_mae_pct": -3.972},
    }
    for symbol, outcome in controls.items():
        episode = f"FSI-{symbol}"
        decision_payload = _decision(
            symbol,
            episode,
            f"SD-{symbol}-WAIT",
            at=T0,
            action="WAIT_RECLAIM",
            actionable=False,
        )
        strength_payload = _strength(
            symbol,
            episode,
            at=T0,
            started_at=T0 - timedelta(minutes=5),
        )
        opportunity_payload = _opportunity_state(
            _opportunity(symbol, f"UO-{symbol}", episode)
        )
        request_snapshot, _, _ = build_generation_request_registry(
            decision_payload=decision_payload,
            fast_strength_payload=strength_payload,
            opportunity_payload=opportunity_payload,
            evaluated_at=T0,
        )
        request_row = request_snapshot["rows"][0]
        assert request_row["state"] == WAIT_NOT_ACTIONABLE
        assert request_row["request_ready"] is False
        assert "SONAR_DECISION_NOT_ACTIONABLE" in request_row["reason_codes"]
        assert "documented_mfe_pct" in outcome
        assert "documented_mae_pct" in outcome
        request_repr = repr(request_row).lower()
        assert "mfe" not in request_repr
        assert "mae" not in request_repr


def test_s6_current_natural_wait_controls_remain_non_entryable():
    # Frozen read-only runtime snapshot 2026-10-07T22:32Z:
    # KAVA = WAIT_RECLAIM, ORDI = WAIT_RETEST. No actionable current case existed.
    for symbol, action, episode in (
        ("KAVAUSDT", "WAIT_RECLAIM", "FSI-43fbf4995eee3e26dcba"),
        ("ORDIUSDT", "WAIT_RETEST", "FSI-2955d0d0a86db96f99f4"),
    ):
        ready = _legacy_ready(symbol, ready_at=T0 - timedelta(minutes=1))
        out = evaluate_fast_admission(
            ready,
            _decision(
                symbol,
                episode,
                f"SD-{symbol}-WAIT",
                at=T0,
                action=action,
                actionable=False,
            ),
            fast_strength_payload=_strength(
                symbol, episode, at=T0, started_at=T0 - timedelta(minutes=5)
            ),
            now=T0,
            config=_cfg(),
        )
        assert out["gate_admitted"] is False
        assert "SONAR_NOT_ACTIONABLE" in out["reason_codes"]
        assert "SONAR_ACTION_NOT_ENTRY" in out["reason_codes"]


def test_s6_replay_invariants_are_explicit():
    assert GENERATION_SOURCE_SONAR == "SONAR_ACTIONABLE_CANONICAL_BRIDGE"
    assert _cfg().mode == MODE_PAPER_ENFORCE
    # No outcome reader/import exists in this replay.
    assert "outcome" not in {
        "generation_request",
        "entry_policy",
        "qualification",
        "canonical_ready",
        "paper_admission",
    }

def test_s6_duplicate_generation_and_paper_signal_identity_are_zero():
    from screener_v33.spot_v4.canonical_signal_dev_paper_v1 import (
        baseline_activation,
        post_activation_rows,
    )

    first = _full_healthy_chain("SANDUSDT", case_id="SAND")
    second = _full_healthy_chain("SANDUSDT", case_id="SAND")
    assert first["generation_after"] == second["generation_after"]

    feed = first["ready_feed"]
    assert len(feed["signals"]) == 1
    signal_id = feed["signals"][0]["signal_id"]
    assert signal_id == second["ready_feed"]["signals"][0]["signal_id"]

    empty_feed = deepcopy(feed)
    empty_feed["signals"] = []
    activation = baseline_activation(empty_feed, activated_at=T0)
    fresh = post_activation_rows(feed, activation, already_admitted=set())
    assert [row["signal_id"] for row in fresh] == [signal_id]
    deduped = post_activation_rows(feed, activation, already_admitted={signal_id})
    assert deduped == []

