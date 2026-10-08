from __future__ import annotations

from copy import deepcopy
from datetime import UTC,datetime,timedelta
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import hashlib
import json
import sys
import pytest

from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet

NOW=datetime(2026,10,8,8,30,30,tzinfo=UTC)
REPO=Path(__file__).resolve().parents[1]


def packet():
    p=REPO/"tests/test_spot_v4_weekly_macro_m9b_source_packet_v1.py"
    spec=spec_from_file_location("m9b_btc_sop_legacy_fixture",p)
    m=module_from_spec(spec);spec.loader.exec_module(m)
    obj=m.btc_packet(NOW.isoformat())
    obj["authority"]["read_only"]=True
    obj["source_errors"]=[]
    obj["flow_positioning"]["futures"]["available"]=True
    f=obj["flow_positioning"]["futures"]
    f["open_interest"]["status"]="COMPLETE"
    f["open_interest"]["history_72h"]=[
      {"timestamp":int((NOW-timedelta(minutes=49,hours=72-i)).timestamp()*1000),
       "open_interest":20+i/2,"open_interest_value":1000000+i*1000}
      for i in range(73)
    ]
    f["open_interest"]["current_open_interest_value"]=1072000
    f["open_interest"]["current_open_interest"]=56
    f["taker_long_short"]["status"]="COMPLETE"
    f["taker_long_short"]["timestamp"]=int((NOW-timedelta(minutes=40)).timestamp()*1000)
    f["funding"]["status"]="COMPLETE"
    f["volume_1h_quote"]=200
    label_to_minutes={"D1":210,"4H":88,"1H":20,"15M":9,"5M":2}
    label_to_secs={"D1":86400,"4H":14400,"1H":3600,"15M":900,"5M":300}
    timeframes={}
    for label,lag in label_to_minutes.items():
      opening=int((NOW-timedelta(minutes=lag)).timestamp()*1000)
      tf={
        "status":"COMPLETE","last_bar":{
          "open_time":opening,"close_time":opening+label_to_secs[label]*1000-1,
          "close":100000,"high":100150,"low":99900,
        }
      }
      timeframes[label]=tf
    obj["technical_smc"]["timeframes"]=timeframes
    obj["provenance"].pop("packet_sha256",None)
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
       obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str
    ).encode("utf-8")).hexdigest()
    return obj


def test_btc_strict_quality_retains_valid_price_separately_from_forming_flow():
    data=assess_m9b_btc_sop_quality(packet(),as_of=NOW)
    assert data["status"]=="BTC_EVIDENCE_PARTIAL"
    assert data["section_status"]["btc_current_state"]=="COMPLETE"
    assert data["section_status"]["btc_technical_geometry"]=="PARTIAL"
    assert data["section_status"]["btc_spot_futures_flow"]=="PARTIAL"
    assert "UNCONFIRMED_FORMING_TF_CANDLES" in " ".join(data["blockers"])
    assert data["btc_price_kind"]=="LAST_OBSERVED_FORMING_1H_CANDLE_CLOSE_NOT_LAST_TRADE"
    assert data["price_last_trade_verified"] is False
    assert data["technical_closed_candle_confirmation_verified"] is False
    assert data["m9f_reaction_eligible"] is False


def test_empty_no_btc_source_fails_closed():
    d=assess_m9b_btc_sop_quality(None,as_of=NOW)
    assert d["status"]=="WAIT_BTC_SOURCE"
    assert set(d["section_status"].values())=={"UNAVAILABLE"}


def test_forged_source_hash_never_passes():
    obj=packet()
    obj["candidate_stage_inputs"]["current_price"]=100999
    d=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    assert d["status"]=="WAIT_BTC_SOURCE"
    assert "SOP_PACKET_HASH_MISMATCH" in d["blockers"]


def test_future_and_stale_packet_capture_rejected():
    for when in (NOW+timedelta(seconds=30),NOW-timedelta(minutes=16)):
        obj=packet()
        obj["generated_at"]=when.isoformat()
        obj["provenance"].pop("packet_sha256")
        obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
            obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,
            default=str).encode("utf-8")).hexdigest()
        d=assess_m9b_btc_sop_quality(obj,as_of=NOW)
        assert "SOP_CAPTURE_STALE_OR_FUTURE" in d["blockers"]


def test_oi_stale_keeps_spot_state_but_marks_flow_partial():
    obj=packet()
    obj["flow_positioning"]["futures"]["open_interest"]["history_72h"][-1]["timestamp"]=int((NOW-timedelta(hours=7)).timestamp()*1000)
    obj["provenance"].pop("packet_sha256")
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
         obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,
         default=str).encode("utf-8")).hexdigest()
    d=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    assert d["section_status"]["btc_current_state"]=="COMPLETE"
    assert d["section_status"]["btc_spot_futures_flow"]=="PARTIAL"
    assert "OI_EXCHANGE_TIMESTAMP_STALE_OR_MISSING" in str(d["blockers"])


def test_futures_missing_does_not_upgrade_flow():
    obj=packet()
    obj["flow_positioning"]["futures"]["available"]=False
    obj["flow_positioning"]["futures"]["open_interest"]={"status":"UNAVAILABLE"}
    obj["provenance"].pop("packet_sha256")
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
         obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,
         default=str).encode("utf-8")).hexdigest()
    d=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    assert d["section_status"]["btc_current_state"]=="COMPLETE"
    assert d["section_status"]["btc_spot_futures_flow"]=="PARTIAL"
    assert "FUTURES_UNAVAILABLE" in str(d["blockers"])


def test_m9b_quality_changes_section_status_not_legacy_default():
    obj=packet()
    quality=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    kw={"week_id":"2026-10-05/2026-10-11",
        "generated_at":NOW.isoformat(),"btc_sop_packet":obj}
    with_gate=build_weekly_source_packet(**kw,btc_source_quality=quality)
    without_gate=build_weekly_source_packet(**kw)
    assert with_gate["completeness"]["section_status"]["btc_current_state"]=="COMPLETE"
    assert with_gate["completeness"]["section_status"]["btc_technical_geometry"]=="PARTIAL"
    assert with_gate["completeness"]["section_status"]["btc_spot_futures_flow"]=="PARTIAL"
    assert without_gate["completeness"]["section_status"]["btc_technical_geometry"]=="COMPLETE"
    assert with_gate["btc_technical_geometry"]["status"]=="PARTIAL"
    assert with_gate["btc_spot_futures_flow"]["status"]=="PARTIAL"
    assert with_gate["completeness"]["gate_status"]=="WAIT_SOURCE"


def test_m9b_quality_cannot_use_another_packet_hash():
    obj=packet()
    quality=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    quality["source_packet_sha256"]="0"*64
    with pytest.raises(Exception,match="SCHEMA_OR_SOURCE_HASH_INVALID"):
        build_weekly_source_packet(
          week_id="2026-10-05/2026-10-11",
          generated_at=NOW.isoformat(),btc_sop_packet=obj,btc_source_quality=quality)


def test_btc_quality_cli_dryrun_has_no_file_mutation(tmp_path,monkeypatch,capsys):
    from importlib.util import spec_from_file_location,module_from_spec
    path=REPO/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
    spec=spec_from_file_location("m9b_btc_quality_cli",path)
    app=module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
    raw=tmp_path/"sop-btc.json"
    raw.write_text(json.dumps(packet()))
    monkeypatch.setattr(sys,"argv",[
      "macro-m9b","--week-id","2026-10-05/2026-10-11",
      "--btc-packet",str(raw),"--btc-quality-preview",
      "--generated-at",NOW.isoformat(),
    ])
    assert app.main()==0
    out=json.loads(capsys.readouterr().out)
    assert out["status"]=="M9B_BTC_QUALITY_PREVIEW_READY"
    assert out["m9b_section_status"]["btc_current_state"]=="COMPLETE"
    assert out["m9b_section_status"]["btc_technical_geometry"]=="PARTIAL"
    assert out["m9b_section_status"]["btc_spot_futures_flow"]=="PARTIAL"
    assert out["btc_last_trade_verified"] is False
    assert out["network_call_count"]==0
    assert out["weekly_source_packet_published"] is False
    assert len(list(tmp_path.iterdir()))==1


@pytest.mark.parametrize("flag",["--publish","--output"])
def test_quality_cli_never_allows_publish(tmp_path,monkeypatch,flag):
    path=REPO/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
    spec=spec_from_file_location("m9b_btc_quality_prohibit_cli",path)
    app=module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
    args=["m9b","--week-id","2026-10-05/2026-10-11",
          "--btc-quality-preview",flag]
    if flag=="--output":args.append(str(tmp_path/"output.json"))
    monkeypatch.setattr(sys,"argv",args)
    with pytest.raises(SystemExit) as err:app.main()
    assert err.value.code==2
    assert not (tmp_path/"output.json").exists()



def test_quality_section_forgery_is_recomputed_and_rejected():
    obj=packet()
    quality=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    quality["section_status"]["btc_technical_geometry"]="COMPLETE"
    with pytest.raises(Exception,match="SCHEMA_OR_SOURCE_HASH_INVALID"):
        build_weekly_source_packet(
            week_id="2026-10-05/2026-10-11",
            generated_at=NOW.isoformat(),
            btc_sop_packet=obj,btc_source_quality=quality,
        )


def test_rejected_packet_never_displays_corrupt_price_as_available():
    obj=packet()
    quality=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    obj["candidate_stage_inputs"]["current_price"]=999999999.0
    quality=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    p=build_weekly_source_packet(
        week_id="2026-10-05/2026-10-11",generated_at=NOW.isoformat(),
        btc_sop_packet=obj,btc_source_quality=quality,
    )
    assert quality["status"]=="WAIT_BTC_SOURCE"
    assert p["current_btc_state"]["status"]=="UNAVAILABLE"
    assert p["current_btc_state"]["btc"]["price"] is None
    assert p["btc_technical_geometry"]["status"]=="UNAVAILABLE"
    assert p["btc_spot_futures_flow"]["status"]=="UNAVAILABLE"
    assert "BTC_CURRENT_STATE_UNAVAILABLE" in p["completeness"]["required_gap_reasons"]



def test_short_oi_window_never_claims_24h_history():
    obj=packet()
    f=obj["flow_positioning"]["futures"]["open_interest"]
    f["history_72h"]=f["history_72h"][-2:]
    obj["provenance"].pop("packet_sha256")
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
        obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str
    ).encode("utf-8")).hexdigest()
    report=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    assert "OI_HISTORICAL_24H_WINDOW_INCOMPLETE" in str(report["blockers"])
    assert report["section_status"]["btc_spot_futures_flow"]=="PARTIAL"


def test_zero_funding_rate_is_valid_but_exchange_clock_unverified():
    obj=packet()
    obj["flow_positioning"]["futures"]["funding"]["last_funding_rate_pct"]=0.0
    obj["provenance"].pop("packet_sha256")
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
        obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str
    ).encode("utf-8")).hexdigest()
    report=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    assert "FUNDING_UNAVAILABLE" not in str(report["blockers"])
    assert "FUNDING_PREMIUM_SNAPSHOT_TIME_MISSING_OR_STALE" in str(report["blockers"])
    assert report["section_status"]["btc_spot_futures_flow"]=="PARTIAL"


def test_btc_quality_requires_exchange_open_time_not_capture_only():
    obj=packet()
    obj["technical_smc"]["timeframes"]["5M"]["last_bar"]["open_time"]=int((NOW-timedelta(minutes=45)).timestamp()*1000)
    obj["provenance"].pop("packet_sha256")
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
        obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str
    ).encode("utf-8")).hexdigest()
    report=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    assert "BTC_PRICE_CANDLE_STALE_OR_FUTURE_5M" in str(report["blockers"])
    assert report["section_status"]["btc_current_state"]=="PARTIAL"


def test_network_counts_from_live_collector_not_claimed_zero():
    script=(REPO/"scripts/spot_v4_macro_weekly_source_packet_v1.py").read_text()
    assert '"network_call_count":None if args.collect_btc else (' in script
    assert 'census_fed_audit["network_call_count"]' in script
    assert '"network_call_count_unmetered":bool(args.collect_btc)' in script


def test_native_funding_snapshot_clock_is_admitted_but_settlement_not_inferred():
    obj=packet()
    f=obj["flow_positioning"]["futures"]["funding"]
    f.update({
      "premium_snapshot_exchange_time_ms":int((NOW-timedelta(seconds=10)).timestamp()*1000),
      "premium_snapshot_time_source":"BINANCE_USDM_PREMIUM_INDEX.time",
      "last_funding_settlement_time_ms":None,
      "last_funding_settlement_observed":False,
    })
    obj["provenance"].pop("packet_sha256")
    obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
      obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str
    ).encode()).hexdigest()
    rep=assess_m9b_btc_sop_quality(obj,as_of=NOW)
    assert "FUNDING_PREMIUM_SNAPSHOT_TIME_MISSING_OR_STALE" not in str(rep["blockers"])
    assert rep["exchange_source_times"]["futures_premium_snapshot"]
    assert rep["section_status"]["btc_spot_futures_flow"]=="PARTIAL"


def test_old_or_future_funding_clock_fails_closed():
    for seconds in (-500,5):
        obj=packet()
        f=obj["flow_positioning"]["futures"]["funding"]
        f.update({
          "premium_snapshot_exchange_time_ms":int((NOW+timedelta(seconds=seconds)).timestamp()*1000),
          "premium_snapshot_time_source":"BINANCE_USDM_PREMIUM_INDEX.time",
          "last_funding_settlement_observed":False,
        })
        obj["provenance"].pop("packet_sha256")
        obj["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(
          obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str
        ).encode()).hexdigest()
        rep=assess_m9b_btc_sop_quality(obj,as_of=NOW)
        assert "FUNDING_PREMIUM_SNAPSHOT_TIME_MISSING_OR_STALE" in str(rep["blockers"])