from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation


def _build(**overrides):
    base = dict(
        unified_opportunities=[],
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[],
        market_movers={},
        evaluated_at="2026-10-03T12:00:00Z",
        enable_primary4=True,
    )
    base.update(overrides)
    return build_candidate_reconciliation(**base)


def test_k2_never_fills_priority_with_unverified_ready_near_or_watch():
    result = _build(
        unified_opportunities=[
            {"symbol": "READYUSDT", "opportunity_id": "UO-R", "sources": ["PURE_BS"], "pure_bs_selected": True},
            {"symbol": "NEARFASTUSDT", "opportunity_id": "UO-NF", "sources": ["PURE_BS", "FAST_STRENGTH"], "pure_bs_selected": True, "fast_strength_active": True},
            {"symbol": "NEARPUREUSDT", "opportunity_id": "UO-NP", "sources": ["PURE_BS"], "pure_bs_selected": True},
            {"symbol": "REENTRYUSDT", "opportunity_id": "UO-E", "sources": ["PURE_BS"], "pure_bs_selected": True},
            {"symbol": "WATCHUSDT", "opportunity_id": "UO-W", "sources": ["PURE_BS"], "pure_bs_selected": True},
        ],
        canonical_contexts=[
            {"symbol": "NEARFASTUSDT", "opportunity_id": "UO-NF", "plan_status": "WAIT_RETEST_CANDIDATE"},
            {"symbol": "NEARPUREUSDT", "opportunity_id": "UO-NP", "plan_status": "WAIT_RETEST_CANDIDATE"},
            {"symbol": "REENTRYUSDT", "opportunity_id": "UO-E", "plan_status": "WAIT_RECLAIM"},
            {"symbol": "WATCHUSDT", "opportunity_id": "UO-W", "plan_status": "WAIT_STRUCTURE"},
        ],
        ready_pending_positions=[
            {"symbol": "READYUSDT", "opportunity_id": "UO-R", "position_state": "READY"},
        ],
    )
    assert result["selection"]["primary4_active"] is True
    assert result["selection"]["selected_count"] == 0
    assert result["selection"]["empty_slot_count"] == 4
    assert result["selection"]["selection_method"] == "SEMANTIC_LEXICOGRAPHIC_NO_SCORE"
    selected = [slot["symbol"] for slot in result["selection"]["slots"]]
    assert selected == [None, None, None, None]
    assert [slot["state"] for slot in result["selection"]["slots"]] == ["EMPTY"] * 4
    # A PAPER READY flag alone is not an exact BS+PAPER immutable plan.
    hinted = next(row for row in result["rows"] if row["symbol"] == "READYUSDT")
    assert hinted["current_disposition"] == "PRIORITY_NOW"
    assert hinted["exclusion_reason"] == "EXCLUDED_NOT_VERIFIED_CURRENT_READY"
    watch = next(row for row in result["rows"] if row["symbol"] == "WATCHUSDT")
    assert watch["included_in_primary_4"] is False
    assert watch["exclusion_reason"] == "EXCLUDED_NOT_VERIFIED_CURRENT_READY"



def test_k2_selects_only_exact_current_bs_and_paper_ready():
    owner = {
        "symbol": "READYUSDT", "opportunity_id": "UO-R",
        "sources": ["PURE_BS"], "pure_bs_selected": True,
    }
    context = {
        "symbol": "READYUSDT", "opportunity_id": "UO-R",
        "generation_id": "G-R", "lane": "FAST", "entry_reference": 1.0,
        "plan_status": "CANONICAL_READY", "canonical_ready": True,
        "authority_mode": "CANONICAL_ACTIVE",
        "decision_authority": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "shadow_only": False, "symbol_only_join": False,
        "retrospective_join": False,
        "signal_id": "BSP-1", "plan_hash": "IMMUTABLE-HASH",
    }
    paper_ready = {
        "symbol": "READYUSDT", "opportunity_id": "UO-R",
        "generation_id": "G-R", "position_state": "READY",
        "signal_id": "BSP-1", "plan_hash": "IMMUTABLE-HASH",
    }
    result = _build(
        unified_opportunities=[owner],
        canonical_contexts=[context],
        ready_pending_positions=[paper_ready],
    )
    row = next(x for x in result["rows"] if x["symbol"] == "READYUSDT")
    assert row["current_ready_identity_source"] == "EXACT_ACTIVE_BS_AND_PAPER_READY"
    assert row["included_in_primary_4"] is True
    assert result["selection"]["selected_count"] == 1
    assert result["selection"]["slots"][0]["symbol"] == "READYUSDT"
    assert result["selection"]["empty_slot_count"] == 3

    # A mismatched consumer signal hash must not be promoted to the four slots.
    mismatch = _build(
        unified_opportunities=[owner],
        canonical_contexts=[context],
        ready_pending_positions=[dict(paper_ready, plan_hash="OTHER-HASH")],
    )
    wrong = next(x for x in mismatch["rows"] if x["symbol"] == "READYUSDT")
    assert wrong["canonical_ready"] is True
    assert wrong["current_ready_identity_source"] is None
    assert wrong["included_in_primary_4"] is False
    assert wrong["exclusion_reason"] == "EXCLUDED_NOT_VERIFIED_CURRENT_READY"
    assert mismatch["selection"]["selected_count"] == 0

def test_k2_one_sand_glmr_ai_regression_uses_empty_slots_not_weak_padding():
    result = _build(
        unified_opportunities=[
            {"symbol": "ONEUSDT", "opportunity_id": "UO-ONE", "sources": ["PURE_BS"], "pure_bs_selected": True},
            {"symbol": "SANDUSDT", "opportunity_id": "UO-SAND", "sources": ["PURE_BS"], "pure_bs_selected": True},
            {"symbol": "GLMRUSDT", "opportunity_id": "UO-GLMR", "sources": ["PURE_BS", "FAST_STRENGTH"], "pure_bs_selected": True, "fast_strength_active": True},
        ],
        canonical_contexts=[
            {"symbol": "ONEUSDT", "opportunity_id": "UO-ONE", "plan_status": "INVALID"},
            {"symbol": "SANDUSDT", "opportunity_id": "UO-SAND", "plan_status": "WAIT_REQUALIFICATION"},
            {"symbol": "GLMRUSDT", "opportunity_id": "UO-GLMR", "plan_status": "WAIT_RECLAIM"},
        ],
        early_evidence_candidates=[
            {
                "symbol": "SANDUSDT",
                "current_opportunity_id": "UO-SAND",
                "freshness_state": "FRESH",
                "current_bs_status": "WAIT_REQUALIFICATION",
                "internal_current_state": {"extension_flag": "HIGH_24H_EXTENSION"},
            },
            {
                "symbol": "GLMRUSDT",
                "current_opportunity_id": "UO-GLMR",
                "freshness_state": "FRESH",
                "current_bs_status": "WAIT_RECLAIM",
                "current_blockers": ["WAIT_RECLAIM"],
                "internal_current_state": {"activity_state": "ACTIVE"},
            },
        ],
        signal_history=[
            {"symbol": "AIUSDT", "opportunity_id": "OLD-AI", "decision_at": "2026-10-03T11:30:00Z"},
        ],
    )
    rows = {row["symbol"]: row for row in result["rows"]}
    assert rows["ONEUSDT"]["current_disposition"] == "CURRENTLY_INVALID"
    assert rows["SANDUSDT"]["current_disposition"] == "CAPTURED_BUT_EXTENDED"
    assert rows["GLMRUSDT"]["current_disposition"] == "REENTRY_WATCH"
    assert rows["AIUSDT"]["current_disposition"] == "HISTORY_ONLY"

    assert result["selection"]["selected_count"] == 0
    assert all(slot["state"] == "EMPTY" for slot in result["selection"]["slots"])
    assert all(slot["reason"] == "NO_QUALIFIED_CURRENT_CANDIDATE" for slot in result["selection"]["slots"])

    assert rows["ONEUSDT"]["exclusion_reason"] == "EXCLUDED_DISPOSITION_CURRENTLY_INVALID"
    assert rows["SANDUSDT"]["exclusion_reason"] == "EXCLUDED_DISPOSITION_CAPTURED_BUT_EXTENDED"
    assert rows["AIUSDT"]["exclusion_reason"] == "EXCLUDED_DISPOSITION_HISTORY_ONLY"


def test_k2_market_mover_only_watch_cannot_fill_primary_slot():
    result = _build(
        market_movers={"gainers": [{"symbol": "ONLYMOVERUSDT", "rank": 1}]},
    )
    row = result["rows"][0]
    assert row["current_disposition"] == "WATCH_BUILDING"
    assert row["included_in_primary_4"] is False
    assert row["exclusion_reason"] == "EXCLUDED_WATCH_NO_CURRENT_OPPORTUNITY"
    assert result["selection"]["selected_count"] == 0
    assert result["selection"]["empty_slot_count"] == 4


def test_k2_every_omitted_protected_candidate_has_explicit_reason():
    result = _build(
        unified_opportunities=[
            {"symbol": f"C{i}USDT", "opportunity_id": f"UO-{i}", "sources": ["PURE_BS"], "pure_bs_selected": True}
            for i in range(6)
        ],
        canonical_contexts=[
            {"symbol": f"C{i}USDT", "opportunity_id": f"UO-{i}", "plan_status": "WAIT_STRUCTURE"}
            for i in range(6)
        ],
    )
    omitted = [row for row in result["rows"] if not row["included_in_primary_4"]]
    assert result["selection"]["omitted_without_reason_count"] == 0
    assert omitted
    assert all(row["exclusion_reason"] for row in omitted)


def test_k2_remains_presentation_only_and_emits_no_trade_score():
    result = _build(
        unified_opportunities=[
            {"symbol": "SAFEUSDT", "opportunity_id": "UO-SAFE", "sources": ["PURE_BS"], "pure_bs_selected": True}
        ],
        canonical_contexts=[
            {"symbol": "SAFEUSDT", "opportunity_id": "UO-SAFE", "plan_status": "WAIT_STRUCTURE"}
        ],
    )
    assert result["safety"]["decision_authority"] == "NONE"
    assert result["safety"]["execution_effect"] == "NONE"
    assert result["safety"]["canonical_ready_mutation"] is False
    assert result["selection"]["selection_method"] == "SEMANTIC_LEXICOGRAPHIC_NO_SCORE"
    assert not any("score" in key.lower() for row in result["rows"] for key in row)
