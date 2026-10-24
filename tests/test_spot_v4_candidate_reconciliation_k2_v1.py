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


def test_k2_selects_four_semantically_and_never_pads_fifth_candidate():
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
    assert result["selection"]["selected_count"] == 4
    assert result["selection"]["empty_slot_count"] == 0
    assert result["selection"]["selection_method"] == "SEMANTIC_LEXICOGRAPHIC_NO_SCORE"
    selected = [slot["symbol"] for slot in result["selection"]["slots"]]
    assert selected == ["READYUSDT", "NEARFASTUSDT", "NEARPUREUSDT", "REENTRYUSDT"]
    watch = next(row for row in result["rows"] if row["symbol"] == "WATCHUSDT")
    assert watch["included_in_primary_4"] is False
    assert watch["exclusion_reason"] == "EXCLUDED_PRIMARY4_CAPACITY"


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

    assert result["selection"]["selected_count"] == 1
    assert result["selection"]["slots"][0]["symbol"] == "GLMRUSDT"
    assert [slot["state"] for slot in result["selection"]["slots"][1:]] == ["EMPTY", "EMPTY", "EMPTY"]
    assert all(slot["reason"] == "NO_QUALIFIED_CURRENT_CANDIDATE" for slot in result["selection"]["slots"][1:])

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


def test_primary4_mtf_verified_direction_is_not_structural_trade_authority():
    from spot_v4_web.candidate_reconciliation import _mtf_presentation
    def obs(r):
        return {'coin_momentum': {
            'source':'ORIGINAL_BS_VERIFIED_CLOSED_CANDLE_RETURNS',
            'structural_trend_verified':False, 'returns_pct':r,
            'as_of':'2026-10-24T06:00:00Z'}}
    rebound=_mtf_presentation(obs({'24h':-4.,'4h':-2.,'1h':-.5,'15m':.8,'5m':.3}))
    assert rebound['setup']=='BEARISH_HTF_SHORT_TERM_REBOUND'
    assert rebound['intraday_relevance']=='INTRADAY_MOMENTUM_ACTIVE'
    assert rebound['structural_trend_verified'] is False
    assert rebound['ready_authority'] is False
    continuation=_mtf_presentation(obs({'24h':3.,'4h':1.,'1h':.2,'15m':.1,'5m':.15}))
    assert continuation['setup']=='BULLISH_HTF_CONTINUATION_POTENTIAL'
    pullback=_mtf_presentation(obs({'24h':3.,'4h':1.,'1h':.2,'15m':-.6,'5m':.15}))
    assert pullback['setup']=='BULLISH_HTF_PULLBACK_EARLY_RECOVERY'
    assert pullback['intraday_relevance']=='WATCH_15M_CONFIRMATION'
    assert _mtf_presentation({})['status']=='UNAVAILABLE'
    assert _mtf_presentation(obs({'24h':1.}))['status']=='UNAVAILABLE'

def test_primary4_mtf_operator_copy_never_forges_trend_or_ready():
    from pathlib import Path
    js=(Path(__file__).resolve().parents[1] / 'spot_v4_web/static/app.js').read_text()
    assert 'primaryMtfFacts(row)' in js
    assert 'BUKAN bullish continuation' in js
    assert 'belum terverifikasi dari return' in js
    assert 'bukan jaminan naik hari ini' in js
