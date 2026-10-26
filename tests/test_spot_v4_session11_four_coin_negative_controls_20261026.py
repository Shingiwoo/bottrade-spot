"""Sesi 11 four-coin + negative-control regression.

Historical outcomes are labels only. Production helpers receive no future
outcome data.
"""
from spot_v4_web.candidate_reconciliation import (
    _primary4_tradeability,
    build_candidate_reconciliation,
)

NOW = "2026-10-26T00:23:00Z"


def qwait(entry="WAIT_RETEST", state="WAIT_5M_RECLAIM_OR_HL"):
    return {
        "status": "EXACT_CURRENT_M19_QUALIFICATION",
        "qualification_status": "WAIT_ENTRY_POLICY",
        "qualification_pass": False,
        "entry_policy_status": entry,
        "lane": "FAST",
        "entry_execution_readiness": {"state": state, "gate_pass": False},
        "reason_codes": ["PHASE5_NOT_ENTRYABLE"],
    }


def qualified():
    return {
        "status": "EXACT_CURRENT_M19_QUALIFICATION",
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "qualification_pass": True,
        "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
        "lane": "FAST",
        "entry_execution_readiness": {
            "state": "EXECUTION_READY_NORMAL_RETEST",
            "gate_pass": True,
        },
        "reason_codes": [],
    }


def row(symbol, q, **extra):
    base = {
        "symbol": symbol,
        "opportunity_id": f"UO-{symbol}",
        "identity_quality": "EXACT_OPPORTUNITY",
        "current_disposition": "WATCH_BUILDING",
        "canonical_ready": False,
        "source_membership": ["PURE_BS"],
        "current_qualification": q,
    }
    base.update(extra)
    return base


def exact_wait_build(symbol, oid, gen, history=()):
    mc = f"MC-{symbol}"
    return build_candidate_reconciliation(
        unified_opportunities=[{
            "symbol": symbol,
            "opportunity_id": oid,
            "episode_index": 12,
            "sources": ["PURE_BS"],
            "pure_bs_selected": True,
            "first_seen_at": "2026-10-26T00:10:15Z",
            "first_seen_scope": "CURRENT_OPPORTUNITY_EPISODE",
        }],
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=list(history),
        market_movers={},
        evaluated_at=NOW,
        enable_primary4=True,
        market_context_state={
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "execution_effect": "NONE",
            "contexts": [{
                "symbol": symbol,
                "opportunity_id": oid,
                "market_context_id": mc,
                "market_data_as_of": "2026-10-26T00:19:59Z",
                "causal_boundary_verified": True,
            }],
        },
        generation_state={
            "model": "SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
            "execution_effect": "NONE",
            "contexts": [{
                "symbol": symbol,
                "opportunity_id": oid,
                "market_context_id": mc,
                "generation_alive": True,
                "generation_seq": 1,
                "generation": {"generation_id": gen, "generation_seq": 1},
                "retrospective_join": False,
                "future_source_read": False,
                "outcome_source_read": False,
            }],
        },
        final_qualification_state={
            "model": "SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1",
            "execution_effect": "NONE",
            "contexts": [{
                "symbol": symbol,
                "opportunity_id": oid,
                "market_context_id": mc,
                "generation_id": gen,
                "generation_seq": 1,
                "evaluated_at": "2026-10-26T00:22:41Z",
                "lane": "FAST",
                "qualification_status": "WAIT_ENTRY_POLICY",
                "qualification_pass": False,
                "entry_policy_status": "WAIT_RETEST",
                "entry_execution_readiness": {
                    "state": "WAIT_5M_RECLAIM_OR_HL",
                    "gate_pass": False,
                },
                "reason_codes": ["PHASE5_NOT_ENTRYABLE"],
                "retrospective_join": False,
                "symbol_only_strategy_join": False,
                "future_source_read": False,
                "outcome_source_read": False,
            }],
        },
    )


def test_s11_era_old_ready_is_history_only_new_episode_stays_wait_retest():
    result = exact_wait_build(
        "ERAUSDT",
        "UO-711ca3ba3ee7d11ee38b",
        "UG-6ae2b34905b55dd28ef8",
        history=[{
            "symbol": "ERAUSDT",
            "opportunity_id": "UO-bd74b1a6b3a95dfa5ef6",
            "generation_id": "UG-d0ec861d4442fe16f574",
            "decision_at": "2026-10-25T15:57:24.695091Z",
        }],
    )
    cur = next(x for x in result["rows"] if x.get("opportunity_id") == "UO-711ca3ba3ee7d11ee38b")
    assert cur["current_qualification"]["status"] == "EXACT_CURRENT_M19_QUALIFICATION"
    assert cur["current_qualification"]["entry_policy_status"] == "WAIT_RETEST"
    assert cur["canonical_ready"] is False
    assert cur["included_in_primary_4"] is False
    old = next(x for x in cur["history_timeline"] if x["kind"] == "CANONICAL_READY_HISTORY")
    assert old["opportunity_id"] == "UO-bd74b1a6b3a95dfa5ef6"
    assert old["same_current_opportunity"] is False
    assert old["historical_only"] is True


def test_s11_bmt_historical_ready_without_current_opportunity_is_history_only():
    result = build_candidate_reconciliation(
        unified_opportunities=[], canonical_contexts=[], ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[{
            "symbol": "BMTUSDT",
            "opportunity_id": "UO-d61471a68dcfbfa5dd76",
            "generation_id": "UG-f64be7f869ac2e0e7fec",
            "decision_at": "2026-10-25T16:02:45.681911Z",
        }],
        market_movers={}, evaluated_at=NOW, enable_primary4=True,
    )
    x = result["rows"][0]
    assert x["current_disposition"] == "HISTORY_ONLY"
    assert x["opportunity_id"] is None
    assert x["canonical_ready"] is False
    assert x["included_in_primary_4"] is False


def test_s11_dodo_external_old_episode_does_not_bind_current_opportunity():
    result = build_candidate_reconciliation(
        unified_opportunities=[{
            "symbol": "DODOUSDT", "opportunity_id": "UO-DODO-NEW",
            "episode_index": 12, "sources": ["PURE_BS"], "pure_bs_selected": True,
        }],
        canonical_contexts=[], ready_pending_positions=[],
        early_evidence_candidates=[{
            "symbol": "DODOUSDT",
            "current_opportunity_id": "UO-7450f2b13cdff8d246e1",
            "current_bs_present": True, "current_bs_joined": True,
            "join_relation": "EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE",
            "freshness_state": "FRESH", "external_sources": ["COINSONAR_V2"],
            "external_current_state": {"event_type": "BUY", "dominant_side": "BUYS"},
            "external_event_count": 3, "internal_current_state": {"activity_state": "BUILDING"},
            "current_plan_available": False, "current_ready": False,
        }],
        signal_history=[], market_movers={}, evaluated_at=NOW, enable_primary4=True,
    )
    current = next(
        x for x in result["rows"] if x.get("opportunity_id") == "UO-DODO-NEW"
    )
    old = next(
        x for x in result["rows"]
        if x.get("opportunity_id") == "UO-7450f2b13cdff8d246e1"
    )
    assert current["sonar_context"]["status"] == "UNAVAILABLE"
    assert current["canonical_ready"] is False
    assert current["included_in_primary_4"] is False
    # Old evidence may remain as its own observable row, but it cannot become
    # current tradeability or fill Primary-4 for the new Opportunity.
    assert old["sonar_context"]["opportunity_id"] == "UO-7450f2b13cdff8d246e1"
    assert old["canonical_ready"] is False
    assert old["included_in_primary_4"] is False
    assert result["selection"]["selected_count"] == 0


def test_s11_tree_extended_rank_one_does_not_fill_primary4():
    result = build_candidate_reconciliation(
        unified_opportunities=[{
            "symbol": "TREEUSDT", "opportunity_id": "UO-TREE-CURRENT",
            "episode_index": 17, "sources": ["PURE_BS", "FAST_STRENGTH"],
            "pure_bs_selected": True, "pure_bs_rank": 1, "fast_strength_active": True,
        }],
        canonical_contexts=[{
            "symbol": "TREEUSDT", "opportunity_id": "UO-TREE-CURRENT",
            "plan_status": "WAIT_RETEST",
        }],
        ready_pending_positions=[],
        early_evidence_candidates=[{
            "symbol": "TREEUSDT", "current_opportunity_id": "UO-TREE-CURRENT",
            "freshness_state": "FRESH", "current_bs_status": "WAIT_RETEST",
            "internal_current_state": {
                "activity_state": "ACTIVE", "extension_flag": "HIGH_24H_EXTENSION",
            },
        }],
        signal_history=[],
        market_movers={"gainers": [{"symbol": "TREEUSDT", "rank": 1}]},
        evaluated_at=NOW, enable_primary4=True,
    )
    x = result["rows"][0]
    assert x["current_disposition"] == "CAPTURED_BUT_EXTENDED"
    assert x["primary4_tradeability_state"] == "CAPTURED"
    assert x["included_in_primary_4"] is False


def test_s11_dodo_bmt_true_positive_exact_m19_rows_remain_eligible():
    for symbol in ("DODOUSDT", "BMTUSDT"):
        out = _primary4_tradeability(row(symbol, qualified()))
        assert out["state"] == "NEAR_ENTRY"
        assert out["eligible"] is True


def test_s11_negative_controls_observational_strength_never_overrides_m19():
    controls = {
        "sonar_buy_false_breakout": row(
            "SONARFAILUSDT", qwait(), source_membership=["PURE_BS", "COINSONAR_V2"]
        ),
        "transient_rs": row("RSSPIKEUSDT", qwait("WAIT_REQUALIFICATION")),
        "stale_source": row(
            "STALEUSDT", {}, current_disposition="STALE_OR_SUPERSEDED"
        ),
        "htf_bear_ltf_bounce": row("MIXEDTFUSDT", {
            "status": "EXACT_CURRENT_M19_QUALIFICATION",
            "qualification_status": "WAIT_EXECUTION_READINESS",
            "qualification_pass": False,
            "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
            "lane": "FAST",
            "entry_execution_readiness": {
                "state": "WAIT_15M_STRUCTURE_RESET", "gate_pass": False
            },
            "reason_codes": ["WAIT_15M_STRUCTURE_RESET"],
        }),
    }
    out = {k: _primary4_tradeability(v) for k, v in controls.items()}
    assert out["sonar_buy_false_breakout"]["state"] == "WATCH"
    assert out["transient_rs"]["state"] == "WATCH"
    assert out["stale_source"]["state"] == "NOT_NOW"
    assert out["htf_bear_ltf_bounce"]["state"] == "NOT_NOW"
    assert all(not v["eligible"] for v in out.values())
