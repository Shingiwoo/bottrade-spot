from datetime import datetime,timedelta,timezone
from screener_v33.spot_v4.independent_leader_radar_shadow_v1 import build_snapshot

BASE=datetime(2026,10,8,11,0,tzinfo=timezone.utc)
def fixture(coin1h=6,coin24h=8,bprice=0.022,btc=-1,ts=None):
    ts=ts or BASE
    src={"metadata":{"captured_at_utc":ts.isoformat()},"market_movers":{
      "rank_index":{
        "OGNUSDT":{"price":0.03376,"change_1h_pct":coin1h,"change_4h_pct":12,
                   "change_24h_pct":coin24h,"gainer_rank_1h":12,"quote_volume_1h":500000},
        "BTCUSDT":{"price":83000,"change_1h_pct":-1,"change_24h_pct":-2,"gainer_rank_1h":300}}}}
    sonar={"rows":[{"symbol":"OGNUSDT","current_price":bprice}]}
    return build_snapshot(src,sonar=sonar,evaluated_at=BASE,btc_change_1h_pct=btc,btc_observed_at=BASE)

def test_causal_early_leader_and_negative_btc():
    row=fixture()["rows"][0]
    assert row["stage"]=="EARLY_LEADER_WATCH"
    assert row["relative_strength_vs_btc_1h_pp"]==7
    assert "OUTPERFORMS_FALLING_BTC" in row["evidence_flags"]
    assert "SONAR_ANCHOR_NOT_LIVE_PRICE" in row["evidence_flags"]
    assert row["market_price"]==0.03376
    assert row["entry_authorized"] is False

def test_ogn_current_pump_never_marked_early_buy():
    row=fixture(22.611,60.609)["rows"][0]
    assert row["stage"]=="EXTENDED_NO_CHASE"
    assert row["entry_authorized"] is False

def test_second_leg_requires_retest():
    row=fixture(6,14)["rows"][0]
    assert row["stage"]=="SECOND_LEG_RETEST_REQUIRED"
    assert "15M_5M_RETEST" in row["needs"]

def test_btc_unavailable_not_called_independence():
    snapshot=fixture(btc=None)
    assert snapshot["btc_verified"] is False
    assert "BTC_1H_UNVERIFIED" in snapshot["rows"][0]["evidence_flags"]
    assert "OUTPERFORMS_FALLING_BTC" not in snapshot["rows"][0]["evidence_flags"]

def test_stale_source_blocks_candidate():
    row=fixture(ts=BASE-timedelta(minutes=21))["rows"][0]
    assert row["stage"]=="DATA_STALE"
    assert "SOURCE_STALE" in row["evidence_flags"]

def test_missing_price_and_rank_not_promoted():
    src={"market_movers":{"captured_at_utc":BASE.isoformat(),
      "rank_index":{"OGNUSDT":{"price":None,"change_1h_pct":9,"change_24h_pct":9,
                                "gainer_rank_1h":2}}}}
    assert not build_snapshot(src,evaluated_at=BASE)["rows"]

def test_no_execution_authority_even_with_good_rs():
    result=fixture()
    for key in ["entry_authorized","be_mutation","paper_mutation","canonical_ready_mutation","live_order_change"]:
        assert result[key] is False
    assert result["execution_effect"]=="NONE"

def test_no_historical_anchor_used_as_market_price():
    x=fixture(bprice=0.0208)["rows"][0]
    assert x["sonar_episode_anchor_price"]==0.0208
    assert x["market_price"]!=x["sonar_episode_anchor_price"]
