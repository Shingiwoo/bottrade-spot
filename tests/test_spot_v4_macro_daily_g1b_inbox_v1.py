from datetime import datetime,UTC
from pathlib import Path
import json
import pytest
from spot_v4_web.macro_daily import INTERVALS
from spot_v4_web.macro_daily_g1b_inbox_v1 import read_packet,make_offline_fetch,consume,SourceError,STEPS_MS

NOW=datetime(2026,10,24,0,20,tzinfo=UTC)
END=1792799999999

def packet():
    series={}
    for tf,n in INTERVALS.items():
        step=STEPS_MS[tf]
        series[tf]=[[END+1-step*(n-j),"81416.09","82060.88","80513","81189.43",
                     "0",END+step*(j+1-n),"0",0,"0","0","0"] for j in range(n)]
    return {"provider":"BINANCE_FIRST_PARTY_PLUGIN","asset":"BTCUSDT",
            "cutoff_utc":"2026-10-24T00:00:00Z","close_ms":END,"series":series}

def stored(tmp_path,obj):
    p=tmp_path/"evidence.json";p.write_text(json.dumps(obj));return p

def test_closed_candle_no_network(tmp_path):
    obj,sha=read_packet(stored(tmp_path,packet()),now=NOW)
    assert len(sha)==64
    rows=make_offline_fetch(obj)("https://api.binance.com/api/v3/klines?symbol=BTCUSDT&interval=1d&endTime=1792799999999&limit=3")[1]
    assert rows[-1][4]=="81189.43"

def test_fail_closed_data(tmp_path):
    obj=packet();obj["series"]["1h"][-1][6]+=3600000
    with pytest.raises(SourceError):read_packet(stored(tmp_path,obj),now=NOW)
    obj=packet();obj["series"].pop("15m")
    with pytest.raises(SourceError):read_packet(stored(tmp_path,obj),now=NOW)
    obj=packet();obj["provider"]="INVALID"
    with pytest.raises(SourceError):read_packet(stored(tmp_path,obj),now=NOW)

def test_no_packet_wait_and_no_writes(tmp_path):
    assert consume(tmp_path,now=NOW)["status"]=="WAIT_APPROVED_SOURCE_PACKET"
    assert not list(tmp_path.rglob("daily_scenarios/*.json"))

def test_systemd_no_network():
    p=Path(__file__).resolve().parents[1]/"deploy/spot-v4-macro-daily-g1b-inbox-v1.service"
    s=p.read_text()
    assert "IPAddressDeny=any" in s
    assert "RestrictAddressFamilies=AF_UNIX" in s
