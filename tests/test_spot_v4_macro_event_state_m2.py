from __future__ import annotations
from copy import deepcopy
from pathlib import Path
import pytest
from screener_v33.spot_v4.macro_baseline_v1 import prepare_baseline
from screener_v33.spot_v4.macro_event_state_v1 import MacroEventValidationError, build_event_state, build_reconciliation_event_state, classify_surprise, normalize_source_schedule, publish_event_state, stable_event_identity

def baseline() -> dict:
    row={
      "schema":"SPOT_V4_MACRO_BASELINE_V1","schema_version":"1.0.0","baseline_id":"MW-2026-W41-v1","week_id":"2026-10-05/2026-10-11",
      "generated_at":"2026-10-04T14:00:00+00:00","generated_at_wib":"2026-10-04T21:00:00+07:00","valid_from":"2026-10-05T00:00:00+07:00","valid_until":"2026-10-12T00:00:00+07:00",
      "sop_version":"SOP_WEEKLY_MACRO_BTC_V1_1","status":"FROZEN","parent_revision_id":None,"weekly_regime":[],"macro_cluster_state":{},
      "macro_consistency":"MEDIUM","financial_conditions":"TIGHT","liquidity_regime":"NEUTRAL","macro_confidence":"MEDIUM","btc_current_state":{},
      "btc_path":{"base":[],"bull":[],"bear":[],"bull_switch":None,"bear_switch":None},"major_support":[],"major_resistance":[],
      "scheduled_events":[
        {"event_id":"EV-NFP","event_name":"Nonfarm Payrolls","event_category":"LABOR","importance":"HIGH","source_schedule":"CAL-1","source_consensus":"CAL-1",
         "scheduled_at_utc":"2026-10-09T12:30:00+00:00","release_time_wib":"2026-10-09T19:30:00+07:00","verification_status":"VERIFIED",
         "previous_original":80.0,"previous_revised":75.0,"consensus":70.0,"consensus_as_of":"2026-10-04T13:30:00+00:00",
         "surprise_policy":{"near_consensus_tolerance":5.0,"btc_friendly_when":"LOWER"}},
        {"event_id":"EV-UNEMP","event_name":"Unemployment Rate","event_category":"LABOR","importance":"HIGH","source_schedule":"CAL-1","source_consensus":"CAL-1",
         "scheduled_at_utc":"2026-10-09T12:30:00+00:00","release_time_wib":"2026-10-09T19:30:00+07:00","verification_status":"VERIFIED",
         "previous_original":4.3,"previous_revised":None,"consensus":4.4,"consensus_as_of":"2026-10-04T13:30:00+00:00"}
      ],
      "event_clusters":[{"event_cluster_id":"CL-LABOR-1","cluster_start_wib":"2026-10-09T19:25:00+07:00","cluster_end_wib":"2026-10-09T19:45:00+07:00",
        "cluster_components":["EV-NFP","EV-UNEMP"],"cluster_primary_driver":"EV-NFP","cluster_conflict_risk":"HIGH","cluster_importance":"VERY_HIGH","cluster_state":"MIXED"}],
      "daily_paths":{"SUN_NIGHT_TO_MON":[],"MON_TO_TUE":[],"TUE_TO_WED":[],"WED_TO_THU":[],"THU_TO_FRI":[],"FRI_TO_WEEKEND":[]},
      "main_high_risk_windows_wib":[],"forecast_actual_ranges":[],"surprise_scenarios":[],"priced_in_risk":{},"invalidation":{},
      "source_manifest":[{"source_id":"CAL-1","source_type":"ECONOMIC_CALENDAR","reference":"calendar","retrieved_at":"2026-10-04T13:30:00+00:00"}],
      "completeness":{"calendar":"CALENDAR_VERIFIED"},"authority":{"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},
    }
    return prepare_baseline(row)

def official(actual=60.0) -> dict:
    return {"source_id":"BLS-NFP-202610","source_type":"BLS","publisher":"U.S. Bureau of Labor Statistics","reference":"bls:employment-situation","retrieved_at":"2026-10-09T12:31:00+00:00","actual_verified":True,"actual":actual,"previous_original":80.0,"previous_revised":75.0}

def test_dst_normalization_changes_wib_clock_after_us_dst_end():
    before=normalize_source_schedule("2026-10-30T08:30:00","America/New_York")
    after=normalize_source_schedule("2026-11-06T08:30:00","America/New_York")
    assert before["scheduled_at_utc"].startswith("2026-10-30T12:30:00")
    assert before["scheduled_at_wib"].startswith("2026-10-30T19:30:00")
    assert after["scheduled_at_utc"].startswith("2026-11-06T13:30:00")
    assert after["scheduled_at_wib"].startswith("2026-11-06T20:30:00")

def test_event_identity_is_stable():
    e=baseline()["scheduled_events"][0]
    assert stable_event_identity(e)==stable_event_identity(dict(reversed(list(e.items()))))

def test_wait_official_after_release():
    state=build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:30:05+00:00")
    assert state["lifecycle"]=="WAIT_OFFICIAL"
    assert state["actual"] is None and state["actual_status"]=="WAIT_OFFICIAL"

def test_scheduled_before_release():
    state=build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:00:00+00:00")
    assert state["lifecycle"]=="SCHEDULED" and state["actual_status"]=="UNPUBLISHED"

def test_official_actual_and_revision_preserved():
    state=build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:31:05+00:00",official_actual=official())
    assert state["lifecycle"]=="OFFICIAL_ACTUAL"
    assert state["actual_verified"] is True
    assert state["actual"]==60.0
    assert state["previous_original"]==80.0 and state["previous_revised"]==75.0
    assert len(state["previous_history"])>=4

def test_calendar_provider_cannot_verify_actual():
    bad=official(); bad["source_type"]="ECONOMIC_CALENDAR"
    with pytest.raises(MacroEventValidationError,match="CALENDAR_PROVIDER_CANNOT"):
        build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:31:05+00:00",official_actual=bad)

def test_unverified_actual_rejected():
    bad=official(); bad["actual_verified"]=False
    with pytest.raises(MacroEventValidationError,match="MUST_BE_TRUE"):
        build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:31:05+00:00",official_actual=bad)

def test_surprise_numeric_is_separate_from_btc_semantics():
    event=baseline()["scheduled_events"][0]
    s=classify_surprise(event,60)
    assert s["surprise_value"]==-10
    assert s["surprise_class"]=="BELOW_CONSENSUS"
    assert s["btc_surprise_class"]=="DOVISH_OR_BTC_FRIENDLY_SURPRISE"
    event2=deepcopy(event); event2.pop("surprise_policy")
    assert classify_surprise(event2,60)["btc_surprise_class"]=="UNCLASSIFIED"

def test_near_consensus_tolerance():
    s=classify_surprise(baseline()["scheduled_events"][0],73)
    assert s["surprise_class"]=="NEAR_CONSENSUS"
    assert s["btc_surprise_class"]=="NEAR_CONSENSUS_OR_PRICED_IN"

def test_utc_wib_mismatch_fails():
    row=baseline(); row["scheduled_events"][0]["release_time_wib"]="2026-10-09T20:30:00+07:00"
    row.pop("content_hash",None)
    row=prepare_baseline(row)
    with pytest.raises(MacroEventValidationError,match="UTC_WIB_INSTANT_MISMATCH"):
        build_event_state(row,event_id="EV-NFP",observed_at="2026-10-09T12:00:00+00:00")

def test_cluster_unknown_component_fails():
    row=baseline(); row["event_clusters"][0]["cluster_components"].append("EV-UNKNOWN")
    row.pop("content_hash",None); row=prepare_baseline(row)
    with pytest.raises(MacroEventValidationError,match="UNKNOWN_EVENT"):
        build_event_state(row,event_id="EV-NFP",observed_at="2026-10-09T12:00:00+00:00")

def test_publish_event_state_immutable_and_latest(tmp_path: Path):
    state=build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:31:05+00:00",official_actual=official())
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    first=publish_event_state(state,state_root=root); second=publish_event_state(state,state_root=root)
    assert first["created"] is True and second["created"] is False
    assert (root/"latest_event_state.json").exists()
    assert (root/"events"/"EV-NFP"/"latest.json").exists()

def test_cluster_id_attached_to_state():
    state=build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:00:00+00:00")
    assert state["event_cluster_id"]=="CL-LABOR-1"

def test_authority_remains_none():
    state=build_event_state(baseline(),event_id="EV-NFP",observed_at="2026-10-09T12:00:00+00:00")
    assert state["decision_authority"]=="NONE"
    assert state["ready_effect"]=="NONE"
    assert state["execution_effect"]=="NONE"


def reconciliation_event() -> dict:
    return {
        "event_id": "WKND-OPEC-2026-10-04",
        "event_name": "OPEC+ November 2026 production decision",
        "event_category": "ENERGY_POLICY",
        "importance": "HIGH",
        "source_schedule": "https://www.opec.org/pr-detail/1891616-4-october-2026.html",
        "first_official_observed_at": "2026-10-04T18:30:00+00:00",
        "consensus": None,
    }


def reconciliation_actual() -> dict:
    return {
        "source_id": "OPEC-PR-1891616-20261004",
        "source_type": "OFFICIAL_PUBLISHER",
        "publisher": "Organization of the Petroleum Exporting Countries",
        "reference": "https://www.opec.org/pr-detail/1891616-4-october-2026.html",
        "retrieved_at": "2026-10-04T18:30:00+00:00",
        "actual_verified": True,
        "actual": "MAINTAIN_SEPTEMBER_2026_REQUIRED_PRODUCTION_FOR_NOVEMBER_2026",
    }


def test_reconciliation_only_event_can_recover_omitted_weekend_event():
    base=baseline()
    original_hash=base["content_hash"]
    state=build_reconciliation_event_state(
        base,event=reconciliation_event(),observed_at="2026-10-04T18:31:00+00:00",
        official_actual=reconciliation_actual(),
    )
    assert state["lifecycle"]=="OFFICIAL_ACTUAL"
    assert state["reconciliation_only"] is True
    assert state["reconciliation_reason"]=="OMITTED_WEEKEND_INVENTORY"
    assert state["baseline_event_omission_confirmed"] is True
    assert state["time_basis"]=="FIRST_OFFICIAL_OBSERVED_AT"
    assert state["scheduled_at_utc"].startswith("2026-10-04T18:30:00")
    assert state["release_time_wib"].startswith("2026-10-05T01:30:00")
    assert state["decision_authority"]=="NONE"
    assert base["content_hash"]==original_hash
    assert "WKND-OPEC-2026-10-04" not in {x["event_id"] for x in base["scheduled_events"]}


def test_reconciliation_rejects_event_already_in_frozen_baseline():
    event=reconciliation_event()
    event["event_id"]="EV-NFP"
    with pytest.raises(MacroEventValidationError,match="ALREADY_IN_BASELINE"):
        build_reconciliation_event_state(
            baseline(),event=event,observed_at="2026-10-04T18:31:00+00:00",
            official_actual=reconciliation_actual(),
        )


def test_reconciliation_requires_verified_official_actual():
    actual=reconciliation_actual()
    actual["actual_verified"]=False
    with pytest.raises(MacroEventValidationError,match="MUST_BE_TRUE"):
        build_reconciliation_event_state(
            baseline(),event=reconciliation_event(),observed_at="2026-10-04T18:31:00+00:00",
            official_actual=actual,
        )


def test_reconciliation_rejects_backdated_observation():
    with pytest.raises(MacroEventValidationError,match="CANNOT_BE_FUTURE_OF_OBSERVED_AT"):
        build_reconciliation_event_state(
            baseline(),event=reconciliation_event(),observed_at="2026-10-04T18:29:00+00:00",
            official_actual=reconciliation_actual(),
        )


def test_reconciliation_publish_is_immutable(tmp_path: Path):
    state=build_reconciliation_event_state(
        baseline(),event=reconciliation_event(),observed_at="2026-10-04T18:31:00+00:00",
        official_actual=reconciliation_actual(),
    )
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    first=publish_event_state(state,state_root=root)
    second=publish_event_state(state,state_root=root)
    assert first["created"] is True and second["created"] is False
    assert (root/"events"/"WKND-OPEC-2026-10-04"/"latest.json").exists()
