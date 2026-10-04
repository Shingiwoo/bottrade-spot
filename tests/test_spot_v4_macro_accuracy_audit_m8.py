from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.macro_accuracy_audit_v1 import (
    LAYER_METRICS,
    METRIC_NAMES,
    MacroAccuracyAuditError,
    MacroAccuracyPublishError,
    build_accuracy_audit,
    publish_accuracy_audit,
)
from screener_v33.spot_v4.macro_baseline_v1 import prepare_baseline


def baseline():
    return prepare_baseline({
      "schema":"SPOT_V4_MACRO_BASELINE_V1","schema_version":"1.0.0",
      "baseline_id":"MW-M8","week_id":"2026-10-05/2026-10-11",
      "generated_at":"2026-10-04T14:00:00+00:00",
      "generated_at_wib":"2026-10-04T21:00:00+07:00",
      "valid_from":"2026-10-05T00:00:00+07:00",
      "valid_until":"2026-10-12T00:00:00+07:00",
      "sop_version":"SOP_WEEKLY_MACRO_BTC_V1_1","status":"FROZEN",
      "parent_revision_id":None,"weekly_regime":"MIXED",
      "macro_cluster_state":{"INFLATION":"MIXED"},"macro_consistency":"MEDIUM",
      "financial_conditions":"TIGHT","liquidity_regime":"NEUTRAL",
      "macro_confidence":"MEDIUM","btc_current_state":{},
      "btc_path":{"base":["RANGE"],"bull":["RECLAIM"],"bear":["BREAKDOWN"],
                  "bull_switch":101000,"bear_switch":98000},
      "major_support":[98000],"major_resistance":[101000],
      "scheduled_events":[],"event_clusters":[],
      "daily_paths":{"SUN_NIGHT_TO_MON":[],"MON_TO_TUE":[],"TUE_TO_WED":[],
                     "WED_TO_THU":[],"THU_TO_FRI":[],"FRI_TO_WEEKEND":[]},
      "main_high_risk_windows_wib":[],
      "forecast_actual_ranges":[{
        "event_id":"EV-CPI","low":2.8,"high":3.0,"point_forecast":2.9,
        "point_tolerance":0.1,"expected_direction":"DOWN","previous":3.1
      }],
      "surprise_scenarios":[{
        "event_id":"EV-CPI","expected_surprise_class":"NEAR_CONSENSUS",
        "predicted_yield_direction":"DOWN","predicted_dxy_direction":"DOWN",
        "predicted_oil_override_state":"NONE",
        "predicted_btc_direction":"UP",
        "predicted_btc_immediate_direction":"UP",
        "predicted_btc_1h_direction":"UP",
        "predicted_btc_4h_direction":"UP",
        "predicted_reaction_timing":"DELAYED",
        "predicted_turning_window":"T+1H",
        "predicted_btc_magnitude_low_pct":1.0,
        "predicted_btc_magnitude_high_pct":3.0,
        "predicted_technical_level":"101000_RECLAIM",
        "predicted_support_resistance_reaction":"RESISTANCE_ACCEPTED",
        "predicted_absorption_classification":"NEGATIVE_CATALYST_ABSORBED",
        "predicted_btc_path":"BULL",
        "predicted_reforecast_decision":"KEEP",
      }],
      "priced_in_risk":{},"invalidation":{},
      "source_manifest":[{"source_id":"CAL-M8","source_type":"ECONOMIC_CALENDAR",
                          "reference":"calendar","retrieved_at":"2026-10-04T13:30:00+00:00"}],
      "completeness":{"calendar":"CALENDAR_VERIFIED"},
      "authority":{"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},
    })


def official_event(actual=2.9):
    return {
      "schema":"SPOT_V4_MACRO_EVENT_STATE_V1","event_state_id":"MES-CPI",
      "event_id":"EV-CPI","observed_at":"2026-10-10T12:31:00Z",
      "actual_verified":True,"actual":actual,"previous_original":3.1,
      "previous_revised":3.1,"surprise_class":"NEAR_CONSENSUS",
    }


def realized(**overrides):
    event={
      "event_id":"EV-CPI","evidence_as_of":"2026-10-12T02:00:00Z",
      "actual":2.9,"surprise_class":"NEAR_CONSENSUS",
      "actual_yield_direction":"DOWN","actual_dxy_direction":"DOWN",
      "actual_oil_override_state":"NONE","actual_btc_direction":"UP",
      "actual_btc_immediate_direction":"DOWN","actual_btc_1h_direction":"UP",
      "actual_btc_4h_direction":"UP","actual_reaction_timing":"DELAYED",
      "actual_turning_window":"T+1H","actual_btc_magnitude_pct":2.2,
      "actual_technical_level":"101000_RECLAIM",
      "actual_support_resistance_reaction":"RESISTANCE_ACCEPTED",
      "actual_absorption_classification":"NEGATIVE_CATALYST_ABSORBED",
      "actual_btc_path":"BULL","actual_reforecast_decision":"KEEP",
      "root_cause":"IMMEDIATE_FADE_THEN_DELAYED_ACCEPTANCE",
      "source_refs":["M2:EV-CPI","M3:T+1H"],
    }
    event.update(overrides)
    return {
      "schema":"SPOT_V4_MACRO_POST_WEEK_REALIZED_V1",
      "realized_packet_id":"MW-M8-REALIZED",
      "week_id":"2026-10-05/2026-10-11",
      "observed_at":"2026-10-12T03:00:00Z",
      "events":[event],
      "source_manifest":[{"source_id":"POST-WEEK","source_type":"POST_WEEK_EVIDENCE",
                          "reference":"frozen outcomes","retrieved_at":"2026-10-12T03:00:00Z"}],
    }


def audit(**kwargs):
    return build_accuracy_audit(
      baseline=baseline(),realized=realized(),
      event_states=[official_event()],
      generated_at="2026-10-12T03:05:00Z",**kwargs)


def test_separated_metrics_exist_and_combined_score_is_forbidden():
    a=audit()
    assert tuple(a["metrics"])==METRIC_NAMES
    assert set(a["layers"])==set(LAYER_METRICS)
    assert a["overall_accuracy_pct"] is None
    assert a["overall_score_forbidden"] is True
    assert all(v["combined_accuracy_pct"] is None for v in a["layers"].values())
    assert all(v["combined_score_forbidden"] is True for v in a["layers"].values())


def test_data_can_hit_while_one_btc_layer_metric_misses():
    a=audit()
    assert a["metrics"]["DATA_FORECAST_ACCURACY"]["hit"]==1
    assert a["metrics"]["DATA_RANGE_ACCURACY"]["hit"]==1
    assert a["metrics"]["DATA_DIRECTION_ACCURACY"]["hit"]==1
    assert a["metrics"]["BTC_IMMEDIATE_REACTION_ACCURACY"]["miss"]==1
    assert a["metrics"]["BTC_1H_REACTION_ACCURACY"]["hit"]==1


def test_event_retains_required_forecast_actual_path_and_root_cause():
    e=audit()["events"][0]
    assert e["predicted_actual_range"]=={"low":2.8,"high":3.0}
    assert e["actual"]==2.9
    assert e["forecast_error"]==0.0
    assert e["predicted_dxy_direction"]=="DOWN"
    assert e["actual_dxy_direction"]=="DOWN"
    assert e["predicted_yield_direction"]=="DOWN"
    assert e["actual_yield_direction"]=="DOWN"
    assert e["predicted_btc_path"]=="BULL"
    assert e["actual_btc_path"]=="BULL"
    assert e["path_status"]=="HIT"
    assert e["root_cause"]=="IMMEDIATE_FADE_THEN_DELAYED_ACCEPTANCE"


def test_unavailable_prediction_is_not_counted_as_miss():
    b=baseline()
    b["surprise_scenarios"]=[]
    b=prepare_baseline({k:v for k,v in b.items() if k!="content_hash"})
    a=build_accuracy_audit(
      baseline=b,realized=realized(),event_states=[official_event()],
      generated_at="2026-10-12T03:05:00Z")
    assert a["metrics"]["DXY_REACTION_ACCURACY"]["status"]=="UNAVAILABLE"
    assert a["metrics"]["DXY_REACTION_ACCURACY"]["miss"]==0


def test_audit_before_week_end_is_rejected():
    r=realized()
    r["observed_at"]="2026-10-11T00:00:00Z"
    with pytest.raises(MacroAccuracyAuditError,match="POST_WEEK_AUDIT_BEFORE_WEEK_END_FORBIDDEN"):
        build_accuracy_audit(
          baseline=baseline(),realized=r,event_states=[official_event()],
          generated_at="2026-10-12T03:05:00Z")


def test_realized_actual_cannot_conflict_with_official_event():
    with pytest.raises(MacroAccuracyAuditError,match="REALIZED_ACTUAL_CONFLICTS_OFFICIAL"):
        build_accuracy_audit(
          baseline=baseline(),realized=realized(actual=3.3),
          event_states=[official_event(2.9)],
          generated_at="2026-10-12T03:05:00Z")


def test_future_realized_evidence_is_rejected():
    r=realized()
    r["events"][0]["evidence_as_of"]="2026-10-12T04:00:00Z"
    with pytest.raises(MacroAccuracyAuditError,match="REALIZED_EVENT_EVIDENCE_TIME_INVALID"):
        build_accuracy_audit(
          baseline=baseline(),realized=r,event_states=[official_event()],
          generated_at="2026-10-12T04:05:00Z")


def test_audit_preserves_revision_identities_without_mutating_them():
    rev={"revision_id":"MR-M8-1","content_hash":"abc123"}
    a=build_accuracy_audit(
      baseline=baseline(),realized=realized(),event_states=[official_event()],
      revisions=[rev],generated_at="2026-10-12T03:05:00Z")
    assert a["revision_ids"]==["MR-M8-1"]
    assert a["revision_content_hashes"]==["abc123"]
    assert a["revision_mutation"] is False
    assert a["baseline_mutation"] is False
    assert a["hindsight_rewriting"]==0


def test_publish_is_immutable_and_idempotent(tmp_path:Path):
    a=audit()
    first=publish_accuracy_audit(a,state_root=tmp_path/"spot_v4_weekly_macro_context_v1")
    second=publish_accuracy_audit(a,state_root=tmp_path/"spot_v4_weekly_macro_context_v1")
    assert first.idempotent is False
    assert second.idempotent is True
    assert Path(first.audit_path).read_bytes()==Path(second.audit_path).read_bytes()


def test_publish_rejects_combined_score_or_hindsight_mutation(tmp_path:Path):
    a=audit()
    a["overall_accuracy_pct"]=75.0
    a["content_hash"]="bad"
    with pytest.raises(MacroAccuracyPublishError,match="COMBINED_ACCURACY_SCORE_FORBIDDEN"):
        publish_accuracy_audit(a,state_root=tmp_path/"spot_v4_weekly_macro_context_v1")

    b=audit()
    b["hindsight_rewriting"]=1
    with pytest.raises(MacroAccuracyPublishError,match="HINDSIGHT_MUTATION_FORBIDDEN"):
        publish_accuracy_audit(b,state_root=tmp_path/"spot_v4_weekly_macro_context_v1")


def test_legacy_macro_namespace_is_rejected(tmp_path:Path):
    with pytest.raises(MacroAccuracyPublishError,match="LEGACY_MACRO_NAMESPACE_FORBIDDEN"):
        publish_accuracy_audit(audit(),state_root=tmp_path/"spot_v4_macro_context_v1")


def test_audit_has_zero_trading_authority():
    a=audit()
    assert a["decision_authority"]=="NONE"
    assert a["ready_effect"]=="NONE"
    assert a["execution_effect"]=="NONE"


def test_partial_path_overlap_is_partial_credit():
    b=baseline()
    b["surprise_scenarios"][0]["predicted_btc_path"]=["RECLAIM","TREND_UP"]
    b=prepare_baseline({k:v for k,v in b.items() if k!="content_hash"})
    r=realized(actual_btc_path=["RECLAIM","RANGE"])
    a=build_accuracy_audit(
      baseline=b,realized=r,event_states=[official_event()],
      generated_at="2026-10-12T03:05:00Z")
    assert a["events"][0]["path_status"]=="PARTIAL"
    assert a["metrics"]["BTC_PATH_ACCURACY"]["partial"]==1
    assert a["metrics"]["BTC_PATH_ACCURACY"]["accuracy_pct"]==50.0


def test_explicit_path_invalidation_is_preserved():
    r=realized(path_invalidated=True)
    a=build_accuracy_audit(
      baseline=baseline(),realized=r,event_states=[official_event()],
      generated_at="2026-10-12T03:05:00Z")
    assert a["events"][0]["path_status"]=="INVALIDATED"
    assert a["metrics"]["BTC_PATH_ACCURACY"]["invalidated"]==1
