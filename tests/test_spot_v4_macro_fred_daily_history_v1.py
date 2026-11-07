from __future__ import annotations

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo
from copy import deepcopy
import pytest
from screener_v33.spot_v4.macro_fred_daily_history_v1 import (
    SCHEMA, SERIES, FredDailySourceError,
    fred_request_parameters, normalize_fred_observations,
    assemble_fred_daily_macro_history, to_weekly_historical_source_records,
    fetch_fred_public_daily,
)

AS_OF=datetime(2026,10,8,7,0,tzinfo=UTC)
GET=AS_OF-timedelta(seconds=10)
VINTAGE="2026-10-08"

def response(sid, value="4.1",day="2026-10-06"):
    vals={"DGS2":"4.5","DGS10":"4.1","DTWEXBGS":"121.6","DCOILWTICO":"79.9"}
    return {"realtime_start":VINTAGE,"realtime_end":VINTAGE,"observations":[
        {"date":day,"value":vals[sid] if value=="4.1" else value,
         "realtime_start":VINTAGE,"realtime_end":VINTAGE},
        {"date":"2026-10-05","value":".","realtime_start":VINTAGE,"realtime_end":VINTAGE},
    ]}

def all_rows():
    return {sid:response(sid) for sid in SERIES}

def fetched():
    return {sid:GET for sid in SERIES}

def build():
    return assemble_fred_daily_macro_history(all_rows(),as_of=AS_OF,retrieved_at=fetched())


def test_four_fred_daily_series_valid_with_original_observation_dates():
    item=build()
    assert item["status"]=="DAILY_HISTORY_READY",item["missing_or_invalid"]
    assert item["source_count"]==4
    for sid,series in item["series"].items():
        assert series["status"]=="DAILY_AVAILABLE"
        assert series["observation_date"]=="2026-10-06"
        assert series["publication_time"]=="UNKNOWN_DATE_ONLY"
        assert series["intraday_eligible"] is False
        assert series["m9f_reaction_eligible"] is False
        assert series["missing_value_rows"]==1
        assert series["reference"]=="https://fred.stlouisfed.org/series/"+sid
    assert item["decision_authority"]=="NONE"
    assert item["m9f_reaction_eligible"] is False


def test_fred_vintage_uses_st_louis_day_not_utc_or_early_new_york_day():
    now=datetime(2026,10,8,1,15,tzinfo=UTC)
    params=fred_request_parameters("DGS2",vintage_day=now.astimezone(ZoneInfo("America/Chicago")).date())
    assert params["realtime_start"]=="2026-10-07"
    assert params["realtime_end"]=="2026-10-07"
    assert params["sort_order"]=="desc"
    assert "api_key" not in params


@pytest.mark.parametrize("as_of,expected_vintage", [
    (datetime(2026,11,7,5,18,tzinfo=UTC), "2026-11-06"),  # NY 00:18, St. Louis 23:18 CST.
    (datetime(2026,11,7,6,18,tzinfo=UTC), "2026-11-07"),  # St. Louis has passed midnight.
    (datetime(2026,7,1,4,18,tzinfo=UTC), "2026-06-30"), # NY 00:18, St. Louis 23:18 CDT.
])
def test_source_local_vintage_request_and_normalizer_agree_at_midnight(as_of,expected_vintage):
    observed=[]
    def requester(url,params,timeout):
        assert url=="https://api.stlouisfed.org/fred/series/observations"
        assert params["realtime_start"]==params["realtime_end"]==expected_vintage
        observed.append(params["series_id"])
        # The source vintage, not the untrusted timestamp, controls the allowed observation day.
        return {
            "realtime_start":expected_vintage, "realtime_end":expected_vintage,
            "observations":[{"date":expected_vintage,"value":{
                "DGS2":"4.1","DGS10":"4.2","DTWEXBGS":"120.5","DCOILWTICO":"78.2"
            }[params["series_id"]],
            "realtime_start":expected_vintage,"realtime_end":expected_vintage}],
        }
    result=fetch_fred_public_daily(api_key="a"*32,as_of=as_of,request_fn=requester)
    assert result["status"]=="DAILY_HISTORY_READY",result["missing_or_invalid"]
    assert set(observed)==set(SERIES)
    for sid,row in result["series"].items():
        assert row["vintage_as_of_date"]==expected_vintage
        assert row["observation_date"]==expected_vintage
        assert row["decision_authority"]=="NONE"
        assert row["m9f_reaction_eligible"] is False


def test_early_new_york_midnight_future_vintage_response_fails_closed():
    as_of=datetime(2026,11,7,5,18,tzinfo=UTC)
    def requester(_url,params,_timeout):
        assert params["realtime_start"]=="2026-11-06"
        return {"realtime_start":"2026-11-07", "realtime_end":"2026-11-07",
                "observations":[{"date":"2026-11-06","value":"4.0"}]}
    result=fetch_fred_public_daily(api_key="a"*32,as_of=as_of,request_fn=requester)
    assert result["status"]=="WAIT_SOURCE"
    assert len(result["missing_or_invalid"])==4
    assert all(x.endswith(":FRED_RESPONSE_VINTAGE_MISMATCH")
               for x in result["missing_or_invalid"])


def test_weekly_macro_history_projection_does_not_invent_dxy():
    records=to_weekly_historical_source_records(build())
    assert set(records)==set(SERIES)
    assert records["DTWEXBGS"]["data"]["dxy_proxy"] is False
    assert records["DGS2"]["data"]["intraday_eligible"] is False
    assert records["DGS10"]["source_type"]=="FEDERAL_RESERVE"
    assert records["DCOILWTICO"]["data"]["latest_observation_date"]=="2026-10-06"
    assert "dxy" not in records and "us2y" not in records


def test_m9b_weekly_packet_accepts_daily_history_without_cross_market_promotion():
    import importlib.util
    from pathlib import Path
    import screener_v33.spot_v4.macro_weekly_source_packet_v1 as source
    path=Path(__file__).parent/"test_spot_v4_weekly_macro_m9b_source_packet_v1.py"
    spec=importlib.util.spec_from_file_location("m9b_fred_fixture",path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    opts=mod.complete_kwargs()
    # M9B generated_at must not predate the FRED fetch timestamp.
    opts["generated_at"]=AS_OF.isoformat()
    opts["historical_macro_series"]=to_weekly_historical_source_records(build())
    # No FRED record replaces real-time cross market.
    opts["cross_market"]={}
    packet=source.build_weekly_source_packet(**opts)
    assert set(packet["historical_macro_series"])==set(SERIES)
    assert packet["rates_dxy_transmission"]["us2y"]["status"]=="UNAVAILABLE"
    assert packet["rates_dxy_transmission"]["dxy"]["status"]=="UNAVAILABLE"
    assert packet["completeness"]["gate_status"]!="READY_FOR_REASONING"


def test_fred_missing_api_key_never_calls_network():
    calls=[]
    def requester(url,params,timeout):
        calls.append(params)
        return {}
    for key in (None,"","BAD","abc\n"):
        result=fetch_fred_public_daily(api_key=key,as_of=AS_OF,request_fn=requester)
        assert result["status"]=="WAIT_CREDENTIAL"
        assert result["network_call_count"]==0
    assert calls==[]


def test_mocked_fetch_url_and_vintage_never_surfaces_key_in_packet():
    key="a"*32
    requests=[]
    def requester(url,params,timeout):
        requests.append(dict(params))
        assert url=="https://api.stlouisfed.org/fred/series/observations"
        assert params["api_key"]==key
        return response(params["series_id"])
    item=fetch_fred_public_daily(api_key=key,as_of=AS_OF,request_fn=requester)
    assert item["status"]=="DAILY_HISTORY_READY"
    assert item["network_call_count"]==4
    assert {x["series_id"] for x in requests}==set(SERIES)
    assert key not in str(item)


def test_fred_http_error_credential_redacted():
    key="b"*32
    def requester(url,params,timeout):
        raise RuntimeError("Bad request https://example.test/?api_key="+params["api_key"])
    item=fetch_fred_public_daily(api_key=key,as_of=AS_OF,request_fn=requester)
    assert item["status"]=="WAIT_SOURCE"
    assert key not in str(item)
    assert len(item["missing_or_invalid"])==4


@pytest.mark.parametrize("value",[".","",None])
def test_missing_fred_value_never_synthesized(value):
    result=normalize_fred_observations("DGS2",{
        "realtime_start":VINTAGE,"realtime_end":VINTAGE,
        "observations":[{"date":"2026-10-07","value":value}]},
        as_of=AS_OF,retrieved_at=GET,
    )
    assert result["status"]=="WAIT_SOURCE"
    assert result["value"] is None


@pytest.mark.parametrize("bad",["NaN","Infinity","-999","99999","not-number"])
def test_unrealistic_numeric_response_rejected(bad):
    with pytest.raises(FredDailySourceError):
        normalize_fred_observations("DGS2",response("DGS2",value=bad),
                                    as_of=AS_OF,retrieved_at=GET)


def test_future_observation_and_vintage_mismatch_rejected():
    with pytest.raises(FredDailySourceError,match="FUTURE_OBSERVATION"):
        normalize_fred_observations("DGS2",response("DGS2",day="2026-10-10"),
                                    as_of=AS_OF,retrieved_at=GET)
    bad=response("DGS2");bad["realtime_start"]="2026-10-07"
    with pytest.raises(FredDailySourceError,match="VINTAGE_MISMATCH"):
        normalize_fred_observations("DGS2",bad,as_of=AS_OF,retrieved_at=GET)


def test_stale_daily_record_marked_stale_not_intraday():
    record=normalize_fred_observations("DGS10",response("DGS10",day="2026-09-01"),
                                        as_of=AS_OF,retrieved_at=GET)
    assert record["status"]=="STALE"
    assert record["intraday_eligible"] is False


def test_future_fetch_and_missing_timezone_rejected():
    with pytest.raises(FredDailySourceError,match="RETRIEVAL_NOT_CAUSAL"):
        normalize_fred_observations("DGS2",response("DGS2"),
                                    as_of=AS_OF,retrieved_at=AS_OF+timedelta(seconds=1))
    with pytest.raises(FredDailySourceError,match="TIMEZONE_REQUIRED"):
        normalize_fred_observations("DGS2",response("DGS2"),
                                    as_of=datetime(2026,10,8,7),retrieved_at=GET)



def test_probe_default_has_no_network(monkeypatch,capsys):
    import importlib.util,sys,json
    from pathlib import Path
    p=Path(__file__).parents[1]/"scripts/spot_v4_macro_fred_daily_probe_v1.py"
    spec=importlib.util.spec_from_file_location("fred_probe_default",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    monkeypatch.setattr(sys,"argv",["fred_probe"])
    assert mod.main()==0
    result=json.loads(capsys.readouterr().out)
    assert result["status"]=="NETWORK_DISABLED"
    assert result["network_call_count"]==0


def test_probe_credential_permissions_and_symlink_rejected(tmp_path):
    import importlib.util
    from pathlib import Path
    p=Path(__file__).parents[1]/"scripts/spot_v4_macro_fred_daily_probe_v1.py"
    spec=importlib.util.spec_from_file_location("fred_probe_perms",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    secret=tmp_path/"fred_api_key"
    secret.write_text("a"*32)
    secret.chmod(0o644)
    assert mod.read_secret_file(secret) is None
    secret.chmod(0o600)
    assert mod.read_secret_file(secret)=="a"*32
    alias=tmp_path/"fred_link"
    alias.symlink_to(secret)
    assert mod.read_secret_file(alias) is None


def test_probe_redacts_api_secret_from_live_output(tmp_path,monkeypatch,capsys):
    import importlib.util,sys,json
    from pathlib import Path
    p=Path(__file__).parents[1]/"scripts/spot_v4_macro_fred_daily_probe_v1.py"
    spec=importlib.util.spec_from_file_location("fred_probe_redaction",p)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    secret=tmp_path/"fred_api_key"
    secret.write_text("b"*32)
    secret.chmod(0o600)
    def simulated(**kwargs):
        assert kwargs["api_key"]=="b"*32
        return build()
    monkeypatch.setattr(mod,"fetch_fred_public_daily",simulated)
    monkeypatch.setattr(sys,"argv",["fred_probe","--live","--secret-file",str(secret)])
    assert mod.main()==0
    output=capsys.readouterr().out
    assert "b"*32 not in output and "api_key=" not in output
    report=json.loads(output)
    assert report["status"]=="DAILY_HISTORY_READY"
    assert len(report["series"])==4