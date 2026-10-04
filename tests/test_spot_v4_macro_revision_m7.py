from __future__ import annotations

from datetime import UTC, datetime
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.current_macro_context_v1 import (
    build_current_macro_context,
    build_current_macro_context_from_state_root,
)
from screener_v33.spot_v4.macro_baseline_v1 import prepare_baseline
from screener_v33.spot_v4.macro_revision_v1 import (
    MacroRevisionPublishError,
    evaluate_reforecast_requirement,
    prepare_revision,
    publish_revision,
)

AS_OF = datetime(2026, 10, 9, 13, 30, tzinfo=UTC)


def baseline():
    return prepare_baseline({
        "schema":"SPOT_V4_MACRO_BASELINE_V1","schema_version":"1.0.0",
        "baseline_id":"MW-M7","week_id":"2026-10-05/2026-10-11",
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
        "main_high_risk_windows_wib":[],"forecast_actual_ranges":[],
        "surprise_scenarios":[],"priced_in_risk":{},"invalidation":{},
        "source_manifest":[{"source_id":"CAL-M7","source_type":"ECONOMIC_CALENDAR",
                            "reference":"calendar","retrieved_at":"2026-10-04T13:30:00+00:00"}],
        "completeness":{"calendar":"CALENDAR_VERIFIED"},
        "authority":{"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},
    })


def event(state_id="MES-M7"):
    return {
        "schema":"SPOT_V4_MACRO_EVENT_STATE_V1","event_state_id":state_id,
        "event_id":"EV-M7","baseline_id":"MW-M7",
        "observed_at":"2026-10-09T12:31:00+00:00",
        "lifecycle":"OFFICIAL_ACTUAL","actual_verified":True,
    }


def reaction(snap_id="MRS-M7", catalyst="POSITIVE_CATALYST_FAILED", observed="2026-10-09T13:20:00+00:00"):
    return {
        "schema":"SPOT_V4_MACRO_REACTION_SNAPSHOT_V1",
        "reaction_snapshot_id":snap_id,"event_state_id":"MES-M7",
        "event_id":"EV-M7","baseline_id":"MW-M7",
        "checkpoint":"T+1H","observed_at":observed,
        "catalyst_state":catalyst,
        "cross_market":{},"flow":{},"technical":{},
    }


def revision_payload(base, *, number=1, revision_id="MR-M7-001",
                     parent_revision_id=None, parent_hash=None,
                     source_reaction_snapshot_id="MRS-M7",
                     path_status="REBASE"):
    return {
        "schema":"SPOT_V4_MACRO_REVISION_V1","schema_version":"1.0.0",
        "revision_id":revision_id,"baseline_id":base["baseline_id"],
        "week_id":base["week_id"],"revision_number":number,
        "parent_revision_id":parent_revision_id,
        "parent_content_hash":parent_hash or base["content_hash"],
        "generated_at":"2026-10-09T13:25:00+00:00",
        "generated_at_wib":"2026-10-09T20:25:00+07:00",
        "sop_version":"SOP_WEEKLY_MACRO_BTC_V1_1",
        "path_status":path_status,"reforecast_required":False,
        "rebase_reason":"REBASE_CATALYST_FAILURE" if path_status in {"REBASE","FAILED"} else None,
        "reasoning_summary":"Catalyst failed with opposite BTC acceptance; weekly path re-based.",
        "reasoning_provenance":{"operator":"ChatGPT/operator","reasoning_mode":"HUMAN_IN_LOOP",
                                "created_from":"CURRENT_MACRO_CONTEXT"},
        "source_macro_context_id":"CMC-M7-SOURCE",
        "source_macro_context_as_of":"2026-10-09T13:20:00+00:00",
        "source_event_state_id":"MES-M7",
        "source_reaction_snapshot_id":source_reaction_snapshot_id,
        "weekly_regime":"RISK_OFF_MIXED",
        "btc_base_path":["LOWER_RANGE"],
        "btc_bull_path":["RECLAIM_REQUIRED"],
        "btc_bear_path":["BREAKDOWN_CONTINUATION"],
        "btc_bull_switch":100500,"btc_bear_switch":97500,
        "btc_path_state":"REBASE",
        "macro_alignment":"BEARISH_CONFLICT",
        "macro_risk":"HIGH",
        "authority":{"decision_authority":"NONE","ready_effect":"NONE","execution_effect":"NONE"},
    }


def seed_baseline(root: Path, base):
    (root/"baselines").mkdir(parents=True)
    bp=root/"baselines"/f"{base['baseline_id']}.json"
    bp.write_text(json.dumps(base))
    (root/"latest_baseline.json").write_text(json.dumps(base))
    (root/"macro_baseline_active.json").write_text(json.dumps({
        "baseline_id":base["baseline_id"],"week_id":base["week_id"],
        "baseline_path":str(bp),"activated_at":"2026-10-04T14:01:00Z"
    }))


def test_catalyst_failure_flags_reforecast_without_changing_path():
    out=evaluate_reforecast_requirement(event(),reaction())
    assert out["reforecast_required"] is True
    assert out["rebase_reason"]=="REBASE_CATALYST_FAILURE"
    c=build_current_macro_context(
        baseline=baseline(),as_of=AS_OF,event_states=[event()],
        reaction_snapshots=[reaction()])
    assert c["reforecast_required"] is True
    assert c["rebase_reason"]=="REBASE_CATALYST_FAILURE"
    assert c["path_status"]=="KEEP"
    assert c["decision_authority"]=="NONE"


@pytest.mark.parametrize(("catalyst","reason"),[
    ("NEGATIVE_CATALYST_ABSORBED","REBASE_CATALYST_ABSORPTION"),
    ("CATALYST_CONFLICT","REBASE_RATES_DXY"),
])
def test_other_explicit_reforecast_triggers(catalyst, reason):
    out=evaluate_reforecast_requirement(event(),reaction(catalyst=catalyst))
    assert out["reforecast_required"] is True
    assert out["rebase_reason"]==reason


def test_accepted_or_unresolved_catalyst_does_not_force_reforecast():
    for catalyst in ("POSITIVE_CATALYST_ACCEPTED","NEGATIVE_CATALYST_ACCEPTED","UNRESOLVED"):
        out=evaluate_reforecast_requirement(event(),reaction(catalyst=catalyst))
        assert out["reforecast_required"] is False
        assert out["rebase_reason"] is None


def test_prepare_revision_requires_operator_provenance_and_none_authority():
    base=baseline()
    row=prepare_revision(revision_payload(base),baseline=base)
    assert row["content_hash"]
    assert row["reforecast_required"] is False
    assert row["authority"]["decision_authority"]=="NONE"


def test_publish_first_and_second_revision_chain_is_immutable(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    base=baseline(); seed_baseline(root,base)
    first=prepare_revision(revision_payload(base),baseline=base)
    r1=publish_revision(first,state_root=root,activated_at=datetime(2026,10,9,13,26,tzinfo=UTC))
    assert r1.status=="REVISION_ACTIVATED"
    frozen=(root/"revisions"/"MR-M7-001.json").read_bytes()

    second_payload=revision_payload(
        base,number=2,revision_id="MR-M7-002",
        parent_revision_id="MR-M7-001",parent_hash=first["content_hash"],
        source_reaction_snapshot_id="MRS-M7-2",path_status="MINOR_REVISE")
    second_payload["generated_at"]="2026-10-09T14:00:00+00:00"
    second_payload["generated_at_wib"]="2026-10-09T21:00:00+07:00"
    second_payload["reasoning_summary"]="Later evidence needs a minor path refinement."
    second=prepare_revision(second_payload,baseline=base)
    r2=publish_revision(second,state_root=root,activated_at=datetime(2026,10,9,14,1,tzinfo=UTC))
    assert r2.revision_number==2
    assert (root/"revisions"/"MR-M7-001.json").read_bytes()==frozen
    pointer=json.loads((root/"macro_revision_active.json").read_text())
    assert pointer["revision_id"]=="MR-M7-002"


def test_publish_rejects_skipped_revision_number(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    base=baseline(); seed_baseline(root,base)
    bad=revision_payload(base,number=2,revision_id="MR-M7-002",parent_revision_id="MR-X")
    with pytest.raises(MacroRevisionPublishError,match="REVISION_NUMBER_OUT_OF_SEQUENCE"):
        publish_revision(bad,state_root=root)


def test_active_revision_resolves_same_reforecast_trigger():
    base=baseline()
    rev=prepare_revision(revision_payload(base),baseline=base)
    rev["activated_at"]="2026-10-09T13:26:00+00:00"
    c=build_current_macro_context(
        baseline=base,as_of=AS_OF,event_states=[event()],
        reaction_snapshots=[reaction()],active_revision=rev)
    assert c["active_revision_id"]=="MR-M7-001"
    assert c["path_status"]=="REBASE"
    assert c["btc_base_path"]==["LOWER_RANGE"]
    assert c["reforecast_required"] is False
    assert c["rebase_reason"]=="REBASE_CATALYST_FAILURE"


def test_new_reaction_after_revision_requires_new_reforecast():
    base=baseline()
    rev=prepare_revision(revision_payload(base),baseline=base)
    rev["activated_at"]="2026-10-09T13:26:00+00:00"
    newer=reaction("MRS-M7-NEW","NEGATIVE_CATALYST_ABSORBED","2026-10-09T13:29:00+00:00")
    c=build_current_macro_context(
        baseline=base,as_of=AS_OF,event_states=[event()],
        reaction_snapshots=[newer],active_revision=rev)
    assert c["active_revision_id"]=="MR-M7-001"
    assert c["reforecast_required"] is True
    assert c["rebase_reason"]=="REBASE_CATALYST_ABSORPTION"


def test_state_root_resolves_active_pointer_to_revision_content(tmp_path: Path):
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    base=baseline(); seed_baseline(root,base)
    rev=prepare_revision(revision_payload(base),baseline=base)
    publish_revision(rev,state_root=root,activated_at=datetime(2026,10,9,13,26,tzinfo=UTC))
    c=build_current_macro_context_from_state_root(root,as_of=AS_OF)
    assert c["active_revision_id"]=="MR-M7-001"
    assert c["path_status"]=="REBASE"
    assert c["reforecast_required"] is False


def test_future_active_revision_is_not_backfilled():
    base=baseline()
    rev=prepare_revision(revision_payload(base),baseline=base)
    rev["activated_at"]="2026-10-09T14:00:00+00:00"
    c=build_current_macro_context(
        baseline=base,as_of=AS_OF,event_states=[event()],
        reaction_snapshots=[reaction()],active_revision=rev)
    assert c["active_revision_id"] is None
    assert c["reforecast_required"] is True
    assert "ACTIVE_REVISION_FUTURE_OR_INVALID" in c["degraded_sources"]
