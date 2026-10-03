from datetime import UTC, datetime

from screener_v33.spot_v4.p4_fast_pullback_repair_shadow_v1 import (
    build_holdout_snapshot,
    build_snapshot,
)


def ready(signal_id="BSP-1", plan_hash="PH-1", risk=1.8, ret15=-0.2, rs15=-0.1, rs1h=1.2, room=0.8, tp1=4.1):
    return {
        "signal_id": signal_id,
        "plan_hash": plan_hash,
        "plan": {
            "entry_plan": {"generation_risk_pct": risk},
            "market_context": {
                "coin_context": {"ret_15m_pct": ret15},
                "relative_strength": {
                    "coin_vs_btc_15m_pct_points": rs15,
                    "coin_vs_btc_1h_pct_points": rs1h,
                },
            },
            "qualification": {
                "room_evidence": {
                    "room_pct": room,
                    "used_for_decision": False,
                }
            },
            "targets": [{"return_pct": tp1}],
        },
    }


def r5(signal_id="BSP-1", plan_hash="PH-1", decision_at="2026-10-01T00:00:00Z", outcome="STOP_FIRST", mfe=1.0, mae=-2.0):
    return {
        "member": {
            "signal_id": signal_id,
            "symbol": "AAAUSDT",
            "owner_cell": "FAST_PULLBACK",
            "signal_plan_hash": plan_hash,
            "decision_at": decision_at,
        },
        "observation": {
            "state": outcome,
            "decisive": outcome in {"TP1_FIRST","STOP_FIRST"},
            "mfe_pct": mfe,
            "mae_pct": mae,
        },
    }


def feed(*rows):
    return {"signals": list(rows)}


def test_target_geometry_not_blamed_when_stop_never_reaches_4pct():
    out=build_snapshot(
        r5_dataset=[r5(mfe=2.9)],
        ready_feed=feed(ready(tp1=5.2)),
        holdout_watermark=datetime(2026,10,2,tzinfo=UTC),
    )
    dev=out["summary"]["development"]
    assert dev["fixed_4pct_counterfactual_rescue_count"]==0
    assert dev["stop_mfe_ge_3pct_count"]==0
    assert out["summary"]["repair_diagnosis"]["target_geometry_primary_failure_supported"] is False


def test_fixed_4pct_counterfactual_is_counted_only_when_mfe_reached_4():
    out=build_snapshot(
        r5_dataset=[r5(mfe=4.4)],
        ready_feed=feed(ready(tp1=5.2)),
        holdout_watermark=datetime(2026,10,2,tzinfo=UTC),
    )
    assert out["summary"]["development"]["fixed_4pct_counterfactual_rescue_count"]==1


def test_risk_and_pullback_hypotheses_are_research_only():
    rows=[
        r5(signal_id="BSP-1",outcome="TP1_FIRST",mfe=8.0),
        r5(signal_id="BSP-2",outcome="STOP_FIRST",mfe=1.0),
    ]
    rf=feed(
        ready(signal_id="BSP-1",risk=1.7,ret15=-0.1,rs15=-0.1,rs1h=1.0),
        ready(signal_id="BSP-2",risk=2.4,ret15=0.2,rs15=0.3,rs1h=1.2),
    )
    out=build_snapshot(
        r5_dataset=rows,
        ready_feed=rf,
        holdout_watermark=datetime(2026,10,2,tzinfo=UTC),
    )
    h=out["summary"]["development"]["hypotheses"]
    assert h["H1_RISK_LE_2PCT"]["decisive_count"]==1
    assert h["H1_RISK_LE_2PCT"]["tp1_first_count"]==1
    assert h["H2_RISK_LE_2PCT_PLUS_PULLBACK15_1H_LEADERSHIP"]["decisive_count"]==1
    assert out["summary"]["automatic_promotion"] is False
    assert out["summary"]["entry_mutation"] is False


def test_holdout_requires_decision_strictly_after_watermark():
    before=r5(signal_id="BSP-1",decision_at="2026-10-02T04:59:59Z",outcome="TP1_FIRST",mfe=8.0)
    after=r5(signal_id="BSP-2",decision_at="2026-10-02T05:00:01Z",outcome="TP1_FIRST",mfe=8.0)
    out=build_snapshot(
        r5_dataset=[before,after],
        ready_feed=feed(ready(signal_id="BSP-1"),ready(signal_id="BSP-2")),
        holdout_watermark=datetime(2026,10,2,5,0,tzinfo=UTC),
    )
    assert out["summary"]["development"]["row_count"]==1
    assert out["summary"]["independent_holdout"]["row_count"]==1
    assert out["summary"]["independent_holdout"]["same_development_cohort_can_close_gate"] is False


def test_plan_hash_mismatch_fails_closed():
    out=build_snapshot(
        r5_dataset=[r5(plan_hash="BAD")],
        ready_feed=feed(ready(plan_hash="PH-1")),
        holdout_watermark=datetime(2026,10,2,tzinfo=UTC),
    )
    assert out["summary"]["integrity_failure_count"]==1
    assert out["summary"]["status"]=="P4_FAIL_CLOSED_INTEGRITY_ERRORS"


def test_room_proxy_is_observed_but_not_promoted_to_hard_gate():
    out=build_snapshot(
        r5_dataset=[r5(outcome="TP1_FIRST",mfe=10.0)],
        ready_feed=feed(ready(room=0.5)),
        holdout_watermark=datetime(2026,10,2,tzinfo=UTC),
    )
    assert out["summary"]["development"]["room_proxy_below_4pct_count"]==1
    assert out["summary"]["development"]["room_proxy_used_for_decision_count"]==0
    assert out["summary"]["repair_diagnosis"]["room_proxy_hard_gate_supported"] is False



def exact_ready(
    signal_id="BSP-H1",
    plan_hash="PH-H1",
    decision_at="2026-10-03T00:00:00Z",
    generation_id="UG-H1",
    opportunity_id="UO-H1",
    risk=1.8,
    ret15=-0.2,
    rs15=-0.1,
    rs1h=1.2,
):
    row = ready(
        signal_id=signal_id,
        plan_hash=plan_hash,
        risk=risk,
        ret15=ret15,
        rs15=rs15,
        rs1h=rs1h,
    )
    row.update(
        {
            "symbol": "AAAUSDT",
            "decision_at": decision_at,
            "ready_at": decision_at,
            "generation_id": generation_id,
            "opportunity_id": opportunity_id,
        }
    )
    return row


def strategy_forward(
    *,
    signal_id="BSP-H1",
    plan_hash="PH-H1",
    ready_at="2026-10-03T00:00:00Z",
    generation_id="UG-H1",
    opportunity_id="UO-H1",
    state="TP1_FIRST",
    decisive=True,
    mfe=6.0,
    mae=-1.0,
):
    return {
        "model": "SPOT_V4_STRATEGY_FORWARD_VALIDATION_V1",
        "automatic_promotion": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "selection_uses_outcome": False,
        "historical_backfill": False,
        "evaluated_at": "2026-10-03T00:05:00Z",
        "registrations": [
            {
                "signal_id": signal_id,
                "symbol": "AAAUSDT",
                "generation_id": generation_id,
                "opportunity_id": opportunity_id,
                "plan_hash": plan_hash,
                "ready_at": ready_at,
                "registered_at": ready_at,
                "strategy_cell": "FAST_PULLBACK",
            }
        ],
        "outcomes": [
            {
                "signal_id": signal_id,
                "generation_id": generation_id,
                "plan_hash": plan_hash,
                "strategy_cell": "FAST_PULLBACK",
                "state": state,
                "decisive": decisive,
                "mfe_pct": mfe,
                "mae_pct": mae,
            }
        ],
    }


def exact_feed(*rows):
    return {
        "ready_owner": "SPOT_V4_CANONICAL_BS_PLAN_READY_V1",
        "authority_mode": "CANONICAL_ACTIVE",
        "signals": list(rows),
    }


def test_unified_holdout_collects_post_watermark_h2_without_r5_dependency():
    sf = strategy_forward(state="TP1_FIRST")
    rf = exact_feed(exact_ready())
    out = build_holdout_snapshot(
        strategy_forward=sf,
        ready_feed=rf,
        holdout_watermark=datetime(2026, 10, 2, tzinfo=UTC),
    )
    holdout = out["summary"]["independent_holdout"]
    assert out["summary"]["status"] == "PASS_P4_FAST_PULLBACK_HOLDOUT_COLLECTION"
    assert out["summary"]["schema_version"] == "1.1.0"
    assert out["summary"]["collection_contract"]["legacy_r5_dependency"] is False
    assert holdout["row_count"] == 1
    assert holdout["hypotheses"]["H0_CURRENT_ALL"]["decisive_count"] == 1
    assert holdout["hypotheses"]["H1_RISK_LE_2PCT"]["decisive_count"] == 1
    assert (
        holdout["hypotheses"][
            "H2_RISK_LE_2PCT_PLUS_PULLBACK15_1H_LEADERSHIP"
        ]["decisive_count"]
        == 1
    )
    assert out["summary"]["new_scheduler"] is False
    assert out["summary"]["new_market_request"] is False


def test_unified_holdout_excludes_pre_watermark_rows():
    sf = strategy_forward(ready_at="2026-10-01T23:59:59Z")
    rf = exact_feed(exact_ready(decision_at="2026-10-01T23:59:59Z"))
    out = build_holdout_snapshot(
        strategy_forward=sf,
        ready_feed=rf,
        holdout_watermark=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["summary"]["source_pre_watermark_registration_count"] == 1
    assert out["summary"]["independent_holdout"]["row_count"] == 0
    assert out["summary"]["development"]["decisive_count"] == 16
    assert (
        out["summary"]["development"]["hypotheses"][
            "H2_RISK_LE_2PCT_PLUS_PULLBACK15_1H_LEADERSHIP"
        ]["tp1_first_rate_pct"]
        == 50.0
    )


def test_unified_holdout_exact_identity_mismatch_fails_closed():
    sf = strategy_forward(generation_id="UG-SOURCE")
    rf = exact_feed(exact_ready(generation_id="UG-READY"))
    out = build_holdout_snapshot(
        strategy_forward=sf,
        ready_feed=rf,
        holdout_watermark=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["summary"]["status"] == "P4_FAIL_CLOSED_INTEGRITY_ERRORS"
    assert out["summary"]["integrity_failure_count"] == 1
    assert "GENERATION_ID_MISMATCH" in out["summary"]["integrity_failures"][0]["failures"]


def test_unified_holdout_rejects_noncanonical_source_contract():
    sf = strategy_forward()
    sf["automatic_promotion"] = True
    out = build_holdout_snapshot(
        strategy_forward=sf,
        ready_feed=exact_feed(exact_ready()),
        holdout_watermark=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["summary"]["status"] == "P4_FAIL_CLOSED_SOURCE_CONTRACT"
    assert out["summary"]["source_contract_failure_count"] == 1
    assert out["summary"]["independent_holdout"]["row_count"] == 0



def test_prewatermark_legacy_registration_without_opportunity_id_is_excluded():
    sf = strategy_forward(ready_at="2026-09-24T08:18:30Z")
    sf["registrations"][0]["opportunity_id"] = None
    rf = exact_feed(
        exact_ready(
            decision_at="2026-09-24T05:45:00Z",
            opportunity_id="UO-CANONICAL",
        )
    )
    out = build_holdout_snapshot(
        strategy_forward=sf,
        ready_feed=rf,
        holdout_watermark=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["summary"]["status"] == "PASS_P4_FAST_PULLBACK_HOLDOUT_COLLECTION"
    assert out["summary"]["source_pre_watermark_registration_count"] == 1
    assert out["summary"]["integrity_failure_count"] == 0
    assert out["summary"]["independent_holdout"]["row_count"] == 0
