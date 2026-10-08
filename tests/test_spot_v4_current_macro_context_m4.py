from __future__ import annotations
from datetime import UTC, datetime, timedelta
from pathlib import Path
import json

from screener_v33.spot_v4.current_macro_context_v1 import (
    build_current_macro_context,
    build_current_macro_context_from_state_root,
)
from screener_v33.spot_v4.macro_baseline_v1 import prepare_baseline
from screener_v33.spot_v4.macro_revision_v1 import prepare_revision

AS_OF=datetime(2026,10,9,13,30,tzinfo=UTC)

def baseline():
    row={
      "schema":"SPOT_V4_MACRO_BASELINE_V1","schema_version":"1.0.0","baseline_id":"MW-M4","week_id":"2026-10-05/2026-10-11",
      "generated_at":"2026-10-04T14:00:00+00:00","generated_at_wib":"2026-10-04T21:00:00+07:00",
      "valid_from":"2026-10-05T00:00:00+07:00","valid_until":"2026-10-12T00:00:00+07:00",
      "sop_version":"SOP_WEEKLY_MACRO_BTC_V1_1","status":"FROZEN","parent_revision_id":None,
      "weekly_regime":"MIXED","macro_cluster_state":{"LABOR":"MIXED"},"macro_consistency":"MEDIUM",
      "financial_conditions":"TIGHT","liquidity_regime":"NEUTRAL","macro_confidence":"MEDIUM",
      "btc_current_state":{},"btc_path":{"base":["RANGE"],"bull":["RECLAIM"],"bear":["BREAKDOWN"],"bull_switch":101000,"bear_switch":98000},
      "major_support":[98000],"major_resistance":[101000],
      "scheduled_events":[{"event_id":"EV-FUTURE","event_name":"Future Event","event_category":"INFLATION","importance":"HIGH",
        "source_schedule":"CAL-1","source_consensus":"CAL-1","scheduled_at_utc":"2026-10-10T12:30:00+00:00",
        "release_time_wib":"2026-10-10T19:30:00+07:00","verification_status":"VERIFIED","previous_original":2.9,
        "previous_revised":None,"consensus":2.8,"consensus_as_of":"2026-10-04T13:30:00+00:00"}],
      "event_clusters":[],"daily_paths":{"SUN_NIGHT_TO_MON":[],"MON_TO_TUE":[],"TUE_TO_WED":[],"WED_TO_THU":[],"THU_TO_FRI":[],"FRI_TO_WEEKEND":[]},
      "main_high_risk_windows_wib":[],"forecast_actual_ranges":[],"surprise_scenarios":[],"priced_in_risk":{},"invalidation":{},
      "source_manifest":[{"source_id":"CAL-1","source_type":"ECONOMIC_CALENDAR","reference":"calendar","retrieved_at":"2026-10-04T13:30:00+00:00"}],
      "completeness":{"calendar":"CALENDAR_VERIFIED"},"authority":{"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},
    }
    return prepare_baseline(row)

def event(observed="2026-10-09T12:31:00+00:00"):
    return {"schema":"SPOT_V4_MACRO_EVENT_STATE_V1","event_state_id":"MES-1","event_id":"EV-NFP","event_cluster_id":"CL-1",
      "baseline_id":"MW-M4","observed_at":observed,"lifecycle":"OFFICIAL_ACTUAL","previous_original":80,"previous_revised":75,
      "consensus":70,"actual":60,"actual_verified":True,"surprise_value":-10,"surprise_class":"BELOW_CONSENSUS"}

def reaction(observed="2026-10-09T13:30:00+00:00"):
    return {"schema":"SPOT_V4_MACRO_REACTION_SNAPSHOT_V1","reaction_snapshot_id":"MRS-1","event_state_id":"MES-1",
      "event_id":"EV-NFP","event_cluster_id":"CL-1","baseline_id":"MW-M4","checkpoint":"T+1H","observed_at":observed,
      "btc":{"price":100500},"cross_market":{"us2y":{"value":4.8},"us10y":{"value":5.2},"dxy":{"value":100},"oil":{"value":95}},
      "flow":{"spot":{"volume_1h_quote":1e9,"rvol_1h_vs_prior3h":1.2,"taker_buy_ratio_1h":0.55},
      "futures":{"open_interest":{"current_value":1e8},"funding_rate_pct":0.01,"taker_buy_sell_ratio":1.1}},
      "technical":{"acceptance":"BULLISH_ACCEPTED"}}

def test_no_baseline_is_explicit_unavailable():
    c=build_current_macro_context(baseline=None,as_of=AS_OF)
    assert c["status"]=="UNAVAILABLE"
    assert c["source_complete"] is False
    assert c["decision_authority"]=="NONE"

def test_fresh_baseline_builds_context():
    c=build_current_macro_context(baseline=baseline(),as_of=AS_OF)
    assert c["status"]=="AVAILABLE"
    assert c["baseline_id"]=="MW-M4"
    assert c["next_event_id"]=="EV-FUTURE"
    assert c["btc_bull_switch"]==101000
    assert c["macro_context_id"].startswith("CMC-")

def test_event_and_reaction_are_causal():
    c=build_current_macro_context(baseline=baseline(),as_of=AS_OF,event_states=[event()],reaction_snapshots=[reaction()])
    assert c["event_state_id"]=="MES-1"
    assert c["reaction_snapshot_id"]=="MRS-1"
    assert c["actual"]==60
    assert c["btc_price"]==100500
    assert c["DXY"]==100

def test_future_event_and_reaction_are_not_backfilled():
    c=build_current_macro_context(
      baseline=baseline(),as_of="2026-10-09T12:00:00+00:00",
      event_states=[event("2026-10-09T12:31:00+00:00")],
      reaction_snapshots=[reaction("2026-10-09T13:30:00+00:00")])
    assert c["event_state_id"] is None
    assert c["reaction_snapshot_id"] is None
    assert c["actual"] is None

def test_expired_baseline_is_stale_not_missing():
    c=build_current_macro_context(baseline=baseline(),as_of="2026-10-12T01:00:00+07:00")
    assert c["status"]=="STALE"
    assert c["source_complete"] is False
    assert "ACTIVE_BASELINE_EXPIRED" in c["degraded_sources"]

def test_state_root_selects_latest_causal_not_future(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    (root/"baselines").mkdir(parents=True)
    b=baseline()
    bp=root/"baselines"/"MW-M4.json"; bp.write_text(json.dumps(b))
    (root/"macro_baseline_active.json").write_text(json.dumps({
      "baseline_id":"MW-M4","baseline_path":str(bp),"activated_at":"2026-10-04T14:01:00+00:00"}))
    (root/"events"/"EV").mkdir(parents=True)
    (root/"events"/"EV"/"past.json").write_text(json.dumps(event("2026-10-09T12:31:00+00:00")))
    (root/"events"/"EV"/"future.json").write_text(json.dumps(event("2026-10-09T14:31:00+00:00")))
    (root/"reaction_snapshots"/"EV"/"T+1H").mkdir(parents=True)
    (root/"reaction_snapshots"/"EV"/"T+1H"/"past.json").write_text(json.dumps(reaction()))
    c=build_current_macro_context_from_state_root(root,as_of=AS_OF)
    assert c["event_state_id"]=="MES-1"
    assert c["reaction_snapshot_id"]=="MRS-1"


def revision_calendar_overlay():
    b=baseline()
    row={
      "schema":"SPOT_V4_MACRO_REVISION_V1","schema_version":"1.0.0","revision_id":"MW-M4-R1",
      "baseline_id":"MW-M4","week_id":"2026-10-05/2026-10-11","revision_number":1,
      "parent_revision_id":None,"parent_content_hash":b["content_hash"],
      "generated_at":"2026-10-09T13:00:00+00:00","generated_at_wib":"2026-10-09T20:00:00+07:00",
      "sop_version":"SOP_WEEKLY_MACRO_BTC_V1_1","path_status":"MINOR_REVISE",
      "reforecast_required":False,"rebase_reason":None,
      "reasoning_summary":"Add verified future calendar after frozen baseline.",
      "reasoning_provenance":{"operator":"test","reasoning_mode":"TEST","created_from":"M4_FIXTURE"},
      "source_macro_context_id":"CMC-SOURCE","source_macro_context_as_of":"2026-10-09T12:59:00+00:00",
      "source_event_state_id":None,"source_reaction_snapshot_id":None,
      "btc_path_state":"PULLBACK_NEAR_REBASE",
      "scheduled_events":[{
        "event_id":"EV-OVERLAY","event_name":"Overlay Future Event","event_category":"LABOR",
        "importance":"HIGH","source_schedule":"CAL-2","scheduled_at_utc":"2026-10-09T14:30:00+00:00",
        "release_time_wib":"2026-10-09T21:30:00+07:00","verification_status":"VERIFIED",
        "previous_original":None,"previous_revised":None,"consensus":None
      }],
      "authority":{"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},
    }
    prepared=prepare_revision(row,baseline=b)
    prepared["activated_at"]="2026-10-09T13:01:00+00:00"
    return prepared


def test_revision_calendar_overlay_supplies_next_event_without_mutating_baseline():
    b=baseline()
    c=build_current_macro_context(
      baseline=b,
      as_of=AS_OF,
      active_revision=revision_calendar_overlay(),
    )
    assert b["scheduled_events"][0]["event_id"]=="EV-FUTURE"
    assert c["active_revision_id"]=="MW-M4-R1"
    assert c["btc_path_state"]=="PULLBACK_NEAR_REBASE"
    assert c["next_event_id"]=="EV-OVERLAY"
    assert c["next_event_name"]=="Overlay Future Event"
    assert c["next_event_at_wib"]=="2026-10-09T21:30:00+07:00"
