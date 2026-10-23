"""ETF-to-BTC research reaction: explicit timing and no lookahead."""
from datetime import UTC,datetime,timedelta
from pathlib import Path
import json
import pytest

from spot_v4_web import etf_btc_reaction_v1 as x

NOW=datetime(2026,10,23,9,0,tzinfo=UTC)
def flow():
    hist=[]
    dates=["2026-10-02","2026-10-05","2026-10-06","2026-10-07",
           "2026-10-08","2026-10-09","2026-10-12","2026-10-13",
           "2026-10-14","2026-10-15","2026-10-16","2026-10-19",
           "2026-10-20","2026-10-21","2026-10-22"]
    for i, day in enumerate(dates):
        hist.append({"date":day,
            "ibit_usdm":(665.2 if i==11 else 29.9 if i==12 else 235.0 if i==13 else -254.1 if i==14 else 13.0),
            "net_usdm":(526.7 if i==11 else 23.2 if i==12 else 524.8 if i==13 else -635.6 if i==14 else 15.0)})
    # Tests validate the source boundary; we don't pretend these are exchange trading-day rows.
    src={"as_of_trade_date":hist[-1]["date"],"content_hash":"a"*64,
         "ibit_net_usdm":hist[-1]["ibit_usdm"],"total_net_usdm":hist[-1]["net_usdm"],
         "history_15d":hist}
    return {"status":"AVAILABLE","snapshot":src}
def first():
    z=flow()["snapshot"]
    p=x._first_record(flow(),81700.0,NOW)
    return p

def sample_candles(base:datetime,days:int,now:datetime):
    rows=[]
    for j in range(days):
        t=base+timedelta(days=j)
        end=t+timedelta(days=1)-timedelta(milliseconds=1)
        if end>=now:continue
        rows.append({"start_ms":int(t.timestamp()*1000),"close_ms":int(end.timestamp()*1000),
             "open":82000.0,"high":83000.0,"low":81000.0,"close":82000.0+10*j})
    return rows

def test_pattern_flows_current_day_outflow_overrides_yesterday_inflow():
    assert x._flow_pattern([12,12,18,524.8,-635.6])=="OUTFLOW_BESAR_1_2D"
    assert x._flow_pattern([12,12,18,24,15])=="BERTAHAP_3_5D"
    assert x._flow_pattern([12,12,18,665.2,29.9])=="AGRESIF_1_2D"
    assert x._flow_pattern([1,-1])=="INSUFFICIENT_WINDOW"

def test_post_tracker_first_seen_pending_then_six_hour_closed():
    obs=first()
    before=x._prospective(obs,[],NOW+timedelta(hours=5))
    assert before["horizons"]["6h"]["status"]=="PENDING"
    assert all(r["return_pct"] is None for r in before["horizons"].values())
    anchor=NOW+timedelta(hours=6)
    candle={"close_ms":int((anchor+timedelta(minutes=15)).timestamp()*1000),
            "close":83000.0}
    after=x._prospective(obs,[candle],NOW+timedelta(hours=7))
    assert after["horizons"]["6h"]["status"]=="OBSERVED_CLOSED_1H"
    assert after["horizons"]["6h"]["return_pct"]==pytest.approx(1.591,abs=0.002)
    assert after["horizons"]["24h"]["status"]=="PENDING"
    assert after["publication_timestamp_verified"] is False
    assert "NO_BACKFILL" in after["method"]

def test_assemble_history_daily_is_descriptive_not_publication_timestamp():
    f=flow()
    f["snapshot"]["history_15d"][-1]["date"]="2026-10-22"
    daily=sample_candles(datetime(2026,10,1,tzinfo=UTC),23,NOW)
    built=x.assemble(f,first(),daily,[],NOW)
    assert built["schema"]==x.MODEL
    assert built["classification_latest"]["total"]=="OUTFLOW_BESAR_1_2D"
    assert built["source_dates_are_not_release_timestamps"] is True
    assert built["prospective"]["horizons"]["6h"]["status"]=="PENDING"
    assert built["decision_authority"]=="NONE"
    assert built["historical_descriptive"][-1]["status"]=="RETROSPECTIVE_DESCRIPTIVE_NOT_PUBLICATION_ANCHORED"

def test_source_revised_after_first_seen_rejected():
    f=flow();old=first()
    f["snapshot"]["content_hash"]="b"*64
    with pytest.raises(x.ReactionError,match="ETF_SNAPSHOT_REVISED"):
        x.assemble(f,old,[],[],NOW)

def test_bad_candles_and_unclosed_ignored():
    now=datetime(2026,10,23,9,tzinfo=UTC)
    start=int(datetime(2026,10,23,9,tzinfo=UTC).timestamp()*1000)
    row=[start,"82000","83000","81000","82500",1,start+3599999]
    assert x._klines([row],now=now,interval="1h")==[]
    bad=[start-3600000,"82000","81500","81000","82500",1,start-1]
    with pytest.raises(x.ReactionError,match="BAD_KLINE_OHLC"):
        x._klines([bad],now=now,interval="1h")

def test_read_reaction_unavailable_without_evidence(tmp_path):
    assert x.read_reaction(tmp_path,now=NOW)["status"]=="UNAVAILABLE"

def test_hash_integrity_and_future_timestamp_protection():
    obj=first()
    obj["first_observed_btc_usdt"]=1
    assert x._hash(obj)!=obj["content_hash"]
    with pytest.raises(x.ReactionError,match="FIRST_SEEN_TIME_INVALID"):
        x._prospective(x._first_record(flow(),82000,NOW+timedelta(days=1)),[],NOW)

def test_72h_price_high_and_low_retrospective_is_not_future_data():
    base=datetime(2026,10,18,tzinfo=UTC)
    daily=sample_candles(base,5,datetime(2026,10,23,1,tzinfo=UTC))
    hist=[{"date":"2026-10-19","ibit_usdm":665.2,"net_usdm":526.7}]
    out=x._descriptive(hist,daily,now=NOW)
    assert len(out)==1
    assert out[0]["btc_change_next"]["24h"] is not None
    assert out[0]["next_72h_high_pct"] is not None
    assert out[0]["status"].startswith("RETROSPECTIVE_")
