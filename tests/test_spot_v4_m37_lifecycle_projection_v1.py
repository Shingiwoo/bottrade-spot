from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation


NOW = "2026-10-24T12:00:00Z"
OID = "UO-LIFECYCLE"
SYMBOL = "LIFEUSDT"
MCID = "MC-LIFECYCLE"
GEN = "UG-LIFECYCLE"
ASOF = "2026-10-24T11:54:59Z"


def _sources(*, qualification_generation=GEN, structure_market_context=MCID):
    opportunity = [{
        "symbol": SYMBOL,
        "opportunity_id": OID,
        "episode_index": 1,
        "sources": ["PURE_BS"],
        "pure_bs_selected": True,
        "pure_bs_rank": 4,
        "first_seen_at": "2026-10-24T09:00:00Z",
        "source_provenance": [{
            "source": "PURE_BS",
            "observed_at": "2026-10-24T11:58:00Z",
            "payload": {"current_move_pct": 6.25, "peak_move_pct": 9.5},
        }],
    }]
    stage_history = [{
        "symbol": SYMBOL,
        "opportunity_id": OID,
        "episode_index": 1,
        "stage": "EARLY_IGNITION",
        "previous_stage": "PRE_GAINER",
        "event_kind": "EARLY_IGNITION_CONFIRMED",
        "pattern_label_at_event": "ASCENDING_TRIANGLE",
        "observed_at": "2026-10-24T11:20:00+00:00",
        "source_close_time": "2026-10-24T10:59:59+00:00",
        "receipt_id": "a" * 64,
        "history_scope": "SIGNED_UNIFIED_BS_WATCH_HISTORY_ONLY",
        "canonical_ready": False,
        "current_lifecycle_eligible": True,
        "current_lifecycle_age_seconds": 2400.0,
        "current_lifecycle_status": "CURRENT_ATTESTATION_WINDOW",
        "current_lifecycle_reason": None,
    }]
    market = {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "execution_effect": "NONE",
        "contexts": [{
            "symbol": SYMBOL,
            "opportunity_id": OID,
            "market_context_id": MCID,
            "market_data_as_of": ASOF,
            "causal_boundary_verified": True,
        }],
    }
    structure = {
        "model": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
        "execution_effect": "NONE",
        "contexts": [{
            "symbol": SYMBOL,
            "opportunity_id": OID,
            "market_context_id": structure_market_context,
            "market_data_as_of": ASOF,
            "causal_boundary_verified": True,
            "retrospective_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
            "execution_readiness": {
                "state": "WAIT_5M_RECLAIM_OR_HL",
                "gate_pass": False,
                "entry_structure_timeframe": "15m",
                "execution_timeframe": "5m",
                "resistance_breakout_accepted": True,
                "latest_15m_high_label": "HH",
                "latest_15m_low_label": "HL",
                "last_15m_event_direction": "BULLISH",
                "latest_5m_high_label": "LH",
                "latest_5m_low_label": "HL",
                "last_5m_event_direction": "BEARISH",
            },
            "support_resistance_geometry": {
                "inside_active_resistance": False,
                "nearest_resistance_room_pct": 2.5,
                "room_gate_pass": True,
                "resistance_entry_gate": {"state": "BREAKOUT_RETEST_ACCEPTED", "gate_pass": True},
            },
            "momentum_flow_guard": {"state": "WAIT_COOLING", "gate_pass": False},
            "multi_timeframe_structure": {
                "model": "SPOT_V4_M10_MULTI_TIMEFRAME_STRUCTURE_V1",
                "schema_version": "1.0.0",
                "market_data_as_of": ASOF,
                "timeframes": {
                    "1w": {
                        "availability": "UNAVAILABLE",
                        "status": "UNAVAILABLE",
                        "reason": "M10_OWNER_DOES_NOT_PUBLISH_1W_STRUCTURE",
                        "source": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
                        "causal_boundary_verified": False,
                    },
                    "1d": {
                        "availability": "AVAILABLE",
                        "status": "AVAILABLE",
                        "source": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
                        "closed_bar_cutoff": "2026-10-23T23:59:59Z",
                        "causal_boundary_verified": True,
                        "latest_high_label": "HH",
                        "latest_low_label": "HL",
                        "bias": "BULLISH",
                        "last_event_kind": "BOS",
                        "last_event_direction": "BULLISH",
                        "last_event_level": 1.25,
                        "support_resistance": {"available": True},
                    },
                    "4h": {
                        "availability": "AVAILABLE",
                        "status": "AVAILABLE",
                        "source": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
                        "closed_bar_cutoff": "2026-10-24T07:59:59Z",
                        "causal_boundary_verified": True,
                        "latest_high_label": "LH",
                        "latest_low_label": "HL",
                        "bias": "BULLISH",
                        "last_event_kind": "CHOCH",
                        "last_event_direction": "BULLISH",
                        "last_event_level": 1.2,
                        "support_resistance": {"available": True},
                    },
                    "1h": {
                        "availability": "AVAILABLE",
                        "status": "AVAILABLE",
                        "source": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
                        "closed_bar_cutoff": "2026-10-24T10:59:59Z",
                        "causal_boundary_verified": True,
                        "latest_high_label": "HH",
                        "latest_low_label": "HL",
                        "bias": "BULLISH",
                        "last_event_kind": "BOS",
                        "last_event_direction": "BULLISH",
                        "last_event_level": 1.22,
                        "support_resistance": {"available": True},
                    },
                    "15m": {
                        "availability": "AVAILABLE",
                        "status": "AVAILABLE",
                        "source": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
                        "closed_bar_cutoff": "2026-10-24T11:44:59Z",
                        "causal_boundary_verified": True,
                        "latest_high_label": "HH",
                        "latest_low_label": "HL",
                        "bias": "BULLISH",
                        "last_event_kind": "BOS",
                        "last_event_direction": "BULLISH",
                    },
                    "5m": {
                        "availability": "AVAILABLE",
                        "status": "AVAILABLE",
                        "source": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
                        "closed_bar_cutoff": "2026-10-24T11:49:59Z",
                        "causal_boundary_verified": True,
                        "latest_high_label": "LH",
                        "latest_low_label": "HL",
                        "bias": "BEARISH",
                        "last_event_kind": "CHOCH",
                        "last_event_direction": "BEARISH",
                    },
                    "1m": {
                        "availability": "UNAVAILABLE",
                        "status": "UNAVAILABLE",
                        "reason": "M10_OWNER_DOES_NOT_PUBLISH_1M_STRUCTURE",
                        "source": "SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1",
                        "causal_boundary_verified": False,
                    },
                },
            },
        }],
    }
    generation = {
        "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "execution_effect": "NONE",
        "contexts": [{
            "symbol": SYMBOL,
            "opportunity_id": OID,
            "market_context_id": MCID,
            "generation_alive": True,
            "generation_seq": 2,
            "generation": {"generation_id": GEN, "generation_seq": 2},
            "retrospective_join": False,
        }],
    }
    qualification = {
        "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
        "execution_effect": "NONE",
        "contexts": [{
            "symbol": SYMBOL,
            "opportunity_id": OID,
            "market_context_id": MCID,
            "generation_id": qualification_generation,
            "evaluated_at": "2026-10-24T11:59:00Z",
            "qualification_status": "WAIT_ENTRY_POLICY",
            "qualification_pass": False,
            "entry_policy_status": "WAIT_RETEST",
            "entry_execution_readiness": {
                "state": "WAIT_5M_RECLAIM_OR_HL",
                "gate_pass": False,
                "latest_15m_high_label": "HH",
                "latest_15m_low_label": "HL",
                "latest_5m_high_label": "LH",
                "latest_5m_low_label": "HL",
                "last_15m_event_direction": "BULLISH",
                "last_5m_event_direction": "BEARISH",
            },
            "support_resistance_geometry": {
                "inside_active_resistance": False,
                "nearest_resistance_room_pct": 2.0,
            },
            "anti_chase": {"state": "NOT_EVALUATED"},
            "reason_codes": ["PHASE5_NOT_ENTRYABLE"],
            "retrospective_join": False,
            "symbol_only_strategy_join": False,
            "future_source_read": False,
            "outcome_source_read": False,
        }],
    }
    return opportunity, stage_history, market, structure, generation, qualification


def _build(*, qualification_generation=GEN, structure_market_context=MCID, enable_primary4=False):
    opp, history, market, structure, generation, qualification = _sources(
        qualification_generation=qualification_generation,
        structure_market_context=structure_market_context,
    )
    return build_candidate_reconciliation(
        unified_opportunities=opp,
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[],
        market_movers={},
        evaluated_at=NOW,
        enable_primary4=enable_primary4,
        stage_history=history,
        stage_current_enabled=True,
        stage_source_evaluated_at="2026-10-24T11:58:00Z",
        market_context_state=market,
        structure_state=structure,
        generation_state=generation,
        final_qualification_state=qualification,
    )


def test_m37_projects_exact_current_stage_structure_qualification_without_losing_pure_bs():
    result = _build()
    row = result["rows"][0]

    assert row["source_membership"] == ["PURE_BS"]
    assert row["first_seen_at"] == "2026-10-24T09:00:00Z"
    assert row["pure_bs_current_move_pct"] == 6.25
    assert row["pure_bs_peak_move_pct"] == 9.5
    assert row["pure_bs_move_as_of"] == "2026-10-24T11:58:00Z"
    assert row["movement_stage_current"] == "EARLY_IGNITION"
    assert row["movement_stage_previous"] == "PRE_GAINER"
    assert row["movement_stage_status"] == "EXACT_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11"

    structure = row["current_structure"]
    assert structure["status"] == "EXACT_CURRENT_M10_STRUCTURE"
    tf15 = structure["timeframes"]["15m"]
    assert tf15["status"] == "EXACT_CURRENT"
    assert tf15["availability"] == "AVAILABLE"
    assert tf15["latest_high_label"] == "HH"
    assert tf15["latest_low_label"] == "HL"
    assert tf15["last_event_direction"] == "BULLISH"
    assert tf15["last_event_kind"] == "BOS"
    assert tf15["closed_bar_cutoff"] == "2026-10-24T11:44:59Z"
    assert structure["timeframes"]["5m"]["latest_high_label"] == "LH"
    assert structure["timeframes"]["1d"]["status"] == "EXACT_CURRENT"
    assert structure["timeframes"]["1d"]["availability"] == "AVAILABLE"
    assert structure["timeframes"]["1d"]["latest_high_label"] == "HH"
    assert structure["timeframes"]["4h"]["status"] == "EXACT_CURRENT"
    assert structure["timeframes"]["4h"]["latest_high_label"] == "LH"
    assert structure["timeframes"]["4h"]["last_event_kind"] == "CHOCH"
    assert structure["timeframes"]["1h"]["status"] == "EXACT_CURRENT"
    assert structure["timeframes"]["1h"]["latest_low_label"] == "HL"
    assert structure["timeframes"]["1w"]["availability"] == "UNAVAILABLE"
    assert structure["timeframes"]["1w"]["reason"] == (
        "M10_OWNER_DOES_NOT_PUBLISH_1W_STRUCTURE"
    )
    assert structure["timeframes"]["1m"]["availability"] == "UNAVAILABLE"
    assert structure["timeframes"]["1m"]["reason"] == (
        "M10_OWNER_DOES_NOT_PUBLISH_1M_STRUCTURE"
    )
    assert structure["execution_readiness"]["state"] == "WAIT_5M_RECLAIM_OR_HL"

    qualification = row["current_qualification"]
    assert qualification["status"] == "EXACT_CURRENT_M19_QUALIFICATION"
    assert qualification["generation_id"] == GEN
    assert qualification["qualification_status"] == "WAIT_ENTRY_POLICY"
    assert qualification["qualification_pass"] is False
    assert qualification["entry_execution_readiness"]["state"] == "WAIT_5M_RECLAIM_OR_HL"

    assert row["current_disposition"] == "WATCH_BUILDING"
    assert row["canonical_ready"] is False
    assert result["safety"]["decision_authority"] == "NONE"
    assert result["safety"]["execution_effect"] == "NONE"


def test_m37_identity_mismatch_fails_closed_but_pure_bs_candidate_remains_visible():
    result = _build(
        qualification_generation="UG-WRONG",
        structure_market_context="MC-WRONG",
    )
    row = result["rows"][0]

    assert row["symbol"] == SYMBOL
    assert "PURE_BS" in row["source_membership"]
    assert row["first_seen_at"] == "2026-10-24T09:00:00Z"
    assert row["movement_stage_current"] == "EARLY_IGNITION"
    assert row["current_structure"]["status"] == "UNAVAILABLE_EXACT_CURRENT_M10"
    assert row["current_structure"]["reason"] == (
        "EXACT_CURRENT_M10_IDENTITY_OR_CAUSALITY_FAILED"
    )
    assert all(
        tf["availability"] == "UNAVAILABLE"
        for tf in row["current_structure"]["timeframes"].values()
    )
    assert row["current_qualification"]["status"] == "UNAVAILABLE_EXACT_CURRENT_M19"
    assert row["canonical_ready"] is False


def test_m37_session3_generic_wait_entry_policy_does_not_fill_primary4():
    result = _build(enable_primary4=True)
    row = result["rows"][0]
    assert result["selection"]["primary4_active"] is True
    assert result["selection"]["selected_count"] == 0
    assert row["current_disposition"] == "WATCH_BUILDING"
    assert row["primary4_tradeability_state"] == "WATCH"
    assert row["primary4_tradeability_reason"] == "M19_WAIT_ENTRY_POLICY_WAIT_RETEST"
    assert row["exclusion_reason"] == "EXCLUDED_PRIMARY4_ENTRY_POLICY_NOT_ENTRYABLE"


def test_m37_session8_preserves_m08_episode_first_seen_scope_and_source_anchor():
    opp, history, market, structure, generation, qualification = _sources()
    opp[0]["first_seen_scope"] = "CURRENT_OPPORTUNITY_EPISODE"
    opp[0]["pure_bs_first_seen_at"] = "2026-10-24T08:55:00Z"
    result = build_candidate_reconciliation(
        unified_opportunities=opp,
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[],
        market_movers={},
        evaluated_at=NOW,
        stage_history=history,
        stage_current_enabled=True,
        stage_source_evaluated_at="2026-10-24T11:58:00Z",
        market_context_state=market,
        structure_state=structure,
        generation_state=generation,
        final_qualification_state=qualification,
    )
    row = result["rows"][0]
    assert row["first_seen_scope"] == "CURRENT_OPPORTUNITY_EPISODE"
    assert row["source_first_seen"] == {"PURE_BS": "2026-10-24T08:55:00Z"}


def test_m37_session8_projects_exact_m19_wait_without_active_generation_but_never_primary4():
    opp, history, market, structure, generation, qualification = _sources()
    g = generation["contexts"][0]
    g["generation_alive"] = False
    g["generation_seq"] = 0
    g["generation"] = None
    q = qualification["contexts"][0]
    q["generation_id"] = None
    q["generation_seq"] = 0
    q["qualification_status"] = "WAIT_ENTRY_POLICY"
    q["qualification_pass"] = False
    q["entry_policy_status"] = "WAIT_REQUALIFICATION"
    q["reason_codes"] = ["PHASE5_NOT_ENTRYABLE"]
    result = build_candidate_reconciliation(
        unified_opportunities=opp,
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[],
        market_movers={},
        evaluated_at=NOW,
        enable_primary4=True,
        stage_history=history,
        stage_current_enabled=True,
        stage_source_evaluated_at="2026-10-24T11:58:00Z",
        market_context_state=market,
        structure_state=structure,
        generation_state=generation,
        final_qualification_state=qualification,
    )
    row = result["rows"][0]
    current = row["current_qualification"]
    assert current["status"] == "EXACT_CURRENT_M19_WAIT_NO_ACTIVE_GENERATION"
    assert current["no_active_generation"] is True
    assert current["generation_id"] is None
    assert current["entry_policy_status"] == "WAIT_REQUALIFICATION"
    assert row["primary4_tradeability_state"] == "WATCH"
    assert row["included_in_primary_4"] is False
    assert row["exclusion_reason"] == "EXCLUDED_PRIMARY4_QUALIFICATION_UNAVAILABLE"


def test_m37_session8_projects_sonar_context_only_as_exact_observation():
    opp, history, market, structure, generation, qualification = _sources()
    early = [{
        "symbol": SYMBOL,
        "current_opportunity_id": OID,
        "current_generation_id": GEN,
        "current_bs_present": True,
        "current_bs_joined": True,
        "join_relation": "EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE",
        "freshness_state": "STALE",
        "generation_binding_status": "EXACT_ACTIVE_GENERATION",
        "external_sources": ["COINSONAR_V2"],
        "external_current_state": {
            "event_type": "MICRO_ACCELERATION",
            "dominant_side": "BUYS",
            "dominant_pct": 63.0,
        },
        "external_event_count": 4,
        "external_event_types": ["MICRO_ACCELERATION"],
        "external_first_seen_at": "2026-10-24T10:00:00Z",
        "external_last_seen_at": "2026-10-24T10:30:00Z",
        "external_persistence": {"persistent": True},
        "internal_current_state": {
            "activity_state": "BUILDING",
            "sonar_state": "BUILDING",
            "attention_score": 72,
        },
        "internal_detected_now": False,
        "internal_first_seen_at": "2026-10-24T10:05:00Z",
        "internal_peak_state": "BUILDING",
        "current_plan_available": False,
        "current_ready": False,
        "current_bs_status": "WAIT_TARGET_EXIT_PLAN",
        "current_blockers": ["WAIT_RETEST"],
    }]
    result = build_candidate_reconciliation(
        unified_opportunities=opp,
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=early,
        signal_history=[],
        market_movers={},
        evaluated_at=NOW,
        stage_history=history,
        stage_current_enabled=True,
        stage_source_evaluated_at="2026-10-24T11:58:00Z",
        market_context_state=market,
        structure_state=structure,
        generation_state=generation,
        final_qualification_state=qualification,
    )
    row = result["rows"][0]
    sonar = row["sonar_context"]
    assert sonar["status"] == "STALE_EXACT_CURRENT_OPPORTUNITY_EVIDENCE"
    assert sonar["freshness"] == "STALE"
    assert sonar["internal"]["state"] == "BUILDING"
    assert sonar["external"]["state"]["event_type"] == "MICRO_ACCELERATION"
    assert sonar["ready_authority"] is False
    assert sonar["decision_authority"] == "NONE"


def test_m37_session8_rs_is_attached_to_exact_row_as_observational_only(monkeypatch):
    import spot_v4_web.candidate_reconciliation as cr

    opp, history, market, structure, generation, qualification = _sources()
    monkeypatch.setattr(cr, "verified_opportunity_market_rs", lambda **kwargs: {
        OID: {
            "source": "ORIGINAL_BS_MARKET_CONTEXT_SAME_OPPORTUNITY_SNAPSHOT",
            "opportunity_id": OID,
            "market_context_id": MCID,
            "observed_at": "2026-10-24T11:55:00Z",
            "coin_closed_bar_cutoff_at": ASOF,
            "rs_vs_btc_1h_pp": 2.1,
            "rs_vs_btc_4h_pp": 3.2,
            "rs_vs_btc_24h_pp": 4.3,
            "forward_rs_slope_1h_pp": 0.4,
            "coin_momentum": {},
        }
    })
    result = cr.build_candidate_reconciliation(
        unified_opportunities=opp,
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[],
        market_movers={},
        evaluated_at=NOW,
        stage_history=history,
        stage_current_enabled=True,
        stage_source_evaluated_at="2026-10-24T11:58:00Z",
        market_context_state=market,
        structure_state=structure,
        generation_state=generation,
        final_qualification_state=qualification,
    )
    rs = result["rows"][0]["relative_strength_vs_btc"]
    assert rs["status"] == "EXACT_OPPORTUNITY_OBSERVATIONAL"
    assert rs["rs_1h_pp"] == 2.1
    assert rs["rs_4h_pp"] == 3.2
    assert rs["rs_24h_pp"] == 4.3
    assert rs["generation_bound"] is False
    assert rs["episode_bound"] is False
    assert rs["ready_authority"] is False
    assert rs["decision_authority"] == "NONE"


def test_m37_session8_history_timeline_is_explicitly_historical_and_separate():
    opp, history, market, structure, generation, qualification = _sources()
    signal_history = [{
        "symbol": SYMBOL,
        "opportunity_id": "UO-OLD",
        "generation_id": "UG-OLD",
        "decision_at": "2026-10-24T11:30:00Z",
    }]
    result = build_candidate_reconciliation(
        unified_opportunities=opp,
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=signal_history,
        market_movers={},
        evaluated_at=NOW,
        stage_history=history,
        stage_current_enabled=True,
        stage_source_evaluated_at="2026-10-24T11:58:00Z",
        market_context_state=market,
        structure_state=structure,
        generation_state=generation,
        final_qualification_state=qualification,
    )
    current = next(row for row in result["rows"] if row.get("opportunity_id") == OID)
    timeline = current["history_timeline"]
    assert timeline
    assert all(event["historical_only"] is True for event in timeline)
    old_ready = next(event for event in timeline if event["kind"] == "CANONICAL_READY_HISTORY")
    assert old_ready["opportunity_id"] == "UO-OLD"
    assert old_ready["same_current_opportunity"] is False
    assert current["canonical_ready"] is False
