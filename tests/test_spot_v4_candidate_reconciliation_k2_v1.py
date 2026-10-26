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


def test_k2_generic_watch_no_longer_fills_primary4_without_exact_m19():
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
    assert result["selection"]["selected_count"] == 1
    assert result["selection"]["empty_slot_count"] == 3
    assert result["selection"]["selection_method"] == "EXACT_CURRENT_M19_TRADEABILITY_LEXICOGRAPHIC_NO_SCORE"
    assert result["selection"]["slots"][0]["symbol"] == "READYUSDT"
    assert result["selection"]["slots"][0]["tradeability_state"] == "READY"
    assert [slot["state"] for slot in result["selection"]["slots"][1:]] == ["EMPTY", "EMPTY", "EMPTY"]
    for symbol in ("NEARFASTUSDT", "NEARPUREUSDT", "REENTRYUSDT", "WATCHUSDT"):
        row = next(row for row in result["rows"] if row["symbol"] == symbol)
        assert row["included_in_primary_4"] is False
        assert row["primary4_tradeability_state"] == "WATCH"
        assert row["exclusion_reason"] == "EXCLUDED_PRIMARY4_QUALIFICATION_UNAVAILABLE"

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
            {"symbol": "SANDUSDT", "current_opportunity_id": "UO-SAND", "freshness_state": "FRESH",
             "current_bs_status": "WAIT_REQUALIFICATION", "internal_current_state": {"extension_flag": "HIGH_24H_EXTENSION"}},
            {"symbol": "GLMRUSDT", "current_opportunity_id": "UO-GLMR", "freshness_state": "FRESH",
             "current_bs_status": "WAIT_RECLAIM", "current_blockers": ["WAIT_RECLAIM"],
             "internal_current_state": {"activity_state": "ACTIVE"}},
        ],
        signal_history=[{"symbol": "AIUSDT", "opportunity_id": "OLD-AI", "decision_at": "2026-10-03T11:30:00Z"}],
    )
    rows = {row["symbol"]: row for row in result["rows"]}
    assert rows["ONEUSDT"]["current_disposition"] == "CURRENTLY_INVALID"
    assert rows["SANDUSDT"]["current_disposition"] == "CAPTURED_BUT_EXTENDED"
    assert rows["GLMRUSDT"]["current_disposition"] == "REENTRY_WATCH"
    assert rows["AIUSDT"]["current_disposition"] == "HISTORY_ONLY"
    assert result["selection"]["selected_count"] == 0
    assert result["selection"]["empty_slot_count"] == 4
    assert all(slot["state"] == "EMPTY" for slot in result["selection"]["slots"])
    assert rows["ONEUSDT"]["exclusion_reason"] == "EXCLUDED_DISPOSITION_CURRENTLY_INVALID"
    assert rows["SANDUSDT"]["exclusion_reason"] == "EXCLUDED_PRIMARY4_CAPTURED_EXTENDED"
    assert rows["GLMRUSDT"]["exclusion_reason"] == "EXCLUDED_PRIMARY4_QUALIFICATION_UNAVAILABLE"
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
    assert result["selection"]["selection_method"] == "EXACT_CURRENT_M19_TRADEABILITY_LEXICOGRAPHIC_NO_SCORE"
    assert not any("score" in key.lower() for row in result["rows"] for key in row)


def test_primary4_mtf_returns_are_observation_only_not_structure_classifier():
    from spot_v4_web.candidate_reconciliation import _mtf_presentation

    def obs(r):
        return {"coin_momentum": {
            "source": "ORIGINAL_BS_VERIFIED_CLOSED_CANDLE_RETURNS",
            "structural_trend_verified": False,
            "returns_pct": r,
            "as_of": "2026-10-24T06:00:00Z",
        }}

    projected = _mtf_presentation(
        obs({"24h": 3.0, "4h": 1.0, "1h": 0.2, "15m": -0.6, "5m": 0.15})
    )
    assert projected["status"] == "VERIFIED_RETURNS_ONLY"
    assert projected["returns_pct"]["24h"] == 3.0
    assert projected["structural_trend_verified"] is False
    assert projected["ready_authority"] is False
    assert "setup" not in projected
    assert "htf_momentum" not in projected
    assert "ltf_momentum" not in projected
    assert "intraday_relevance" not in projected
    assert "exact structure is projected from M10" in projected["reason"]
    assert _mtf_presentation({})["status"] == "UNAVAILABLE"
    assert _mtf_presentation(obs({"24h": 1.0}))["status"] == "UNAVAILABLE"


def test_primary4_operator_copy_uses_exact_m10_m19_and_never_return_structure_labels():
    from pathlib import Path
    js = (Path(__file__).resolve().parents[1] / "spot_v4_web/static/app.js").read_text()
    assert "HTF M10 · 1D" in js
    assert "HTF M10 · 4H" in js
    assert "HTF M10 · 1H" in js
    assert "LTF M10 · 15M" in js
    assert "LTF M10 · 5M" in js
    assert "LANE GAP · 1W / 1M" in js
    assert "QUALIFICATION M19" in js
    assert "RETURN OBS · 24H / 4H / 1H" in js
    assert "BULLISH_HTF_CONTINUATION_POTENTIAL" not in js
    assert "BULLISH_HTF_PULLBACK_EARLY_RECOVERY" not in js
