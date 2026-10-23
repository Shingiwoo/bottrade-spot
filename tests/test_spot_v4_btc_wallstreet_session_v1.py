"""Read-only Wall Street BTC time ordering, no causal claim / trading authority."""
from datetime import datetime, UTC, timedelta, time
from zoneinfo import ZoneInfo
from pathlib import Path
import json
import pytest

from spot_v4_web import btc_wallstreet_session_v1 as x
NOW=datetime(2026,10,23,14,10,tzinfo=UTC)
DAY=x.session_date(NOW)

def source(provider,symbol,params):
    if provider=="BINANCE":
        start=params["startTime"]
        out=[]
        for i in range(277):
            t=start+i*300000
            opening=85000-i*10
            out.append([t,str(opening),str(opening+20),str(opening-20),
                        str(opening-5),10,t+299999])
        return out
    stamp=datetime(2026,10,22,13,30,tzinfo=UTC)
    t=[int((stamp+timedelta(minutes=5*i)).timestamp()) for i in range(78)]
    price=7700 if symbol=="^GSPC" else 26000 if symbol=="^IXIC" else 101
    return {"chart":{"error":None,"result":[{
        "meta":{"symbol":symbol,"chartPreviousClose":price+100},
        "timestamp":t,"indicators":{"quote":[{
            "open":[price-2*i for i in range(78)],
            "close":[price-2*i-1 for i in range(78)]}]}}]}}

def test_session_date_complete_us_session_and_dst():
    assert x.session_date(datetime(2026,10,23,14,0,tzinfo=UTC)).isoformat()=="2026-10-22"
    assert x.session_date(datetime(2026,10,23,22,0,tzinfo=UTC)).isoformat()=="2026-10-23"
    assert x.session_date(datetime(2026,10,24,17,0,tzinfo=UTC)).isoformat()=="2026-10-23"
    assert datetime(2026,10,22,9,30,tzinfo=x.NY).astimezone(UTC).hour==13
    assert datetime(2026,11,2,9,30,tzinfo=x.NY).astimezone(UTC).hour==14

def test_model_exact_clock_btc_preopen_and_index_session():
    p=x._source_session(DAY,NOW,source)
    assert p["btc_04wib"]["time_utc"].startswith("2026-10-21T21:00:")
    assert p["btc_at_us_open"]["time_utc"].startswith("2026-10-22T13:30:")
    assert p["wallstreet_close_utc"].startswith("2026-10-22T20:00:")
    assert p["btc_weak_before_us_open"] is True
    assert p["index_session"]["sp500"]["previous_close"]==7800
    assert p["decision_authority"]==p["ready_effect"]==p["execution_effect"]=="NONE"
    assert len(p["sources"])==3

def test_btc_five_min_gaps_fail_closed():
    def gap(prov,sym,args):
        b=source(prov,sym,args)
        if prov=="BINANCE": b.pop(44)
        return b
    with pytest.raises(x.SessionError,match="GAP_IN_BTC_5M"):
        x._source_session(DAY,NOW,gap)

def test_equity_vendor_incomplete_cash_session_rejected():
    def partial(prov,sym,args):
        d=source(prov,sym,args)
        if sym=="^GSPC":
            d["chart"]["result"][0]["timestamp"]=d["chart"]["result"][0]["timestamp"][:20]
            for key in ("open","close"):
                d["chart"]["result"][0]["indicators"]["quote"][0][key]=d["chart"]["result"][0]["indicators"]["quote"][0][key][:20]
        return d
    with pytest.raises(x.SessionError,match="US_INDEX_CASH_SESSION_INCOMPLETE"):
        x._source_session(DAY,NOW,partial)

def test_macro_optional_fail_closed_only():
    def optional_missing(prov,sym,args):
        if sym in ("DX-Y.NYB","^TNX"):raise x.SessionError("OPTIONAL_UNAVAILABLE")
        return source(prov,sym,args)
    z=x._source_session(DAY,NOW,optional_missing)
    assert z["macro_at_open"]["dxy"]["status"]=="UNAVAILABLE"
    assert z["macro_at_open"]["us10y"]["status"]=="UNAVAILABLE"
    assert z["index_session"]["sp500"]["regular_session_change_pct"]<0

def test_persist_read_hash_and_stale(tmp_path):
    done=x.publish(tmp_path,now=NOW,fetch=source)
    assert done["status"]=="PUBLISHED"
    obj=x.read(tmp_path,now=NOW)
    assert obj["status"]=="AVAILABLE"
    assert obj["snapshot"]["us_session_date"]=="2026-10-22"
    assert obj["snapshot"]["execution_effect"]=="NONE"
    assert x.read(tmp_path,now=NOW+timedelta(hours=19))["status"]=="STALE"
    record=tmp_path/x.STATE_DIR/"evidence"/(next((tmp_path/x.STATE_DIR/"evidence").glob("*.json")).name)
    changed=json.loads(record.read_text())
    changed["btc_preopen_change_pct"]=-99
    record.write_text(json.dumps(changed))
    assert x.read(tmp_path,now=NOW)["status"]=="UNAVAILABLE"

def test_invalid_redirect_provider_fail_closed():
    with pytest.raises(x.SessionError,match="UNAPPROVED"):
        x._request("YAHOO","BTCUSDT",{})
    with pytest.raises(x.SessionError,match="UNAPPROVED"):
        x._request("OTHER","^GSPC",{})

def test_ui_macros_and_monitor_linkage():
    repo=Path(__file__).resolve().parents[1]/"spot_v4_web"/"static"
    macro=(repo/"macro.html").read_text()
    j=(repo/"macro.js").read_text()
    modal=(repo/"macro-summary-modal.js").read_text()
    index=(repo/"index.html").read_text()
    for name in ["macroUsStatus","macroUsBtcBefore","macroUsBtcLow","macroUsSpPct","macroUsNqPct","macroUsDxyOpen","macroUs10yOpen"]:
        assert f'id="{name}"' in macro
        assert f'"{name}"' in j
    assert j.count("renderWallStreet(data);")==1
    for name in ["macroSummaryUsBtcPre","macroSummaryUsSp","macroSummaryUsNq","macroSummaryUsBtcAfter"]:
        assert f'id="{name}"' in index
        assert f'"{name}"' in modal
    assert modal.count("renderWallStreet(data);")==2
