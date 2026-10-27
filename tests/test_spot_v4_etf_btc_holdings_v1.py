"""ETF BTC holdings: per-ticker date, crosscheck and fail-closed total."""
from datetime import UTC,datetime,timedelta
import json
from pathlib import Path

import pytest
from spot_v4_web import etf_btc_holdings_v1 as h

NOW=datetime(2026,10,23,14,0,tzinfo=UTC)

def src():
    return {"data":{
        "IBIT":{"ticker":"IBIT","dt":"2026-10-22","holdings":811138.2604,"change":-3124.3371,"error":False},
        "FBTC":{"ticker":"FBTC","dt":"2026-10-22","holdings":176281.14,"change":-2674.09,"error":False},
        "ARKB":{"ticker":"ARKB","dt":"2026-10-23","holdings":30795,"change":-1345,"error":False},
        "BITB":{"ticker":"BITB","dt":"2026-10-21","holdings":37084.6,"change":-336.35,"error":False},
        "BTCC":{"ticker":"BTCC","dt":"2026-10-22","holdings":18127,"change":2,"error":False}
    }}

def check():
    return {"data":[
        {"date":"2026-10-22","ticker":"IBIT","holdings":"811138.26040000"},
        {"date":"2026-10-23","ticker":"ARKB","holdings":"30795.000000"},
        {"date":"2026-10-22","ticker":"BITB","holdings":"37084.60281614"},
    ]}

def test_partial_cannot_fake_total_or_mix_dates():
    s=h.parse(src(),check(),now=NOW)
    assert s["total_holdings_btc"] is None
    assert s["total_status"]=="UNAVAILABLE_PARTIAL_OR_MIXED_DATE"
    assert s["coverage_count"]==4 and s["universe_count"]==12
    assert "BTCC" not in [r["ticker"] for r in s["rows"]]
    ibit=next(r for r in s["rows"] if r["ticker"]=="IBIT")
    assert ibit["crosscheck"]=="MATCHED" and ibit["holdings_btc"]==811138.2604
    bitb=next(r for r in s["rows"] if r["ticker"]=="BITB")
    assert bitb["crosscheck"]=="DIFFERENT_SOURCE_DATE"
    assert s["decision_authority"]=="NONE"

def test_complete_same_date_only_then_total_allowed():
    base={"data":{}}
    for sym in h.USA_TICKERS:
        base["data"][sym]={"ticker":sym,"dt":"2026-10-22","holdings":1000,"change":12,"error":False}
    s=h.parse(base,None,now=NOW)
    assert s["total_status"]=="COMPLETE_SAME_DATE"
    assert s["total_holdings_btc"]==12000
    base["data"]["MSBT"]["dt"]="2026-10-21"
    s=h.parse(base,None,now=NOW)
    assert s["total_holdings_btc"] is None

def test_invalid_error_future_and_nonfinite_fail_closed():
    b=src()
    b["data"]["IBIT"]["error"]=True
    b["data"]["ARKB"]["dt"]="2026-10-24"
    b["data"]["BITB"]["holdings"]=float("nan")
    x=h.parse(b,None,now=NOW)
    assert [row["ticker"] for row in x["rows"]]==["FBTC"]
    b["data"]["FBTC"]["holdings"]=-2
    with pytest.raises(h.HoldingsError,match="NO_VERIFIABLE"):h.parse(b,None,now=NOW)

def test_corrupt_crosscheck_row_does_not_pollute_total():
    b=src()
    c=check()
    c["data"][0]["holdings"]="1000"
    rows=h.parse(b,c,now=NOW)["rows"]
    ibit=next(r for r in rows if r["ticker"]=="IBIT")
    assert ibit["holdings_btc"] is None
    assert ibit["crosscheck"]=="CONFLICT"

def test_archive_pointer_hash_and_stale(tmp_path):
    def fake_fetch(url):
        return src() if url==h.PRIMARY_URL else check()
    result=h.publish(tmp_path,now=NOW,fetch=fake_fetch)
    assert result["status"]=="PUBLISHED"
    current=h.read(tmp_path,now=NOW+timedelta(minutes=10))
    assert current["status"]=="PARTIAL"
    assert current["snapshot"]["source_url"]==h.PRIMARY_URL
    assert current["snapshot"]["total_holdings_btc"] is None
    assert current["snapshot"]["execution_effect"]=="NONE"
    assert h.read(tmp_path,now=NOW+timedelta(hours=20))["status"]=="STALE"
    home=tmp_path/h.ROOT
    doc=home/"evidence"/(result["evidence_hash"]+".json")
    value=json.loads(doc.read_text())
    value["rows"][0]["holdings_btc"]=42
    doc.write_text(json.dumps(value))
    assert h.read(tmp_path,now=NOW+timedelta(minutes=30))["status"]=="UNAVAILABLE"

def test_primary_fetch_fails_does_not_publish(tmp_path):
    def fake_fetch(url):raise h.HoldingsError("SOURCE_DOWN")
    with pytest.raises(h.HoldingsError):
        h.publish(tmp_path,now=NOW,fetch=fake_fetch)
    assert h.read(tmp_path,now=NOW)["status"]=="UNAVAILABLE"

def test_crosscheck_optional_and_no_causality(tmp_path):
    def fake_fetch(url):
        if url==h.PRIMARY_URL:return src()
        raise h.HoldingsError("XOOMAR_DOWN")
    result=h.publish(tmp_path,now=NOW,fetch=fake_fetch)
    record=h.read(tmp_path,now=NOW)["snapshot"]
    assert result["coverage_count"]==4
    assert record["crosscheck_url"] is None
    assert record["total_holdings_btc"] is None
    assert "not" in record["limitations"][0].lower()
    assert record["decision_authority"]=="NONE"


def test_web_holdings_discloses_missing_issuers_without_zero_values():
    """Existing Web table must not hide unreported funds from a partial source."""
    import subprocess
    source=(Path(__file__).resolve().parents[1]/"spot_v4_web/static/macro.js").read_text()
    start=source.index("function renderEtfHoldings(data) {")
    end=source.index("function renderEtfReaction(data) {",start)
    func=source[start:end]
    harness=r"""
const assert=require("node:assert/strict");
const universe=["IBIT","FBTC","GBTC","BTC","BITB","ARKB",
                "BTCO","EZBC","BRRR","HODL","BTCW","MSBT"];
const values={};
const table={children:[],replaceChildren(){this.children=[];},appendChild(e){this.children.push(e);}};
const $=id=>id==="macroHoldingsRows"?table:null;
const fill=(key,val)=>values[key]=String(val);
const document={createElement:tag=>({tag,children:[],textContent:"",
  appendChild(e){this.children.push(e);}})};
const fmt=x=>String(x);
const dateWib=x=>String(x);
const snapshot={
  ticker_universe:universe,coverage_count:1,universe_count:12,
  total_status:"UNAVAILABLE_PARTIAL_OR_MIXED_DATE",total_holdings_btc:null,
  fetched_at_utc:"2026-10-27T13:50:00Z",
  date_range:{earliest:"2026-10-26",latest:"2026-10-26"},
  rows:[{ticker:"IBIT",date:"2026-10-26",holdings_btc:10,
    change_1d_btc:1,crosscheck:"MATCHED"}]};
renderEtfHoldings({etf_btc_holdings:{status:"PARTIAL",snapshot}});
assert.equal(table.children.length,12);
assert.equal(table.children[0].children[1].textContent,"10 BTC");
assert.equal(table.children[8].children[0].textContent,"BRRR");
assert.equal(table.children[8].children[1].textContent,"—");
assert.equal(table.children[8].children[4].textContent,"SOURCE_UNAVAILABLE");
assert.equal(values.macroHoldingsAll,"UNAVAILABLE");
assert.equal(values.macroHoldingsCoverage,"1/12 ETF AS");
snapshot.rows=universe.map(ticker=>({ticker,date:"2026-10-26",
  holdings_btc:100,change_1d_btc:0,crosscheck:"MATCHED"}));
snapshot.coverage_count=12;
snapshot.total_status="COMPLETE_SAME_DATE";
snapshot.total_holdings_btc=1200;
renderEtfHoldings({etf_btc_holdings:{status:"AVAILABLE",snapshot}});
assert.equal(table.children.length,12);
assert.equal(table.children.filter(row=>row.children[4].textContent==="SOURCE_UNAVAILABLE").length,0);
assert.equal(values.macroHoldingsAll,"1200 BTC");
"""
    subprocess.run(["node","-e",func+"\\n"+harness],check=True)
