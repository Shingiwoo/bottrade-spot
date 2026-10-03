from __future__ import annotations
from copy import deepcopy
from datetime import UTC, datetime
import json
from pathlib import Path
import subprocess, sys
import pytest
from screener_v33.spot_v4.macro_baseline_v1 import MacroBaselinePublishError, MacroBaselineValidationError, content_hash, prepare_baseline, publish_baseline, validate_baseline

def baseline() -> dict:
    return {
      "schema":"SPOT_V4_MACRO_BASELINE_V1","schema_version":"1.0.0",
      "baseline_id":"MW-2026-W41-v1","week_id":"2026-10-05/2026-10-11",
      "generated_at":"2026-10-04T14:00:00+00:00","generated_at_wib":"2026-10-04T21:00:00+07:00",
      "valid_from":"2026-10-05T00:00:00+07:00","valid_until":"2026-10-12T00:00:00+07:00",
      "sop_version":"SOP_WEEKLY_MACRO_BTC_V1_1","status":"FROZEN","parent_revision_id":None,
      "weekly_regime":["LABOR_COOLING","YIELD_SENSITIVE"],"macro_cluster_state":{"LABOR":"COOLING"},
      "macro_consistency":"MEDIUM","financial_conditions":"TIGHT","liquidity_regime":"NEUTRAL","macro_confidence":"MEDIUM",
      "btc_current_state":{"state":"RECOVERY"},
      "btc_path":{"base":["HOLD_SUPPORT"],"bull":["ACCEPT_BULL_SWITCH"],"bear":["LOSE_BEAR_SWITCH"],"bull_switch":87400,"bear_switch":82650},
      "major_support":[82650],"major_resistance":[87400],
      "scheduled_events":[{"event_id":"EV-US-ISM-SVC-20261005","event_name":"ISM Services","event_category":"GROWTH","importance":"HIGH",
        "source_schedule":"verified-calendar","source_consensus":"verified-calendar","scheduled_at_utc":"2026-10-05T14:00:00+00:00",
        "release_time_wib":"2026-10-05T21:00:00+07:00","verification_status":"VERIFIED","previous_original":52.0,"previous_revised":None,
        "consensus":51.8,"consensus_as_of":"2026-10-04T13:30:00+00:00"}],
      "event_clusters":[],
      "daily_paths":{"SUN_NIGHT_TO_MON":[],"MON_TO_TUE":[],"TUE_TO_WED":[],"WED_TO_THU":[],"THU_TO_FRI":[],"FRI_TO_WEEKEND":[]},
      "main_high_risk_windows_wib":["2026-10-05T20:30:00+07:00/2026-10-05T21:30:00+07:00"],
      "forecast_actual_ranges":[],"surprise_scenarios":[],"priced_in_risk":{"state":"MIXED"},"invalidation":{"macro":[],"btc":[]},
      "source_manifest":[{"source_id":"SRC-CAL-1","source_type":"ECONOMIC_CALENDAR","reference":"provider:event-calendar","retrieved_at":"2026-10-04T13:30:00+00:00"}],
      "completeness":{"calendar":"CALENDAR_VERIFIED","macro_series":"PARTIAL"},
      "authority":{"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},
    }

def test_valid_and_hash_stable():
    row=prepare_baseline(baseline()); assert len(row["content_hash"])==64
    assert row["content_hash"]==content_hash(row)
    assert prepare_baseline(dict(reversed(list(baseline().items()))))["content_hash"]==row["content_hash"]
    validate_baseline(row,require_content_hash=True)

@pytest.mark.parametrize("field,value,needle",[
 ("schema","BAD","schema:MUST_EQUAL"),("schema_version","9","schema_version:MUST_EQUAL"),
 ("sop_version","1.0","sop_version:MUST_EQUAL"),("week_id","2026-10-05/2026-10-10","EXPECTED_7_CALENDAR_DAYS"),
 ("source_manifest",[],"NONEMPTY_LIST_REQUIRED")])
def test_core_fail_closed(field,value,needle):
    row=baseline(); row[field]=value
    with pytest.raises(MacroBaselineValidationError) as exc: prepare_baseline(row)
    assert needle in str(exc.value)

def test_wib_same_instant():
    row=baseline(); row["generated_at_wib"]="2026-10-04T20:00:00+07:00"
    with pytest.raises(MacroBaselineValidationError,match="INSTANT_MISMATCH"): prepare_baseline(row)

def test_event_provenance():
    row=baseline(); del row["scheduled_events"][0]["source_schedule"]; del row["scheduled_events"][0]["source_consensus"]
    with pytest.raises(MacroBaselineValidationError) as exc: prepare_baseline(row)
    assert "source_schedule:REQUIRED" in str(exc.value) and "source_consensus:REQUIRED" in str(exc.value)

def test_no_released_actual():
    row=baseline(); row["scheduled_events"][0]["official_actual"]=53.1
    with pytest.raises(MacroBaselineValidationError,match="FROZEN_BASELINE_CANNOT_CONTAIN_RELEASED_ACTUAL"): prepare_baseline(row)

def test_no_authority_escalation():
    row=baseline(); row["authority"]["ready_effect"]="RANK"
    with pytest.raises(MacroBaselineValidationError,match="authority.ready_effect:MUST_BE_NONE"): prepare_baseline(row)

def test_publish_and_pointer(tmp_path: Path):
    root=tmp_path/"research"/"spot_v4_weekly_macro_context_v1"
    result=publish_baseline(baseline(),state_root=root,activated_at=datetime(2026,10,4,14,1,tzinfo=UTC))
    assert not result.idempotent
    frozen=json.loads((root/"baselines"/"MW-2026-W41-v1.json").read_text())
    active=json.loads((root/"macro_baseline_active.json").read_text())
    assert frozen["content_hash"]==result.content_hash==active["content_hash"]
    assert active["decision_authority"]=="NONE"
    assert (root/"latest_baseline.json").exists() and (root/"latest_summary.json").exists()
    assert (root/"hash_index"/f"{result.content_hash}.json").exists()

def test_republish_idempotent(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    first=publish_baseline(baseline(),state_root=root); second=publish_baseline(baseline(),state_root=root)
    assert first.content_hash==second.content_hash and second.idempotent

def test_same_week_different_baseline_rejected(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"; publish_baseline(baseline(),state_root=root)
    row=baseline(); row["baseline_id"]="MW-2026-W41-v2"
    with pytest.raises(MacroBaselinePublishError,match="BASELINE_WEEK_ALREADY_FROZEN"): publish_baseline(row,state_root=root)

def test_same_id_rewrite_rejected(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"; publish_baseline(baseline(),state_root=root)
    row=baseline(); row["macro_confidence"]="HIGH"
    with pytest.raises(MacroBaselinePublishError): publish_baseline(row,state_root=root)

def test_older_week_cannot_replace_active(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"; publish_baseline(baseline(),state_root=root)
    row=baseline(); row.update({"baseline_id":"MW-2026-W40-v1","week_id":"2026-09-28/2026-10-04","valid_from":"2026-09-28T00:00:00+07:00","valid_until":"2026-10-05T00:00:00+07:00"})
    with pytest.raises(MacroBaselinePublishError,match="STALE_BASELINE_ACTIVATION"): publish_baseline(row,state_root=root)

def test_legacy_namespace_forbidden(tmp_path: Path):
    with pytest.raises(MacroBaselinePublishError,match="LEGACY_MACRO_NAMESPACE_FORBIDDEN"): publish_baseline(baseline(),state_root=tmp_path/"spot_v4_macro_context_v1")

def test_cli_smoke(tmp_path: Path):
    source=tmp_path/"baseline.json"; source.write_text(json.dumps(baseline()))
    repo=Path(__file__).resolve().parents[1]
    v=subprocess.run([sys.executable,str(repo/"scripts"/"spot_v4_macro_baseline_validate_v1.py"),str(source)],cwd=repo,text=True,capture_output=True)
    assert v.returncode==0, v.stderr+v.stdout
    root=tmp_path/"state"/"spot_v4_weekly_macro_context_v1"
    p=subprocess.run([sys.executable,str(repo/"scripts"/"spot_v4_macro_baseline_publish_v1.py"),str(source),"--state-root",str(root)],cwd=repo,text=True,capture_output=True)
    assert p.returncode==0, p.stderr+p.stdout
    assert (root/"macro_baseline_active.json").exists()
