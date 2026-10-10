from __future__ import annotations

from datetime import UTC,datetime,timedelta
from importlib.util import spec_from_file_location,module_from_spec
from pathlib import Path
import hashlib,json,sys
import pytest

from screener_v33.spot_v4.macro_m9b_btc_visible_spot_depth_v1 import (
    analyze_btc_visible_spot_depth,SCHEMA,ORIGIN,SOURCE,
)

NOW=datetime(2026,10,8,8,30,30,tzinfo=UTC)
ROOT=Path(__file__).parents[1]

def snapshot():
    bid=100000.0;ask=100010.0
    return {"status":"COMPLETE","source_id":SOURCE,
        "source_endpoint":"/api/v3/depth","requested_depth_limit":100,
        "observed_at_utc":(NOW-timedelta(seconds=7)).isoformat(),
        "timestamp_origin":ORIGIN,
        "exchange_last_update_id":982368781,
        "exchange_last_update_id_kind":"ORDER_BOOK_SEQUENCE_NOT_TIMESTAMP",
        "best_bid":bid,"best_ask":ask,
        "spread_pct":(ask-bid)/((ask+bid)/2)*100,
        "depth":{
            "0.25pct":{"bid_notional":1200000.0,"ask_notional":1500000.0,"bid_share":1200000/2700000},
            "0.5pct":{"bid_notional":2100000.0,"ask_notional":2700000.0,"bid_share":2100000/4800000},
            "1pct":{"bid_notional":3700000.0,"ask_notional":4600000.0,"bid_share":3700000/8300000},
        }}

def quality_fixture():
    p=ROOT/"tests/test_spot_v4_macro_m9b_btc_quality_v1.py"
    spec=spec_from_file_location("m9b_depth_btc_fixture",p)
    module=module_from_spec(spec);sys.modules[spec.name]=module
    spec.loader.exec_module(module)
    return module.packet()

def hash_packet(p):
    p["provenance"].pop("packet_sha256",None)
    p["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(p,
        sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str).encode()).hexdigest()

def test_binance_spot_l2_depth_evidence_valid_with_truthful_limits():
    out=analyze_btc_visible_spot_depth(snapshot(),as_of=NOW)
    assert out["schema"]==SCHEMA
    assert out["status"]=="VISIBLE_SPOT_DEPTH_SNAPSHOT_AVAILABLE"
    assert out["exchange_last_update_id"]==982368781
    assert out["exchange_last_update_id_is_timestamp"] is False
    assert out["age_seconds_at_packet_capture"]==7
    assert out["bands"]["1pct"]["total_quote_notional"]==8300000
    assert out["depth_coverage"]=="VISIBLE_LIMITED_CUMULATIVE_L2_L100_ONLY"
    for name in ("liquidation_cluster_map_available","stop_order_map_available",
                 "institutional_attribution_available","m9b_liquidity_context_auto_complete",
                 "m9b_pre_pricing_auto_complete","m9f_reaction_eligible"):
        assert out[name] is False

@pytest.mark.parametrize("kind,blocker",[
    ("stale","SPOT_DEPTH_SNAPSHOT_STALE_OR_FUTURE"),
    ("future","SPOT_DEPTH_SNAPSHOT_STALE_OR_FUTURE"),
    ("missing_time","SPOT_DEPTH_RETRIEVAL_TIMESTAMP_MISSING"),
    ("no_sequence","EXCHANGE_DEPTH_UPDATE_SEQUENCE_INVALID"),
    ("fake_source","SPOT_L2_BTC_DEPTH_SOURCE_IDENTITY_MISSING"),
    ("crossed","SPOT_DEPTH_BEST_BID_ASK_INVALID"),
    ("wrong_share","SPOT_DEPTH_0.25pct_BID_SHARE_INCONSISTENT"),
    ("nonmonotone","SPOT_DEPTH_0.5pct_CUMULATIVE_DEPTH_DECREASED"),
    ("negative","SPOT_DEPTH_1pct_NOTIONAL_INVALID"),
    ("wrong_spread","SPOT_DEPTH_SPREAD_NOT_CONSISTENT"),
    ("fake_timestamp_semantics","EXCHANGE_UPDATE_ID_SEMANTIC_MISSING"),
])
def test_bad_orderbook_snapshot_stays_wait_source(kind,blocker):
    s=snapshot()
    if kind=="stale":s["observed_at_utc"]=(NOW-timedelta(minutes=7)).isoformat()
    if kind=="future":s["observed_at_utc"]=(NOW+timedelta(minutes=5)).isoformat()
    if kind=="missing_time":s.pop("observed_at_utc")
    if kind=="no_sequence":s["exchange_last_update_id"]=0
    if kind=="fake_source":s["source_id"]="BINANCE_USDM_DEPTH"
    if kind=="crossed":s["best_bid"]=s["best_ask"]+1
    if kind=="wrong_share":s["depth"]["0.25pct"]["bid_share"]=.99
    if kind=="nonmonotone":s["depth"]["0.5pct"]["bid_notional"]=5
    if kind=="negative":s["depth"]["1pct"]["bid_notional"]=-1
    if kind=="wrong_spread":s["spread_pct"]=1
    if kind=="fake_timestamp_semantics":s["exchange_last_update_id_kind"]="EXCHANGE_TIMESTAMP"
    out=analyze_btc_visible_spot_depth(s,as_of=NOW)
    assert out["status"]=="WAIT_VISIBLE_SPOT_DEPTH_SOURCE"
    assert blocker in out["blockers"]
    assert out["bands"]=={}

def test_time_without_timezone_refused():
    with pytest.raises(ValueError,match="TIMEZONE_REQUIRED"):
        analyze_btc_visible_spot_depth(snapshot(),as_of=datetime(2026,10,8,13,50))

def test_sop_packet_hash_bound_depth_evidence_and_weekly_liquidity_not_auto_complete():
    from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
    from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet
    packet=quality_fixture()
    packet["flow_positioning"]["order_book"]=snapshot()
    hash_packet(packet)
    quality=assess_m9b_btc_sop_quality(packet,as_of=NOW)
    assert quality["visible_spot_orderbook_evidence"]["status"]=="VISIBLE_SPOT_DEPTH_SNAPSHOT_AVAILABLE"
    weekly=build_weekly_source_packet(
        week_id="2026-10-05/2026-10-11",
        generated_at=NOW.isoformat(),btc_sop_packet=packet,btc_source_quality=quality)
    liq=weekly["liquidity_context"]
    assert liq["btc_visible_spot_orderbook_evidence"]["status"]=="VISIBLE_SPOT_DEPTH_SNAPSHOT_AVAILABLE"
    assert liq["status"]=="UNAVAILABLE"
    assert weekly["completeness"]["section_status"]["liquidity_context"]=="UNAVAILABLE"
    assert weekly["completeness"]["section_status"]["institutional_context"]=="UNAVAILABLE"
    assert weekly["completeness"]["section_status"]["pre_pricing_state"]=="UNAVAILABLE"
    assert weekly["completeness"]["gate_status"]=="WAIT_SOURCE"

def test_no_orderbook_does_not_change_spot_or_futures_flow_legacy_verdict():
    from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
    packet=quality_fixture()
    out=assess_m9b_btc_sop_quality(packet,as_of=NOW)
    assert out["visible_spot_orderbook_evidence"]["status"]=="WAIT_VISIBLE_SPOT_DEPTH_SOURCE"
    assert out["section_status"]["btc_current_state"]=="COMPLETE"

def test_sha_tamper_prevents_leak_of_visible_orderbook_evidence():
    from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
    packet=quality_fixture()
    packet["flow_positioning"]["order_book"]=snapshot()
    out=assess_m9b_btc_sop_quality(packet,as_of=NOW)
    assert "SOP_PACKET_HASH_MISMATCH" in out["blockers"]
    assert "visible_spot_orderbook_evidence" not in out

def test_collector_reuses_existing_spot_depth_endpoint_not_another_http_call():
    s=(ROOT/"scripts/spot_v4_sop_analysis_data_packet_v2.py").read_text()
    assert '_spot("/api/v3/depth", symbol=symbol, limit=100)' in s
    assert '"observed_at_utc": captured_utc' in s
    assert '"exchange_last_update_id": update_id' in s