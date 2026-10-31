"""P3: additive exact READY identity projection, never symbol-only promotion.

Fixtures are synthetic and decision-time only. No PAPER/BS mutations.
"""
from spot_v4_web.candidate_reconciliation import SCHEMA_VERSION, build_candidate_reconciliation

OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
NOW = "2026-10-09T05:20:00Z"


def _fixture(*, context_patch=None, ready_patch=None, other_ready=None, active=True, early=None, extra_context=None):
    opportunity = {"symbol": "AAAUSDT", "opportunity_id": "OPP-CURRENT",
                   "sources": ["PURE_BS"], "pure_bs_selected": True}
    context = {
        "symbol": "AAAUSDT", "opportunity_id": "OPP-CURRENT",
        "generation_id": "GEN-CURRENT", "lane": "FAST",
        "signal_id": "BSP-CURRENT", "plan_hash": "HASH-CURRENT",
        "plan_status": "CANONICAL_READY", "canonical_ready": True,
        "entry_reference": 10,
        "authority_mode": "CANONICAL_ACTIVE", "decision_authority": OWNER,
        "shadow_only": False, "symbol_only_join": False, "retrospective_join": False,
    }
    ready = {
        "symbol": "AAAUSDT", "opportunity_id": "OPP-CURRENT", "generation_id": "GEN-CURRENT",
        "signal_id": "BSP-CURRENT", "plan_hash": "HASH-CURRENT", "position_state": "READY",
        "entry_reference": 10, "invalid_below": 9, "targets": [{"price": 10.5}],
    }
    context.update(context_patch or {})
    ready.update(ready_patch or {})
    items = [ready] + ([other_ready] if other_ready else [])
    result = build_candidate_reconciliation(
        unified_opportunities=[opportunity] if active else [],
        canonical_contexts=[context] + ([extra_context] if extra_context else []),
        ready_pending_positions=items,
        early_evidence_candidates=[early] if early else [],
        signal_history=[], market_movers={}, evaluated_at=NOW, enable_primary4=False
    )
    matches = [row for row in result["rows"] if row["symbol"] == "AAAUSDT"
               and row["opportunity_id"] == "OPP-CURRENT"]
    assert len(matches) == 1
    return matches[0]


def test_p3_only_exact_current_ready_identity_is_projected():
    row = _fixture()
    assert row["canonical_lane_source"] == "CURRENT_BS_EXACT_GENERATION"
    assert row["signal_id"] == "BSP-CURRENT"
    assert row["plan_hash"] == "HASH-CURRENT"
    assert row["current_ready_identity_source"] == "EXACT_ACTIVE_BS_AND_PAPER_READY"


def test_p3_ready_identity_fails_closed_on_untrusted_or_mismatched_source():
    scenarios = (
        {"ready_patch": {"signal_id": "BSP-HISTORICAL"}},
        {"ready_patch": {"plan_hash": "HASH-HISTORICAL"}},
        {"ready_patch": {"generation_id": "GEN-PREVIOUS"}},
        {"ready_patch": {"opportunity_id": "OPP-PREVIOUS"}},
        {"ready_patch": {"position_state": "OPEN"}},
        {"ready_patch": {"signal_id": None}},
        {"ready_patch": {"plan_hash": None}},
        {"context_patch": {"signal_id": "BSP-OTHER"}},
        {"context_patch": {"plan_hash": "HASH-OTHER"}},
        {"context_patch": {"generation_id": None}},
        {"context_patch": {"canonical_ready": False}},
        {"context_patch": {"plan_status": "WAIT_TARGET_EXIT_PLAN"}},
        {"context_patch": {"authority_mode": "RESEARCH_ONLY"}},
        {"context_patch": {"decision_authority": "NONE"}},
        {"context_patch": {"shadow_only": True}},
        {"context_patch": {"symbol_only_join": True}},
        {"context_patch": {"retrospective_join": True}},
        {"context_patch": {"lane": "HOLD"}},
        {"active": False},
        {"extra_context": {
            "symbol": "AAAUSDT", "opportunity_id": "OPP-CURRENT",
            "generation_id": "GEN-CURRENT", "lane": "FAST",
            "signal_id": "BSP-CURRENT", "plan_hash": "HASH-CURRENT",
            "plan_status": "CANONICAL_READY", "canonical_ready": True,
            "entry_reference": 10, "authority_mode": "CANONICAL_ACTIVE",
            "decision_authority": OWNER, "shadow_only": False,
            "symbol_only_join": False, "retrospective_join": False,
        }},
        {"other_ready": {
            "symbol": "AAAUSDT", "opportunity_id": "OPP-OTHER",
            "generation_id": "GEN-OTHER", "signal_id": "BSP-OTHER",
            "plan_hash": "HASH-OTHER", "position_state": "READY",
        }},
        {"early": {
            "symbol": "AAAUSDT", "current_opportunity_id": "OPP-CURRENT",
            "current_generation_id": "GEN-OLD", "freshness_state": "STALE",
        }},
    )
    for kwargs in scenarios:
        row = _fixture(**kwargs)
        assert row["signal_id"] is None, kwargs
        assert row["plan_hash"] is None, kwargs
        assert row["current_ready_identity_source"] is None, kwargs


def test_p3_additive_read_model_keeps_original_disposition_without_ready():
    row = _fixture(ready_patch={"position_state": "OPEN"})
    assert row["current_ready_identity_source"] is None
    assert row["canonical_ready"] is False
    assert row["current_plan_available"] is True  # Existing context projection stays unchanged.


def test_p3_additive_identity_projection_schema_versioned():
    assert SCHEMA_VERSION == "1.5.0"
