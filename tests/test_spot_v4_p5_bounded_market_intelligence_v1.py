from datetime import UTC, datetime, timedelta

from screener_v33.spot_v4.p5_bounded_market_intelligence_v1 import build_snapshot


def fresh(captured="2026-10-02T07:00:00Z"):
    return {
        "metadata":{"source":"BINANCE_SPOT_PUBLIC"},
        "market_movers":{
            "model":"SPOT_V4_MARKET_MOVER_ROTATION_V2",
            "captured_at_utc":captured,
            "changes_admission":False,
            "changes_score":False,
            "rank_index":{
                "AAAUSDT":{
                    "change_1h_pct":2.0,"change_4h_pct":3.0,"change_24h_pct":4.0,
                    "gainer_rank_1h":1,"gainer_rank_4h":1,"gainer_rank_24h":1,
                },
                "BBBUSDT":{
                    "change_1h_pct":-1.0,"change_4h_pct":-2.0,"change_24h_pct":-3.0,
                    "gainer_rank_1h":2,"gainer_rank_4h":2,"gainer_rank_24h":2,
                },
            },
        },
    }


def opp():
    return {
        "model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1",
        "opportunities":[{"opportunity_id":"UO-1","symbol":"AAAUSDT"}],
    }


def ctx(observed="2026-10-02T07:00:10Z", symbol="AAAUSDT"):
    return {
        "model":"SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "decision_authority":"NONE",
        "contexts":[{
            "opportunity_id":"UO-1",
            "market_context_id":"MC-1",
            "symbol":symbol,
            "observed_at":observed,
            "source_class":"MULTI_SOURCE",
            "macro_regime":"TEST",
            "relative_strength":{
                "coin_vs_btc_15m_pct_points":1.0,
                "coin_vs_btc_1h_pct_points":2.0,
                "coin_vs_btc_4h_pct_points":3.0,
            },
            "market_pressure_resilience":{"resilience_class":"RELATIVE_OUTPERFORMER"},
        }],
    }


def test_breadth_is_descriptive_and_complete():
    out=build_snapshot(fresh_rotation=fresh(),unified_opportunity=opp(),unified_market_context=ctx())
    b=out["summary"]["mi_r1_breadth_participation"]["market_breadth"]
    assert b["eligible_symbol_count"]==2
    assert b["by_window"]["1h"]["positive_count"]==1
    assert b["by_window"]["1h"]["negative_count"]==1
    assert b["multi_window_alignment_counts"]["UP_1H_4H_24H"]==1
    assert b["multi_window_alignment_counts"]["DOWN_1H_4H_24H"]==1
    assert b["interpretation_authority"]=="DESCRIPTIVE_ONLY"


def test_exact_overlay_carries_bs_identity_and_no_authority():
    out=build_snapshot(fresh_rotation=fresh(),unified_opportunity=opp(),unified_market_context=ctx())
    row=out["overlays"][0]
    assert row["identity"]=={"opportunity_id":"UO-1","market_context_id":"MC-1","symbol":"AAAUSDT"}
    assert row["used_for_decision"] is False
    assert row["used_for_ranking"] is False
    assert row["new_market_request"] is False
    assert row["cross_section"]["windows"]["1h"]["gainer_percentile_pct"]==100.0


def test_stale_point_in_time_join_fails_overlay():
    out=build_snapshot(
        fresh_rotation=fresh("2026-10-02T06:00:00Z"),
        unified_opportunity=opp(),
        unified_market_context=ctx("2026-10-02T07:00:01Z"),
    )
    assert out["summary"]["overlay_failure_count"]==1
    assert out["summary"]["mi_r2_cross_sectional"]["overlay_count"]==0


def test_missing_current_cross_section_symbol_does_not_symbol_join_historically():
    out=build_snapshot(
        fresh_rotation=fresh(),
        unified_opportunity=opp(),
        unified_market_context=ctx(symbol="CCCUSDT"),
    )
    assert out["summary"]["overlay_failure_count"]==1
    failure=out["summary"]["mi_r2_cross_sectional"]["overlay_failures"][0]
    assert failure["failure"]=="MI_SYMBOL_NOT_IN_CURRENT_CROSS_SECTION"


def test_bad_source_contract_fails_closed():
    x=fresh()
    x["metadata"]["source"]="UNKNOWN"
    out=build_snapshot(fresh_rotation=x,unified_opportunity=opp(),unified_market_context=ctx())
    assert out["summary"]["status"]=="P5_FAIL_CLOSED_SOURCE_CONTRACT"
    assert out["summary"]["source_contract_failure_count"]==1


def test_dynamic_window_and_legacy_stack_remain_off():
    out=build_snapshot(fresh_rotation=fresh(),unified_opportunity=opp(),unified_market_context=ctx())
    s=out["summary"]
    assert s["dynamic_market_window"]["enabled"] is False
    assert s["legacy_mi_stack_reactivated"] is False
    assert s["new_scheduler"] is False
    assert s["new_market_request"] is False
    assert s["ready_mutation"] is False
    assert s["live_order_change"] is False
