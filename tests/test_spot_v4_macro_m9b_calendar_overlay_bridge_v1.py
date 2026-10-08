from __future__ import annotations

from datetime import UTC,datetime,timedelta
from pathlib import Path
import importlib.util
import json
import sys
import pytest

from screener_v33.spot_v4.macro_m9b_calendar_overlay_bridge_v1 import (
    load_m9e_calendar_subset,project_m9e_calendar_overlay,M9BCalendarEvidenceError,
)
from screener_v33.spot_v4.macro_calendar_overlay_v1 import publish_overlay, _digest


def fixture():
    p=Path(__file__).parent/"test_spot_v4_macro_calendar_overlay_v1.py"
    spec=importlib.util.spec_from_file_location("m9b_overlay_fixture",p)
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m._build()


def root_fixture(tmp_path):
    baseline,revision,review,overlay=fixture()
    root=tmp_path/"state"
    (root/"baselines").mkdir(parents=True)
    (root/"revisions").mkdir()
    (root/"latest_baseline.json").write_text(json.dumps(baseline))
    (root/"latest_revision.json").write_text(json.dumps(revision))
    (root/"macro_baseline_active.json").write_text(json.dumps({
        "schema":"SPOT_V4_MACRO_BASELINE_ACTIVE_POINTER_V1",
        "baseline_id":baseline["baseline_id"],"content_hash":baseline["content_hash"],
        "baseline_path":str(root/"baselines"/"a.json"),
        "activated_at":"2026-10-04T14:01:00+00:00"
    }))
    (root/"macro_revision_active.json").write_text(json.dumps({
        "schema":"SPOT_V4_MACRO_REVISION_ACTIVE_POINTER_V1",
        "baseline_id":baseline["baseline_id"],"content_hash":revision["content_hash"],
        "revision_id":revision["revision_id"],"revision_path":str(root/"revisions"/"a.json"),
        "activated_at":"2026-10-09T13:10:00+00:00"
    }))
    publish_overlay(overlay,state_root=root,baseline=baseline,revision=revision)
    return root,baseline,revision,overlay


def _cli():
    path=Path(__file__).parents[1]/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
    spec=importlib.util.spec_from_file_location("m9b_calendar_subset_cli",path)
    m=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=m
    spec.loader.exec_module(m)
    return m


def test_active_official_overlay_projects_partial_subset(tmp_path):
    root,baseline,revision,overlay=root_fixture(tmp_path)
    at=datetime(2026,10,9,13,30,tzinfo=UTC)
    projected=load_m9e_calendar_subset(
        state_root=root,week_id=baseline["week_id"],as_of=at,
    )
    assert projected["status"]=="M9B_VERIFIED_SCHEDULE_SUBSET"
    assert projected["event_count"]==1
    assert projected["overlay_sha256"]==overlay["content_hash"]
    assert projected["weekly_inventory_verified"] is False
    item=projected["calendar_events"][0]
    assert item["verification_status"]=="PARTIAL"
    assert item["official_schedule_verification"]=="SCHEDULE_VERIFIED"
    assert item["consensus"] is None
    assert item["actual"] is None
    assert item["schedule_time_provenance"].startswith("OPERATOR_OVERLAY_")
    assert projected["network_call_count"]==0


def test_m9b_cli_calendar_overlay_only_preview_no_publish(tmp_path,monkeypatch,capsys):
    root,baseline,revision,overlay=root_fixture(tmp_path)
    app=_cli()
    before={p:str(p.stat().st_mtime_ns) for p in root.rglob("*.json")}
    monkeypatch.setattr(sys,"argv",[
        "m9b","--week-id",baseline["week_id"],
        "--generated-at","2026-10-09T13:30:00+00:00",
        "--calendar-overlay-root",str(root)
    ])
    assert app.main()==0
    item=json.loads(capsys.readouterr().out)
    assert item["status"]=="M9B_CALENDAR_SUBSET_PREVIEW_READY"
    assert item["calendar_overlay_event_count"]==1
    assert item["calendar_overlay_sha256"]==overlay["content_hash"]
    assert item["calendar_status"]=="PARTIAL"
    assert item["calendar_inventory_verified"] is False
    assert item["m9b_gate_status"]!="READY_FOR_REASONING"
    assert "CORE_CROSS_MARKET_UNAVAILABLE" in item["m9b_required_gap_reasons"]
    assert "BTC_CURRENT_STATE_UNAVAILABLE" in item["m9b_required_gap_reasons"]
    assert item["m9b_section_status"]["weekly_calendar"]=="PARTIAL"
    assert item["weekly_source_packet_published"] is False
    assert item["canonical_macro_pointer_mutation"] is False
    assert item["historical_sources"]=={}
    assert before=={p:str(p.stat().st_mtime_ns) for p in root.rglob("*.json")}


def test_approved_calendar_source_is_not_an_all_events_inventory(tmp_path,monkeypatch,capsys):
    root,baseline,revision,overlay=root_fixture(tmp_path)
    projected=load_m9e_calendar_subset(
        state_root=root,week_id=baseline["week_id"],
        as_of=datetime(2026,10,9,13,30,tzinfo=UTC),
    )
    from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet
    packet=build_weekly_source_packet(
        week_id=baseline["week_id"],generated_at="2026-10-09T13:30:00+00:00",
        calendar_events=projected["calendar_events"],
    )
    assert packet["weekly_calendar"]["status"]=="PARTIAL"
    assert packet["completeness"]["section_status"]["weekly_calendar"]=="PARTIAL"
    assert packet["completeness"]["gate_status"]!="READY_FOR_REASONING"
    assert packet["weekly_calendar"]["events"][0]["actual"] is None


def test_future_overlay_not_loaded(tmp_path):
    root,baseline,revision,overlay=root_fixture(tmp_path)
    data=load_m9e_calendar_subset(
        state_root=root,week_id=baseline["week_id"],
        as_of=datetime(2026,10,9,13,5,tzinfo=UTC))
    assert data["status"]=="WAIT_CALENDAR_OVERLAY"
    assert data["reason"]=="NO_CAUSAL_APPROVED_OVERLAY"


def test_stale_overlay_cannot_claim_fresh_calendar():
    _,baseline,revision,overlay=fixture()
    at=datetime(2026,10,20,13,30,tzinfo=UTC)
    result=project_m9e_calendar_overlay(overlay,week_id=baseline["week_id"],as_of=at)
    assert result["status"]=="WAIT_CALENDAR_OVERLAY"
    assert result["reason"]=="OPERATOR_APPROVAL_STALE_OR_FUTURE"


def test_overlay_mismatched_week_fails_closed():
    _,baseline,revision,overlay=fixture()
    with pytest.raises(M9BCalendarEvidenceError,match="VERIFIED_OVERLAY_REQUIRED"):
        project_m9e_calendar_overlay(overlay,week_id="2026-10-12/2026-10-18",
                                    as_of=datetime(2026,10,9,13,30,tzinfo=UTC))


def test_unverified_schedule_cannot_upgrade_calendar():
    _,baseline,revision,overlay=fixture()
    overlay["scheduled_events"][0]["verification_status"]="UNVERIFIED"
    overlay["content_hash"]=_digest(overlay)
    with pytest.raises(M9BCalendarEvidenceError,match="UNVERIFIED_SCHEDULE"):
        project_m9e_calendar_overlay(overlay,week_id=baseline["week_id"],
                                    as_of=datetime(2026,10,9,13,30,tzinfo=UTC))


def test_overlay_with_actual_blocked_even_if_other_fields_valid():
    _,baseline,revision,overlay=fixture()
    overlay["scheduled_events"][0]["actual"]=9999
    overlay["content_hash"]=_digest(overlay)
    with pytest.raises(M9BCalendarEvidenceError,match="ACTUAL_NOT_ALLOWED"):
        project_m9e_calendar_overlay(overlay,week_id=baseline["week_id"],
                                    as_of=datetime(2026,10,9,13,30,tzinfo=UTC))


@pytest.mark.parametrize("flag",["--publish","--output"])
def test_calendar_preview_cannot_publish(tmp_path,monkeypatch,capsys,flag):
    root,baseline,revision,overlay=root_fixture(tmp_path)
    app=_cli()
    args=["m9b","--week-id",baseline["week_id"],
          "--calendar-overlay-root",str(root),flag]
    if flag=="--output":args.append(str(tmp_path/"packet.json"))
    monkeypatch.setattr(sys,"argv",args)
    with pytest.raises(SystemExit) as caught:app.main()
    assert caught.value.code==2
    assert not (tmp_path/"packet.json").exists()


def test_calendar_input_and_overlay_are_mutually_exclusive(tmp_path,monkeypatch):
    app=_cli()
    monkeypatch.setattr(sys,"argv",[
        "m9b","--week-id","2026-10-05/2026-10-11",
        "--calendar-overlay-root",str(tmp_path),"--calendar",str(tmp_path/"c.json")
    ])
    with pytest.raises(SystemExit) as caught:app.main()
    assert caught.value.code==2


def test_tampered_overlay_pointer_does_not_pass(tmp_path):
    root,baseline,revision,overlay=root_fixture(tmp_path)
    p=root/"macro_calendar_overlay_active.json"
    item=json.loads(p.read_text())
    item["content_hash"]="0"*64
    p.write_text(json.dumps(item))
    with pytest.raises(M9BCalendarEvidenceError):
        load_m9e_calendar_subset(
            state_root=root,week_id=baseline["week_id"],
            as_of=datetime(2026,10,9,13,30,tzinfo=UTC))



def test_m9b_combined_fred_plus_approved_calendar_preview(tmp_path,monkeypatch,capsys):
    from screener_v33.spot_v4.macro_fred_daily_cache_v1 import (
        DIRECTORY,prepare_fred_daily_cache_snapshot,write_fred_daily_cache_snapshot,
    )
    import importlib.util
    root,baseline,revision,overlay=root_fixture(tmp_path)
    fixture_path=Path(__file__).parent/"test_spot_v4_macro_fred_daily_cache_v1.py"
    spec=importlib.util.spec_from_file_location("fred_calendar_combo_fixture",fixture_path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    fred_cache=tmp_path/DIRECTORY
    write_fred_daily_cache_snapshot(prepare_fred_daily_cache_snapshot(mod.packet()),
                                    root=fred_cache,enable_cache_write=True)
    script=_cli()
    before={p:str(p.stat().st_mtime_ns) for p in tmp_path.rglob("*.json")}
    monkeypatch.setattr(sys,"argv",[
        "m9b","--week-id",baseline["week_id"],
        "--generated-at","2026-10-09T13:30:00+00:00",
        "--fred-cache-root",str(fred_cache),
        "--calendar-overlay-root",str(root),
    ])
    assert script.main()==0
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="M9B_FRED_CALENDAR_PREVIEW_READY"
    assert result["calendar_overlay_sha256"]==overlay["content_hash"]
    assert result["calendar_overlay_event_count"]==1
    assert result["calendar_inventory_verified"] is False
    assert result["calendar_status"]=="PARTIAL"
    assert set(result["historical_sources"])=={"DGS2","DGS10","DTWEXBGS","DCOILWTICO"}
    assert len(result["fred_cache_sha256"])==64
    assert result["m9b_section_status"]["historical_macro_series"]=="COMPLETE"
    assert result["m9b_section_status"]["weekly_calendar"]=="PARTIAL"
    assert result["m9b_section_status"]["btc_current_state"]=="UNAVAILABLE"
    assert result["m9b_gate_status"]=="WAIT_SOURCE"
    assert "CORE_CROSS_MARKET_UNAVAILABLE" in result["m9b_required_gap_reasons"]
    assert "BTC_CURRENT_STATE_UNAVAILABLE" in result["m9b_required_gap_reasons"]
    assert "WEEKLY_CALENDAR_UNAVAILABLE" not in result["m9b_required_gap_reasons"]
    assert result["weekly_source_packet_published"] is False
    assert result["canonical_macro_pointer_mutation"] is False
    assert result["network_call_count"]==0
    assert before=={p:str(p.stat().st_mtime_ns) for p in tmp_path.rglob("*.json")}



def test_direct_overlay_tamper_hash_never_imports():
    _,baseline,revision,overlay=fixture()
    overlay["scheduled_events"][0]["event_name"]="Malicious changed event"
    with pytest.raises(M9BCalendarEvidenceError,match="OVERLAY_SHA256_INVALID"):
        project_m9e_calendar_overlay(overlay,week_id=baseline["week_id"],
                                    as_of=datetime(2026,10,9,13,30,tzinfo=UTC))


def test_nonofficial_calendar_url_never_becomes_verified():
    _,baseline,revision,overlay=fixture()
    overlay["scheduled_events"][0]["source_schedule"]="https://example.com/calendar"
    overlay["content_hash"]=_digest(overlay)
    with pytest.raises(M9BCalendarEvidenceError,match="NON_OFFICIAL_SCHEDULE_HOST"):
        project_m9e_calendar_overlay(overlay,week_id=baseline["week_id"],
                                    as_of=datetime(2026,10,9,13,30,tzinfo=UTC))


def test_utc_wib_schedule_mismatch_rejected():
    _,baseline,revision,overlay=fixture()
    overlay["scheduled_events"][0]["release_time_wib"]="2026-10-09T20:00:00+07:00"
    overlay["content_hash"]=_digest(overlay)
    with pytest.raises(M9BCalendarEvidenceError,match="UTC_WIB_INSTANT_MISMATCH"):
        project_m9e_calendar_overlay(overlay,week_id=baseline["week_id"],
                                    as_of=datetime(2026,10,9,13,30,tzinfo=UTC))