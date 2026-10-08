from __future__ import annotations
from datetime import date,timedelta
from copy import deepcopy
import pytest

from screener_v33.spot_v4.macro_fred_daily_momentum_v1 import (
    summarize_fred_daily_history,FredHistoricalMomentumError
)

def series(sid="DGS2",n=25):
    units={"DGS2":"PERCENT_APY","DGS10":"PERCENT_APY",
           "DTWEXBGS":"INDEX_POINTS","DCOILWTICO":"USD_PER_BARREL"}
    latest=date(2026,10,6)
    values=[{"date":(latest-timedelta(days=i)).isoformat(),
             "value":round(4.5-0.01*i if sid.startswith("DGS") else 120.0-0.5*i,5)}
            for i in range(n)]
    return {"frequency":"DAILY","intraday_eligible":False,
            "unit":units[sid],"latest_observation_date":latest.isoformat(),
            "vintage_as_of_date":"2026-10-08",
            "observations":values}


@pytest.mark.parametrize("sid",["DGS2","DGS10"])
def test_yields_use_pp_and_bps_not_percent_return(sid):
    result=summarize_fred_daily_history(sid,series(sid))
    assert result["windows"]["5"]["status"]=="AVAILABLE"
    assert result["windows"]["5"]["direction"]=="RISING"
    assert result["windows"]["5"]["change"]==pytest.approx(.05)
    assert result["windows"]["5"]["change_basis_points"]==pytest.approx(5.0)
    assert result["windows"]["5"]["change_pct"] is None
    assert result["forecast"] is None and result["btc_signal"] is None
    assert result["decision_authority"]=="NONE"


@pytest.mark.parametrize("sid",["DTWEXBGS","DCOILWTICO"])
def test_dollar_and_oil_are_original_units_not_dxy(sid):
    result=summarize_fred_daily_history(sid,series(sid))
    assert result["windows"]["1"]["change"]==.5
    assert result["windows"]["5"]["change"]==2.5
    assert result["windows"]["5"]["change_pct"] is not None
    assert result["dxy_substitute"] is False
    assert result["m9f_reaction_eligible"] is False
    assert result["windows"]["20"]["status"]=="AVAILABLE"


def test_insufficient_dates_never_infer_trend():
    result=summarize_fred_daily_history("DGS2",series(n=2))
    assert result["windows"]["1"]["status"]=="AVAILABLE"
    assert result["windows"]["5"]["status"]=="INSUFFICIENT_OBSERVATIONS"
    assert result["windows"]["5"]["change"] is None
    assert result["windows"]["5"]["direction"]=="UNDETERMINED"
    assert result["windows"]["20"]["change"] is None


def test_equal_values_direction_unchanged():
    row=series()
    for value in row["observations"]: value["value"]=4.5
    result=summarize_fred_daily_history("DGS2",row)
    assert result["windows"]["5"]["direction"]=="UNCHANGED"
    assert result["windows"]["5"]["change"]==0


@pytest.mark.parametrize("invalid",["NaN","Infinity",True,None,"."])
def test_incomplete_or_invalid_number_rejected(invalid):
    row=series()
    row["observations"][0]["value"]=invalid
    with pytest.raises(FredHistoricalMomentumError):
        summarize_fred_daily_history("DGS2",row)


def test_duplicate_or_unsorted_dates_rejected():
    row=series()
    row["observations"][1]["date"]=row["observations"][0]["date"]
    with pytest.raises(FredHistoricalMomentumError,match="NOT_DESCENDING"):
        summarize_fred_daily_history("DGS2",row)
    row=series()
    row["observations"][1]["date"]="2026-10-09"
    with pytest.raises(FredHistoricalMomentumError,match="NOT_DESCENDING"):
        summarize_fred_daily_history("DGS2",row)


def test_future_vintage_observation_rejected():
    row=series()
    row["vintage_as_of_date"]="2026-10-04"
    with pytest.raises(FredHistoricalMomentumError,match="OBSERVATION_AFTER_VINTAGE"):
        summarize_fred_daily_history("DGS2",row)


def test_malformed_units_or_identity_rejected():
    row=series()
    row["unit"]="INDEX_POINTS"
    with pytest.raises(FredHistoricalMomentumError,match="UNIT_MISMATCH"):
        summarize_fred_daily_history("DGS2",row)
    row=series()
    row["intraday_eligible"]=True
    with pytest.raises(FredHistoricalMomentumError,match="DAILY_IDENTITY_REQUIRED"):
        summarize_fred_daily_history("DGS2",row)


def test_only_fred_daily_series_allowlisted():
    with pytest.raises(FredHistoricalMomentumError,match="SERIES_NOT_ALLOWLISTED"):
        summarize_fred_daily_history("DXY",series("DGS2"))