from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys

import pytest

from screener_v33.spot_v4.macro_fred_daily_cache_v1 import (
    DIRECTORY, prepare_fred_daily_cache_snapshot,
    write_fred_daily_cache_snapshot,
)
from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet

NOW=datetime(2026,10,8,7,42,tzinfo=UTC)
WEEK="2026-10-05/2026-10-11"
REPO=Path(__file__).resolve().parents[1]


def _sample():
    path=Path(__file__).parent/"test_spot_v4_macro_fred_daily_cache_v1.py"
    spec=importlib.util.spec_from_file_location("fred_m9b_source_fixture",path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.packet()


def _cache(tmp_path):
    root=tmp_path/DIRECTORY
    packet=_sample()
    snap=prepare_fred_daily_cache_snapshot(packet)
    write_fred_daily_cache_snapshot(snap,root=root,enable_cache_write=True)
    return root


def _cli():
    path=REPO/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
    spec=importlib.util.spec_from_file_location("fred_m9b_preview_cli",path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module


def _run(monkeypatch,capsys,root,more=()):
    script=_cli()
    monkeypatch.setattr(sys,"argv",[
        "m9b","--week-id",WEEK,"--generated-at",NOW.isoformat(),
        "--fred-cache-root",str(root),*more,
    ])
    code=script.main()
    captured=capsys.readouterr()
    return code,json.loads(captured.out) if captured.out else {},captured.err


def test_m9b_fred_cache_preview_four_series_provenance_no_publication(tmp_path,monkeypatch,capsys):
    root=_cache(tmp_path)
    before={p:str(p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}
    code,output,stderr=_run(monkeypatch,capsys,root)
    assert code==0,stderr
    assert output["status"]=="M9B_FRED_HISTORICAL_PREVIEW_READY"
    assert output["packet_schema"]=="SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1"
    assert output["fred_cache_sha256"]==json.loads((root/"latest.json").read_text())["snapshot_sha256"]
    assert set(output["historical_sources"])=={"DGS2","DGS10","DTWEXBGS","DCOILWTICO"}
    assert all(row["source_id"].startswith("FRED:") for row in output["historical_sources"].values())
    assert output["m9b_core_cross_market_status"]=="PARTIAL"
    assert output["fred_daily_curve_status"]=="FRED_DAILY_RATE_CURVE_CONTEXT_AVAILABLE"
    assert output["fred_daily_curve_observation_date"]=="2026-10-06"
    assert output["fred_daily_2s10s_spread_bp"]==48
    assert output["dxy_true_index_status"]=="UNAVAILABLE"
    assert all(row["change_5_obs_direction"]=="UNDETERMINED"
               for row in output["historical_sources"].values())
    assert all(row["change_5_obs"] is None
               for row in output["historical_sources"].values())
    assert output["m9b_gate_status"]!="READY_FOR_REASONING"
    assert output["weekly_source_packet_published"] is False
    assert output["canonical_macro_pointer_mutation"] is False
    assert output["network_call_count"]==0
    assert before=={p:str(p.stat().st_mtime_ns) for p in root.rglob("*") if p.is_file()}


@pytest.mark.parametrize("flag",["--publish","--output"])
def test_m9b_fred_preview_forbids_publish_or_file_output(tmp_path,monkeypatch,capsys,flag):
    root=_cache(tmp_path)
    script=_cli()
    argv=["m9b","--week-id",WEEK,"--fred-cache-root",str(root),flag]
    if flag=="--output":
        argv.append(str(tmp_path/"packet.json"))
    monkeypatch.setattr(sys,"argv",argv)
    with pytest.raises(SystemExit) as caught:
        script.main()
    assert caught.value.code==2
    assert not (tmp_path/"packet.json").exists()
    assert not list(tmp_path.rglob("latest_weekly_source_packet.json"))


def test_m9b_missing_cache_fails_closed_no_synthetic_historical(tmp_path,monkeypatch,capsys):
    root=tmp_path/DIRECTORY
    code,output,stderr=_run(monkeypatch,capsys,root)
    assert code==2
    assert output["status"]=="WAIT_FRED_CACHE"
    assert output["reason"]=="CACHE_POINTER_MISSING"
    assert output["network_call_count"]==0
    assert output["weekly_source_packet_published"] is False
    assert not root.exists()


def test_m9b_expired_cache_fails_closed(tmp_path,monkeypatch,capsys):
    root=_cache(tmp_path)
    script=_cli()
    monkeypatch.setattr(sys,"argv",[
      "m9b","--week-id",WEEK,"--generated-at",
      (NOW+timedelta(days=4)).isoformat(),"--fred-cache-root",str(root)
    ])
    code=script.main()
    out=json.loads(capsys.readouterr().out)
    assert code==2 and out["status"]=="WAIT_FRED_CACHE"
    assert out["reason"]=="FRED_CACHE_STALE_OR_FUTURE"


def test_m9b_fred_history_never_becomes_intraday_cross_market(tmp_path):
    root=_cache(tmp_path)
    from screener_v33.spot_v4.macro_fred_daily_cache_v1 import load_fred_m9b_historical_records
    data=load_fred_m9b_historical_records(root=root,as_of=NOW)
    assert data["status"]=="M9B_HISTORICAL_RECORDS_AVAILABLE"
    rows={}
    for sid,row in data["historical_macro_series"].items():
        rows[sid]={**row,"data":{
           **row["data"],"source_snapshot_sha256":data["source_snapshot_sha256"],
           "source_cache_as_of_utc":data["source_as_of_utc"]}}
    packet=build_weekly_source_packet(
        week_id=WEEK,generated_at=NOW.isoformat(),
        historical_macro_series=rows,
        cross_market={},
        weekend_events=None,
    )
    assert set(packet["historical_macro_series"])=={"DGS2","DGS10","DTWEXBGS","DCOILWTICO"}
    assert packet["historical_macro_series"]["DGS2"]["data"]["source_snapshot_sha256"]==data["source_snapshot_sha256"]
    assert packet["historical_macro_series"]["DTWEXBGS"]["data"]["dxy_proxy"] is False
    assert packet["rates_dxy_transmission"]["dxy"]["status"]=="UNAVAILABLE"
    assert packet["rates_dxy_transmission"]["us2y"]["status"]=="UNAVAILABLE"
    assert packet["completeness"]["gate_status"]!="READY_FOR_REASONING"


def test_normal_m9b_cli_with_no_fred_option_remains_same(tmp_path,monkeypatch,capsys):
    script=_cli()
    monkeypatch.setattr(sys,"argv",[
      "m9b","--week-id",WEEK,"--generated-at",NOW.isoformat(),
    ])
    assert script.main()==0
    packet=json.loads(capsys.readouterr().out)
    assert packet["schema"]=="SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1"
    assert packet["historical_macro_series"]=={}


def test_m9b_cli_historical_input_is_mutually_exclusive_with_fred(tmp_path,monkeypatch,capsys):
    root=_cache(tmp_path)
    script=_cli()
    monkeypatch.setattr(sys,"argv",["m9b","--week-id",WEEK,
       "--fred-cache-root",str(root),"--historical",str(tmp_path/"payload.json")])
    with pytest.raises(SystemExit) as err:
        script.main()
    assert err.value.code==2


def test_m9b_fred_real_observation_window_momentum_preview(tmp_path,monkeypatch,capsys):
    from datetime import date
    from screener_v33.spot_v4.macro_fred_daily_history_v1 import (
        assemble_fred_daily_macro_history,SERIES,
    )
    sources={}
    for sid in SERIES:
        start=date(2026,10,6)
        values=[
            {"date":(start-timedelta(days=i)).isoformat(),
             "value":str(4.5-0.01*i if sid.startswith("DGS") else 120-.5*i)}
            for i in range(25)
        ]
        sources[sid]={
            "realtime_start":"2026-10-08","realtime_end":"2026-10-08",
            "observations":values,
        }
    fred=assemble_fred_daily_macro_history(
        sources,as_of=NOW-timedelta(minutes=3),
        retrieved_at={sid:NOW-timedelta(minutes=3,seconds=2) for sid in SERIES},
    )
    assert fred["status"]=="DAILY_HISTORY_READY"
    root=tmp_path/DIRECTORY
    write_fred_daily_cache_snapshot(prepare_fred_daily_cache_snapshot(fred),
                                    root=root,enable_cache_write=True)
    code,out,err=_run(monkeypatch,capsys,root)
    assert code==0,err
    assert all(x["change_5_obs_direction"]=="RISING"
               for x in out["historical_sources"].values())
    assert out["historical_sources"]["DGS2"]["change_5_obs"]==pytest.approx(.05)
    assert out["historical_sources"]["DTWEXBGS"]["change_5_obs"]==pytest.approx(2.5)
    assert out["m9f_reaction_eligible"] is False
    assert out["m9b_gate_status"]!="READY_FOR_REASONING"