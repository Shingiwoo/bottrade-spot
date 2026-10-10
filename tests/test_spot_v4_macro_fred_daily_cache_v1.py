from __future__ import annotations

from datetime import UTC, datetime, timedelta
from pathlib import Path
from copy import deepcopy
import hashlib
import json
import pytest

from screener_v33.spot_v4.macro_fred_daily_cache_v1 import (
    SCHEMA, DIRECTORY, FredDailyCacheError,
    prepare_fred_daily_cache_snapshot, write_fred_daily_cache_snapshot,
    audit_fred_daily_cache, run_fred_daily_refresh, load_fred_m9b_historical_records,
)
from screener_v33.spot_v4.macro_fred_daily_history_v1 import (
    assemble_fred_daily_macro_history, SERIES,
)

NOW=datetime(2026,10,8,7,0,tzinfo=UTC)

def packet():
    sources={}
    for sid,val in (
      ("DGS2","4.79"),("DGS10","5.27"),
      ("DTWEXBGS","121.3848"),("DCOILWTICO","96.24")
    ):
        when="2026-10-02" if sid=="DTWEXBGS" else "2026-10-06"
        sources[sid]={
          "realtime_start":"2026-10-08","realtime_end":"2026-10-08",
          "observations":[{"date":when,"value":val,"realtime_start":"2026-10-08",
                            "realtime_end":"2026-10-08"}],
        }
    return assemble_fred_daily_macro_history(
      sources,as_of=NOW,
      retrieved_at={sid:NOW-timedelta(seconds=5) for sid in SERIES},
    )

def root(tmp_path):
    return tmp_path/DIRECTORY


def test_snapshot_has_historical_series_and_no_reaction_authority():
    s=prepare_fred_daily_cache_snapshot(packet())
    assert s["status"]=="VALIDATED_DAILY_CACHE"
    assert set(s["m9b_historical_macro_series"])==set(SERIES)
    assert s["m9b_historical_macro_series"]["DTWEXBGS"]["data"]["dxy_proxy"] is False
    assert s["m9f_reaction_eligible"] is False
    assert s["weekly_source_packet_published"] is False
    assert s["decision_authority"]=="NONE"


def test_refresh_with_mock_public_api_writes_exactly_one_isolated_snapshot(tmp_path):
    target=root(tmp_path)
    calls=[]
    def mocked_fetcher(*,api_key,as_of):
        assert api_key=="a"*32
        calls.append(as_of)
        return packet()
    result=run_fred_daily_refresh(
        root=target,secret_path=tmp_path/"secret",
        now=NOW,fetcher=mocked_fetcher,
        read_secret=lambda _: "a"*32,
        enable_write=True,
    )
    assert result["status"]=="CACHE_UPDATED"
    assert result["series_count"]==4
    assert len(calls)==1
    assert audit_fred_daily_cache(root=target)["status"]=="CACHE_VALID"
    snapfiles=list(target.glob("snapshots/*/*.json"))
    assert len(snapfiles)==1
    raw=json.loads(snapfiles[0].read_text())
    assert raw["fred_daily"]["series"]["DGS2"]["value"]==4.79
    assert not list(tmp_path.rglob("macro_baseline_active.json"))
    assert not list(tmp_path.rglob("macro_revision_active.json"))


def test_repeated_identical_run_does_not_rewrite_archive_or_pointer(tmp_path):
    target=root(tmp_path)
    snap=prepare_fred_daily_cache_snapshot(packet())
    x=write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)
    y=write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)
    assert x["snapshot_status"]=="CREATED"
    assert y["snapshot_status"]=="IDENTICAL_ALREADY_EXISTS"
    assert y["latest_status"]=="IDENTICAL_ALREADY_EXISTS"
    assert x["snapshot_sha256"]==y["snapshot_sha256"]
    assert len(list(target.glob("snapshots/*/*.json")))==1


def test_immutable_cache_collision_fail_closed(tmp_path):
    target=root(tmp_path)
    snap=prepare_fred_daily_cache_snapshot(packet())
    write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)
    snapshot_path=next(target.glob("snapshots/*/*.json"))
    snapshot_path.write_text('{"changed":true}')
    assert audit_fred_daily_cache(root=target)["status"]=="CACHE_TAMPERED_OR_INCOMPLETE"
    with pytest.raises(FredDailyCacheError,match="IMMUTABLE_FRED_CACHE_COLLISION"):
        write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)


def test_missing_source_retains_last_valid_archive(tmp_path):
    target=root(tmp_path)
    snap=prepare_fred_daily_cache_snapshot(packet())
    a=write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)
    before=(target/"latest.json").read_bytes()
    invalid=packet()
    invalid["status"]="WAIT_SOURCE"
    def mocked(*,api_key,as_of):
        return invalid
    res=run_fred_daily_refresh(root=target,secret_path=tmp_path/"secret",
       now=NOW,fetcher=mocked,read_secret=lambda _: "a"*32,enable_write=True)
    assert res["status"]=="WAIT_SOURCE"
    assert (target/"latest.json").read_bytes()==before
    assert audit_fred_daily_cache(root=target)["snapshot_sha256"]==a["snapshot_sha256"]


def test_missing_key_does_not_create_cache_or_call_network(tmp_path):
    target=root(tmp_path)
    fetches=[]
    result=run_fred_daily_refresh(root=target,secret_path=tmp_path/"x",
       now=NOW,fetcher=lambda **kwargs: fetches.append(kwargs),
       read_secret=lambda _:None,enable_write=True)
    assert result["status"]=="WAIT_CREDENTIAL"
    assert result["network_call_count"]==0
    assert not fetches
    assert not target.exists()


def test_default_dry_run_never_fetches_or_writes(tmp_path):
    target=root(tmp_path)
    result=run_fred_daily_refresh(
       root=target,secret_path=tmp_path/"x",now=NOW,
       fetcher=lambda **kwargs: (_ for _ in ()).throw(RuntimeError("NETWORK_FORBIDDEN")),
       enable_write=False)
    assert result["status"]=="DRY_RUN_NO_FETCH_NO_WRITE"
    assert not target.exists()


def test_wrong_namespaced_root_never_mutates(tmp_path):
    snap=prepare_fred_daily_cache_snapshot(packet())
    other=tmp_path/"spot_v4_weekly_macro_context_v1"/DIRECTORY
    with pytest.raises(FredDailyCacheError,match="CANONICAL_MACRO_ROOT_FORBIDDEN"):
        write_fred_daily_cache_snapshot(snap,root=other,enable_cache_write=True)
    assert not list(tmp_path.rglob("*.json"))


def test_cache_opt_in_required(tmp_path):
    with pytest.raises(FredDailyCacheError,match="OPT_IN_REQUIRED"):
        write_fred_daily_cache_snapshot(
            prepare_fred_daily_cache_snapshot(packet()),
            root=root(tmp_path),enable_cache_write=False)


def test_cannot_publish_partial_packet_or_forged_dxy(tmp_path):
    missing=packet()
    missing["series"].pop("DGS2")
    with pytest.raises(FredDailyCacheError,match="EXACT_FOUR"):
        prepare_fred_daily_cache_snapshot(missing)
    bad=packet()
    bad["dxy_inferred_from_trade_weighted_index"]=True
    with pytest.raises(FredDailyCacheError,match="M9F_OR_DXY"):
        prepare_fred_daily_cache_snapshot(bad)
    assert not root(tmp_path).exists()


def test_timestamp_latest_cache_status_retains_original_fred_date(tmp_path):
    snap=prepare_fred_daily_cache_snapshot(packet())
    target=root(tmp_path)
    write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)
    data=json.loads((target/"latest.json").read_text())
    assert "observation_date" not in data
    full=json.loads(next(target.glob("snapshots/*/*.json")).read_text())
    assert full["fred_daily"]["series"]["DTWEXBGS"]["observation_date"]=="2026-10-02"
    assert full["fred_daily"]["series"]["DGS2"]["observation_date"]=="2026-10-06"


def test_manual_tampered_latest_pointer_does_not_escape_cache(tmp_path):
    target=root(tmp_path)
    snap=prepare_fred_daily_cache_snapshot(packet())
    write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)
    path=target/"latest.json"
    pointer=json.loads(path.read_text())
    pointer["snapshot_path"]="../../etc/shadow"
    path.write_text(json.dumps(pointer))
    assert audit_fred_daily_cache(root=target)["status"]=="CACHE_TAMPERED_OR_INCOMPLETE"



def test_m9b_can_read_current_fred_history_without_publishing_weekly_packet(tmp_path):
    target=root(tmp_path)
    snap=prepare_fred_daily_cache_snapshot(packet())
    write_fred_daily_cache_snapshot(snap,root=target,enable_cache_write=True)
    result=load_fred_m9b_historical_records(
        root=target,as_of=NOW+timedelta(hours=12),
    )
    assert result["status"]=="M9B_HISTORICAL_RECORDS_AVAILABLE"
    assert set(result["historical_macro_series"])==set(SERIES)
    assert result["historical_macro_series"]["DTWEXBGS"]["data"]["dxy_proxy"] is False
    assert result["baseline_mutation"] is False
    assert result["revision_mutation"] is False
    assert result["m9f_reaction_eligible"] is False


def test_m9b_loader_rejects_stale_or_future_cache(tmp_path):
    target=root(tmp_path)
    write_fred_daily_cache_snapshot(
        prepare_fred_daily_cache_snapshot(packet()),
        root=target,enable_cache_write=True)
    for at in (NOW-timedelta(seconds=1), NOW+timedelta(hours=49)):
        d=load_fred_m9b_historical_records(root=target,as_of=at)
        assert d["status"]=="WAIT_FRED_CACHE"
        assert d["historical_macro_series"]=={}


def test_m9b_loader_rejects_tampered_cache(tmp_path):
    target=root(tmp_path)
    write_fred_daily_cache_snapshot(prepare_fred_daily_cache_snapshot(packet()),
                                    root=target,enable_cache_write=True)
    next(target.glob("snapshots/*/*.json")).write_text("bad")
    d=load_fred_m9b_historical_records(root=target,as_of=NOW+timedelta(hours=1))
    assert d["status"]=="WAIT_FRED_CACHE"
    assert d["historical_macro_series"]=={}