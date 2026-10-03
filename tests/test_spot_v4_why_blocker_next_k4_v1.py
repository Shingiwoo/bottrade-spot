from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation


def _build(**overrides):
    base = dict(
        unified_opportunities=[],
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[],
        market_movers={},
        evaluated_at="2026-10-03T12:45:00Z",
        enable_primary4=True,
    )
    base.update(overrides)
    return build_candidate_reconciliation(**base)


def _row(result, symbol):
    return next(row for row in result["rows"] if row["symbol"] == symbol)


def test_k4_prefers_specific_retest_over_propagation_blockers():
    result = _build(
        unified_opportunities=[
            {"symbol": "AAAUSDT", "opportunity_id": "UO-A", "sources": ["PURE_BS"], "pure_bs_selected": True}
        ],
        canonical_contexts=[{
            "symbol": "AAAUSDT",
            "opportunity_id": "UO-A",
            "plan_status": "WAIT_TARGET_EXIT_PLAN",
            "reason_codes": ["PHASE7_NOT_COMPLETE", "PHASE5_NOT_ENTRYABLE", "WAIT_RETEST_CANDIDATE"],
        }],
    )
    op = _row(result, "AAAUSDT")["operational_explanation"]
    assert op["blocker"]["normalized_code"] == "WAIT_RETEST"
    assert op["blocker"]["text"] == "Retest belum terkonfirmasi."
    assert op["next"]["condition"] == "HEALTHY_RETEST_ACCEPTANCE"
    assert "retest sehat" in op["next"]["text"].lower()


def test_k4_reclaim_and_extension_have_specific_next_conditions():
    result = _build(
        unified_opportunities=[
            {"symbol": "RECLAIMUSDT", "opportunity_id": "UO-R", "sources": ["FAST_STRENGTH"], "fast_strength_active": True},
            {"symbol": "EXTUSDT", "opportunity_id": "UO-E", "sources": ["PURE_BS"], "pure_bs_selected": True},
        ],
        canonical_contexts=[
            {"symbol": "RECLAIMUSDT", "opportunity_id": "UO-R", "plan_status": "WAIT_RECLAIM", "reason_codes": ["WAIT_RECLAIM"]},
        ],
        early_evidence_candidates=[{
            "symbol": "EXTUSDT",
            "current_opportunity_id": "UO-E",
            "freshness_state": "FRESH",
            "internal_current_state": {"extension_flag": "HIGH_24H_EXTENSION"},
        }],
    )
    reclaim = _row(result, "RECLAIMUSDT")["operational_explanation"]
    extended = _row(result, "EXTUSDT")["operational_explanation"]
    assert reclaim["blocker"]["normalized_code"] == "WAIT_RECLAIM"
    assert reclaim["next"]["condition"] == "RECLAIM_AND_HOLD"
    assert extended["blocker"]["normalized_code"] == "CHASE_EXTENDED"
    assert extended["next"]["condition"] == "STRUCTURAL_RESET_OR_HEALTHY_RETEST"


def test_k4_ready_has_no_fake_blocker_and_preserves_authority_boundary():
    result = _build(
        unified_opportunities=[
            {"symbol": "READYUSDT", "opportunity_id": "UO-RDY", "sources": ["PURE_BS"], "pure_bs_selected": True}
        ],
        ready_pending_positions=[{
            "symbol": "READYUSDT",
            "opportunity_id": "UO-RDY",
            "position_state": "READY",
        }],
    )
    row = _row(result, "READYUSDT")
    op = row["operational_explanation"]
    assert row["current_disposition"] == "PRIORITY_NOW"
    assert op["blocker"]["normalized_code"] == "NO_CANONICAL_ENTRY_BLOCKER"
    assert op["next"]["condition"] == "FOLLOW_CURRENT_READY_PLAN"
    assert op["decision_authority"] == "NONE"
    assert op["execution_effect"] == "NONE"


def test_k4_why_is_grounded_in_current_sources_and_state():
    result = _build(
        unified_opportunities=[{
            "symbol": "FASTUSDT",
            "opportunity_id": "UO-F",
            "sources": ["PURE_BS", "FAST_STRENGTH"],
            "pure_bs_selected": True,
            "fast_strength_active": True,
            "fast_strength_evidence": {"qualification_status": "EARLY_ARMED"},
        }],
        canonical_contexts=[{
            "symbol": "FASTUSDT",
            "opportunity_id": "UO-F",
            "plan_status": "WAIT_ENTRY_POLICY",
            "reason_codes": ["WAIT_RETEST"],
        }],
    )
    op = _row(result, "FASTUSDT")["operational_explanation"]
    assert "state EARLY_ARMED" in op["why"]["text"]
    assert "Fast Strength" in op["why"]["basis"]
    assert "Pure BS" in op["why"]["basis"]
    assert op["source"] == "CURRENT_RECONCILIATION_AND_BS_EVIDENCE"


def test_k4_every_protected_row_has_why_blocker_next():
    result = _build(
        unified_opportunities=[
            {"symbol": f"C{i}USDT", "opportunity_id": f"UO-{i}", "sources": ["PURE_BS"], "pure_bs_selected": True}
            for i in range(4)
        ],
        canonical_contexts=[
            {"symbol": "C0USDT", "opportunity_id": "UO-0", "plan_status": "WAIT_RETEST", "reason_codes": ["WAIT_RETEST"]},
            {"symbol": "C1USDT", "opportunity_id": "UO-1", "plan_status": "WAIT_GEOMETRY", "reason_codes": ["WAIT_GEOMETRY"]},
            {"symbol": "C2USDT", "opportunity_id": "UO-2", "plan_status": "WAIT_ROOM", "reason_codes": ["WAIT_ROOM"]},
            {"symbol": "C3USDT", "opportunity_id": "UO-3", "plan_status": "WAIT_FLOW", "reason_codes": ["FLOW_WEAK"]},
        ],
    )
    assert result["schema_version"] == "1.2.0"
    for row in result["rows"]:
        op = row["operational_explanation"]
        assert op["why"]["text"]
        assert op["blocker"]["text"]
        assert op["next"]["text"]
        assert op["next"]["condition"]
        assert op["decision_authority"] == "NONE"
        assert op["execution_effect"] == "NONE"


def test_k4_live_ui_renders_normalized_why_blocker_next():
    from pathlib import Path
    root = Path(__file__).resolve().parents[1]
    js = (root / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    html = (root / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "function operationalExplanation(row)" in js
    assert "<dt>WHY</dt>" in js
    assert "<dt>BLOCKER</dt>" in js
    assert "<dt>NEXT</dt>" in js
    assert "<b>WHY</b>" in js
    assert "<b>BLOCKER</b>" in js
    assert "<b>NEXT</b>" in js
    assert "/static/app.js?v=k4a1" in html
    assert "/static/app.css?v=k4a1" in html


def test_k4_does_not_misclassify_positive_provenance_as_blocker():
    result = _build(
        unified_opportunities=[{
            "symbol": "PROVENUSDT",
            "opportunity_id": "UO-P",
            "sources": ["PURE_BS", "FRESH_ROTATION"],
            "pure_bs_selected": True,
            "fresh_rotation_top10": True,
        }],
        canonical_contexts=[{
            "symbol": "PROVENUSDT",
            "opportunity_id": "UO-P",
            "plan_status": "GENERATION_ACTIVE_RESEARCH",
            "reason_codes": [
                "PHASE7_TARGET_EXIT_COMPLETE",
                "EXACT_PHASE6_QUALIFICATION_JOIN",
                "PHASE8D_READY_AUTHORITY_ACTIVE",
                "POST_CUTOVER_FIRST_ASSEMBLY",
                "CANONICAL_READY_IMMUTABLE",
            ],
        }],
    )
    op = _row(result, "PROVENUSDT")["operational_explanation"]
    assert op["blocker"]["code"] is None
    assert op["blocker"]["normalized_code"] == "NO_SPECIFIC_BLOCKER_EXPOSED"
    assert op["next"]["condition"] == "WAIT_FOR_SPECIFIC_CURRENT_BLOCKER"
    assert "jangan infer blocker" in op["next"]["text"].lower()
