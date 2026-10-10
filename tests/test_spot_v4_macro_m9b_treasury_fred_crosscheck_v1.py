from __future__ import annotations
from datetime import UTC,datetime
from pathlib import Path
from copy import deepcopy
import importlib.util
import json
import sys
import pytest

from screener_v33.spot_v4.macro_m9b_treasury_fred_daily_crosscheck_v1 import (
    compare_treasury_with_fred,parse_treasury_daily_yield_xml,TreasuryDailyCrosscheckError,
)

NOW=datetime(2026,10,8,7,42,tzinfo=UTC)
REPO=Path(__file__).resolve().parents[1]
ATOM="http://www.w3.org/2005/Atom"
META="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
D="http://schemas.microsoft.com/ado/2007/08/dataservices"

def xml(*,date="2026-10-06",y2="4.79",y10="5.27",more="")->bytes:
    return (f'''<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="{ATOM}" xmlns:m="{META}" xmlns:d="{D}">
<entry><content type="application/xml"><m:properties>
<d:NEW_DATE>{date}T00:00:00</d:NEW_DATE>
<d:BC_2YEAR>{y2}</d:BC_2YEAR>
<d:BC_10YEAR>{y10}</d:BC_10YEAR>
</m:properties></content></entry>{more}</feed>''').encode()

def fred():
    path=REPO/"tests/test_spot_v4_macro_fred_daily_cache_v1.py"
    spec=importlib.util.spec_from_file_location("treasury_fred_mock_fixture",path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    from screener_v33.spot_v4.macro_fred_daily_history_v1 import to_weekly_historical_source_records
    return to_weekly_historical_source_records(module.packet())

def test_matching_daily_treasury_yields_yield_spread_but_not_live_m9b_gate():
    result=compare_treasury_with_fred(xml(),fred(),as_of=NOW)
    assert result["status"]=="DAILY_RATES_VALUES_MATCH_ORIGIN_UNVERIFIED"
    assert result["observation_date"]=="2026-10-06"
    assert result["fred_2s10s_spread_basis_points"]==48
    assert result["rates"]["DGS2"]["absolute_discrepancy_basis_points"]==0
    assert result["rates"]["DGS10"]["absolute_discrepancy_basis_points"]==0
    assert result["source_origin_verified"] is False
    assert result["m9b_core_cross_market_promotion"] is False
    assert result["dxy_status"]=="UNAVAILABLE"
    assert result["intraday_eligible"] is False
    assert result["m9f_reaction_eligible"] is False
    assert result["network_call_count"]==0

def test_official_atom_schema_parser_extracts_only_daily_date():
    data=parse_treasury_daily_yield_xml(xml(),as_of=NOW)
    assert data["latest_observation_date"]=="2026-10-06"
    assert data["observation_frequency"]=="DAILY"
    assert data["publication_time"]=="UNKNOWN_DATE_ONLY"
    assert data["fetch_origin_verified"] is False

def test_treasury_rate_disagreement_blocks_daily_crosscheck_not_promotes():
    res=compare_treasury_with_fred(xml(y10="6.15"),fred(),as_of=NOW)
    assert res["status"]=="WAIT_TREASURY_FRED_RATE_MISMATCH"
    assert not res["rates"]["DGS10"]["agreement_within_tolerance"]
    assert res["m9b_core_cross_market_promotion"] is False

def test_nonoverlapping_dates_never_assume_same_treasury_observation():
    res=compare_treasury_with_fred(xml(date="2026-10-07"),fred(),as_of=NOW)
    assert res["status"]=="WAIT_COMMON_OBSERVATION_DATE"
    assert res["dxy_status"]=="UNAVAILABLE"

@pytest.mark.parametrize("payload,reason",[
    (b"","XML_BYTES_EMPTY_OR_OVER_LIMIT"),
    (b"x"*2_000_001,"XML_BYTES_EMPTY_OR_OVER_LIMIT"),
    (b'<!DOCTYPE x [<!ENTITY y SYSTEM "file:///etc/passwd">]><feed/>',"XML_DTD_OR_ENTITIES_FORBIDDEN"),
    (b"<feed/>","NOT_TREASURY_ATOM_FEED"),
    (xml(date="2026-10-12"),"TREASURY_FUTURE_DAY_FORBIDDEN"),
    (xml(y10="NaN"),"RATE_OUT_OF_RANGE"),
    (xml(y2="999"),"RATE_OUT_OF_RANGE"),
    (xml(date="2026-09-25"),"TREASURY_DAILY_YIELD_STALE"),
])
def test_treasury_fails_closed(payload,reason):
    with pytest.raises(TreasuryDailyCrosscheckError,match=reason):
        parse_treasury_daily_yield_xml(payload,as_of=NOW)

def test_duplicate_date_with_conflicting_yield_rejected():
    extra=(f'''<entry><content type="application/xml"><m:properties>
<d:NEW_DATE>2026-10-06T00:00:00</d:NEW_DATE>
<d:BC_2YEAR>7.0</d:BC_2YEAR><d:BC_10YEAR>5.27</d:BC_10YEAR>
</m:properties></content></entry>''')
    with pytest.raises(TreasuryDailyCrosscheckError,match="TREASURY_DUPLICATED_DATE_CONFLICT"):
        parse_treasury_daily_yield_xml(xml(more=extra),as_of=NOW)

def test_fred_daily_identity_guard_blocks_intraday_quote_promotion():
    records=fred()
    records["DGS2"]["data"]["intraday_eligible"]=True
    with pytest.raises(TreasuryDailyCrosscheckError,match="FRED_DAILY_RATE_IDENTITY_REQUIRED"):
        compare_treasury_with_fred(xml(),records,as_of=NOW)

def test_cli_offline_treasury_plus_fred_yields_partial_rates_and_no_writes(tmp_path,monkeypatch,capsys):
    source=REPO/"tests/test_spot_v4_macro_fred_m9b_cli_bridge_v1.py"
    spec=importlib.util.spec_from_file_location("treasury_fred_cli_fixture",source)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    cache=mod._cache(tmp_path)
    xmlfile=tmp_path/"treasury.xml"
    xmlfile.write_bytes(xml())
    before={str(p):p.stat().st_mtime_ns for p in tmp_path.rglob("*") if p.is_file()}
    code,out,err=mod._run(monkeypatch,capsys,cache,more=("--treasury-yield-xml",str(xmlfile)))
    assert code==0,err
    assert out["treasury_fred_daily_crosscheck_status"]=="DAILY_RATES_VALUES_MATCH_ORIGIN_UNVERIFIED"
    assert out["treasury_fred_daily_crosscheck_date"]=="2026-10-06"
    assert out["treasury_fred_daily_spread_bp"]==48
    assert out["treasury_official_origin_verified"] is False
    assert out["dxy_true_index_status"]=="UNAVAILABLE"
    assert out["m9b_core_cross_market_status"]=="PARTIAL"
    assert out["m9b_gate_status"]!="READY_FOR_REASONING"
    assert out["weekly_source_packet_published"] is False
    assert out["canonical_macro_pointer_mutation"] is False
    assert out["network_call_count"]==0
    after={str(p):p.stat().st_mtime_ns for p in tmp_path.rglob("*") if p.is_file()}
    assert before==after

@pytest.mark.parametrize("flag",["--publish","--output"])
def test_treasury_xml_cannot_publish(tmp_path,monkeypatch,flag):
    source=REPO/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
    spec=importlib.util.spec_from_file_location("treasury_no_publish",source)
    app=importlib.util.module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
    argv=["m9b","--week-id","2026-10-05/2026-10-11",
          "--treasury-yield-xml",str(tmp_path/"a.xml"),
          "--fred-cache-root",str(tmp_path/"fred"),flag]
    if flag=="--output":argv.append(str(tmp_path/"out.json"))
    monkeypatch.setattr(sys,"argv",argv)
    with pytest.raises(SystemExit) as result:app.main()
    assert result.value.code==2
    assert not (tmp_path/"out.json").exists()

def test_treasury_xml_requires_fred_cache(tmp_path,monkeypatch):
    source=REPO/"scripts/spot_v4_macro_weekly_source_packet_v1.py"
    spec=importlib.util.spec_from_file_location("treasury_requires_fred",source)
    app=importlib.util.module_from_spec(spec);sys.modules[spec.name]=app;spec.loader.exec_module(app)
    monkeypatch.setattr(sys,"argv",["m9b","--week-id","2026-10-05/2026-10-11","--treasury-yield-xml",str(tmp_path/"data.xml")])
    with pytest.raises(SystemExit) as result:app.main()
    assert result.value.code==2