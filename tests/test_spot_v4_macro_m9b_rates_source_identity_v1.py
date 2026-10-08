from __future__ import annotations
from datetime import UTC,datetime
from copy import deepcopy
import pytest

from screener_v33.spot_v4.macro_m9b_treasury_fred_daily_crosscheck_v1 import (
    derive_fred_daily_2s10s_context,TreasuryDailyCrosscheckError,
)
from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet

def complete():
    from importlib.util import spec_from_file_location,module_from_spec
    from pathlib import Path
    p=Path(__file__).parent/"test_spot_v4_weekly_macro_m9b_source_packet_v1.py"
    spec=spec_from_file_location("m9b_rate_identity_fixture",p)
    o=module_from_spec(spec);spec.loader.exec_module(o)
    return o.complete_kwargs()

def fred():
    from importlib.util import spec_from_file_location,module_from_spec
    from pathlib import Path
    from screener_v33.spot_v4.macro_fred_daily_history_v1 import to_weekly_historical_source_records
    p=Path(__file__).parent/"test_spot_v4_macro_fred_daily_cache_v1.py"
    spec=spec_from_file_location("m9b_rate_fred_fixture",p)
    o=module_from_spec(spec);spec.loader.exec_module(o)
    return to_weekly_historical_source_records(o.packet())

def test_daily_fred_2s10s_valid_yield_spread_no_quote_promotion():
    ctx=derive_fred_daily_2s10s_context(fred(),snapshot_sha256="a"*64)
    assert ctx["status"]=="FRED_DAILY_RATE_CURVE_CONTEXT_AVAILABLE"
    assert ctx["observation_date"]=="2026-10-06"
    assert ctx["us2y_daily_yield_percent"]==4.79
    assert ctx["us10y_daily_yield_percent"]==5.27
    assert ctx["spread_2s10s_basis_points"]==48
    assert ctx["dxy_status"]=="UNAVAILABLE"
    assert ctx["m9b_core_cross_market_promotion"] is False
    assert ctx["intraday_eligible"] is False
    assert ctx["m9f_reaction_eligible"] is False

def test_different_fred_yield_days_not_combined():
    items=fred()
    items["DGS2"]["data"]["latest_observation_date"]="2026-10-03"
    items["DGS2"]["data"]["observations"][0]["date"]="2026-10-03"
    ctx=derive_fred_daily_2s10s_context(items,snapshot_sha256="a"*64)
    assert ctx["status"]=="WAIT_FRED_2Y_10Y_DATE_ALIGNMENT"

def test_no_fake_cache_sha_for_rates_context():
    with pytest.raises(TreasuryDailyCrosscheckError,match="HASH_REQUIRED"):
        derive_fred_daily_2s10s_context(fred(),snapshot_sha256="fake")

def test_known_fred_broad_usd_index_does_not_become_ice_dxy():
    kw=complete()
    kw["cross_market"]["dxy"].update({
        "source_id":"FRED:DTWEXBGS",
        "reference":"https://fred.stlouisfed.org/series/DTWEXBGS",
        "data":{"value":121.3848,"frequency":"DAILY","instrument":"BROAD_TRADE_WEIGHTED_US_DOLLAR_INDEX_NOT_DXY"},
    })
    result=build_weekly_source_packet(**kw)
    dxy=result["rates_dxy_transmission"]["dxy"]
    assert dxy["status"]=="UNAVAILABLE"
    assert dxy["freshness"]=="UNAVAILABLE"
    assert dxy["error"]=="KNOWN_NON_ICE_DXY_INSTRUMENT"
    assert dxy["data"] is None
    assert result["completeness"]["section_status"]["rates_dxy_transmission"]=="PARTIAL"
    assert result["completeness"]["gate_status"]!="READY_FOR_REASONING"
    assert "CORE_CROSS_MARKET_UNAVAILABLE" in result["completeness"]["required_gap_reasons"]

@pytest.mark.parametrize("proxy",["DTWEXBGS","TWEXB","TRADE_WEIGHTED_US_DOLLAR","DOLLAR_ETF_UUP"])
def test_known_nonice_dxy_proxies_blocked(proxy):
    kw=complete()
    kw["cross_market"]["dxy"]["source_id"]="PROXY:"+proxy
    packet=build_weekly_source_packet(**kw)
    assert packet["rates_dxy_transmission"]["dxy"]["status"]=="UNAVAILABLE"

def test_fred_daily_us_rates_cannot_be_misrepresented_as_live_intraday():
    kw=complete()
    for family,sid in (("us2y","DGS2"),("us10y","DGS10")):
        kw["cross_market"][family]["source_id"]="FRED:"+sid
        kw["cross_market"][family]["data"]={
            "value":4.8,"frequency":"DAILY","intraday_eligible":False,
        }
    result=build_weekly_source_packet(**kw)
    for family in ("us2y","us10y"):
        assert result["rates_dxy_transmission"][family]["status"]=="PARTIAL"
        assert result["rates_dxy_transmission"][family]["delayed"] is True
    assert result["completeness"]["section_status"]["rates_dxy_transmission"]=="PARTIAL"
    assert result["completeness"]["gate_status"]!="READY_FOR_REASONING"