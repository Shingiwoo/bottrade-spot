from datetime import datetime, timezone
from pathlib import Path

from spot_v4_web.candidate_reconciliation import (
    MODEL,
    build_candidate_reconciliation,
)

ROOT = Path(__file__).resolve().parents[1]


def _build(**overrides):
    base = dict(
        unified_opportunities=[],
        canonical_contexts=[],
        ready_pending_positions=[],
        early_evidence_candidates=[],
        signal_history=[],
        market_movers={},
        evaluated_at="2026-10-03T11:30:00Z",
    )
    base.update(overrides)
    return build_candidate_reconciliation(**base)


def test_k1_unions_pure_rotation_fast_ready_early_and_market_sources():
    result = _build(
        unified_opportunities=[
            {
                "symbol": "AAAUSDT",
                "opportunity_id": "UO-A",
                "sources": ["PURE_BS", "FAST_STRENGTH"],
                "pure_bs_selected": True,
                "pure_bs_rank": 2,
                "fast_strength_active": True,
                "source_provenance": [
                    {"source": "PURE_BS", "observed_at": "2026-10-03T11:29:00Z"},
                    {"source": "FAST_STRENGTH", "observed_at": "2026-10-03T11:29:10Z"},
                ],
            },
            {
                "symbol": "BBBUSDT",
                "opportunity_id": "UO-B",
                "sources": ["FRESH_ROTATION"],
                "fresh_rotation_top10": True,
                "fresh_rotation_rank": 1,
                "source_provenance": [
                    {"source": "FRESH_ROTATION", "observed_at": "2026-10-03T11:29:20Z"}
                ],
            },
        ],
        canonical_contexts=[
            {"symbol": "AAAUSDT", "opportunity_id": "UO-A", "plan_status": "WAIT_RETEST_CANDIDATE"},
        ],
        ready_pending_positions=[
            {
                "symbol": "BBBUSDT",
                "opportunity_id": "UO-B",
                "generation_id": "G-B",
                "position_state": "READY",
            }
        ],
        early_evidence_candidates=[
            {
                "symbol": "AAAUSDT",
                "current_opportunity_id": "UO-A",
                "freshness_state": "FRESH",
                "current_blockers": ["WAIT_RECLAIM"],
                "current_bs_status": "WAIT_RECLAIM",
                "external_sources": ["COINSONAR_V2"],
                "internal_current_state": {"activity_state": "ACTIVE"},
            }
        ],
        market_movers={
            "captured_at_utc": "2026-10-03T11:29:30Z",
            "gainers": [{"symbol": "AAAUSDT", "rank": 3}, {"symbol": "CCCUSDT", "rank": 1}],
        },
    )
    rows = {r["symbol"]: r for r in result["rows"]}
    assert result["model"] == MODEL
    assert set(rows["AAAUSDT"]["source_membership"]) >= {
        "PURE_BS", "FAST_STRENGTH", "CURRENT_CANONICAL_PLAN",
        "EARLY_EVIDENCE", "COINSONAR_V2", "MARKET_MOVER",
    }
    assert rows["AAAUSDT"]["current_disposition"] == "REENTRY_WATCH"
    assert rows["BBBUSDT"]["current_disposition"] == "PRIORITY_NOW"
    assert rows["CCCUSDT"]["current_disposition"] == "WATCH_BUILDING"


def test_k1_preserves_exact_opportunity_identity_and_refuses_ambiguous_symbol_merge():
    result = _build(
        unified_opportunities=[
            {"symbol": "AAAUSDT", "opportunity_id": "UO-1", "sources": ["PURE_BS"], "pure_bs_selected": True},
            {"symbol": "AAAUSDT", "opportunity_id": "UO-2", "sources": ["FAST_STRENGTH"], "fast_strength_active": True},
        ],
        market_movers={"gainers": [{"symbol": "AAAUSDT", "rank": 1}]},
    )
    rows = [r for r in result["rows"] if r["symbol"] == "AAAUSDT"]
    assert len(rows) == 3
    ids = {r["opportunity_id"] for r in rows}
    assert ids == {"UO-1", "UO-2", None}
    symbol_only = next(r for r in rows if r["opportunity_id"] is None)
    assert symbol_only["identity_quality"] == "AMBIGUOUS_SYMBOL_MULTIPLE_CURRENT_OPPORTUNITIES"


def test_k1_dispositions_fail_closed_for_extension_invalid_stale_and_history():
    result = _build(
        unified_opportunities=[
            {"symbol": "EXTUSDT", "opportunity_id": "UO-E", "sources": ["PURE_BS"], "pure_bs_selected": True},
            {"symbol": "INVUSDT", "opportunity_id": "UO-I", "sources": ["PURE_BS"], "pure_bs_selected": True},
        ],
        canonical_contexts=[
            {"symbol": "INVUSDT", "opportunity_id": "UO-I", "plan_status": "INVALID"},
        ],
        early_evidence_candidates=[
            {
                "symbol": "EXTUSDT", "current_opportunity_id": "UO-E",
                "freshness_state": "FRESH",
                "internal_current_state": {"extension_flag": "HIGH_24H_EXTENSION"},
            },
            {
                "symbol": "STALEUSDT", "freshness_state": "STALE",
                "external_sources": ["COINSONAR_V2"],
            },
        ],
        signal_history=[
            {
                "symbol": "HISTUSDT", "opportunity_id": "OLD-UO",
                "decision_at": "2026-10-03T10:30:00Z",
            },
        ],
    )
    rows = {r["symbol"]: r for r in result["rows"]}
    assert rows["EXTUSDT"]["current_disposition"] == "CAPTURED_BUT_EXTENDED"
    assert rows["INVUSDT"]["current_disposition"] == "CURRENTLY_INVALID"
    assert rows["STALEUSDT"]["current_disposition"] == "STALE_OR_SUPERSEDED"
    assert rows["HISTUSDT"]["current_disposition"] == "HISTORY_ONLY"


def test_k1_does_not_select_primary4_or_create_trading_authority():
    result = _build(
        unified_opportunities=[
            {"symbol": "AAAUSDT", "opportunity_id": "UO-A", "sources": ["PURE_BS"], "pure_bs_selected": True}
        ]
    )
    assert result["selection"] == {
        "phase": "K1_READ_MODEL_ONLY",
        "primary4_active": False,
        "target_slots": 4,
        "padding_weak_candidates": False,
    }
    assert result["counts"]["primary4_selected_count"] == 0
    assert result["safety"]["decision_authority"] == "NONE"
    assert result["safety"]["execution_effect"] == "NONE"
    for flag in (
        "canonical_ready_mutation", "paper_mutation", "telegram_mutation",
        "be_mutation", "live_order_change",
    ):
        assert result["safety"][flag] is False
    row = result["rows"][0]
    assert row["included_in_primary_4"] is None
    assert row["exclusion_reason"] == "PRIMARY4_SELECTOR_NOT_ACTIVE_K1"


def test_live_root_exposes_k1_read_model_additively():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    adapter = (ROOT / "spot_v4_web/adapter.py").read_text(encoding="utf-8")
    assert '"candidate_reconciliation": snapshot.get("candidate_reconciliation") or {}' in app
    assert "build_candidate_reconciliation(" in adapter
    assert '"candidate_reconciliation": candidate_reconciliation' in adapter


def test_r1_first_seen_is_exact_current_unified_opportunity_not_history():
    rows = _build(unified_opportunities=[
        {"symbol": "ONEUSDT", "opportunity_id": "UO-1", "sources": ["PURE_BS"],
         "first_seen_at": "2026-10-03T10:00:00Z", "pure_bs_selected": True},
        {"symbol": "ONEUSDT", "opportunity_id": "UO-2", "sources": ["PURE_BS"],
         "first_seen_at": "2026-10-03T11:00:00Z", "pure_bs_selected": True},
    ], market_movers={"gainers": [{"symbol": "ONEUSDT", "stage": "EXPANDING"}]})["rows"]
    anchored = {r["opportunity_id"]: r for r in rows}
    assert anchored["UO-1"]["first_seen_at"] == "2026-10-03T10:00:00Z"
    assert anchored["UO-2"]["first_seen_at"] == "2026-10-03T11:00:00Z"
    assert anchored[None]["first_seen_at"] is None
    assert anchored[None]["first_seen_scope"] == "UNAVAILABLE"
    assert all(r["movement_stage_current"] is None for r in rows)
    assert all(r["movement_stage_status"] == "UNAVAILABLE_SOURCE_NOT_PUBLISHED" for r in rows)
    assert all(r["patterns"] == [] and r["patterns_status"] == "UNAVAILABLE_SOURCE_NOT_PUBLISHED" for r in rows)
    assert all(r["canonical_ready"] is False for r in rows)


def test_r1_first_seen_rejects_future_invalid_and_symbol_only_evidence():
    rows = _build(unified_opportunities=[
        {"symbol": "AUSDT", "opportunity_id": "A1", "sources": ["PURE_BS"],
         "first_seen_at": "2026-10-04T11:30:00Z"},
        {"symbol": "BUSDT", "opportunity_id": "B1", "sources": ["PURE_BS"],
         "first_seen_at": "nonsense"},
        {"symbol": "CUSDT", "sources": ["PURE_BS"],
         "first_seen_at": "2026-10-03T11:00:00Z"},
    ], evaluated_at="2026-10-03T11:30:00Z")["rows"]
    assert len(rows) == 2
    assert all(r["first_seen_at"] is None for r in rows)
    assert all(r["first_seen_scope"] == "UNAVAILABLE" for r in rows)


def test_r1_existing_web_uses_native_stage_truth_not_rotation_alias():
    js = (ROOT / "spot_v4_web/static/app.js").read_text()
    assert '"Rotation / Status"' in js
    assert 'copyDetailField(currentRows, "Stage",' not in js
    assert '["Stage", movement' not in js
    assert 'MOVEMENT STAGE' in js and 'UNAVAILABLE · source not published' in js
    assert 'FIRST SEEN (BS)' in js and 'SMC PATTERN' in js
