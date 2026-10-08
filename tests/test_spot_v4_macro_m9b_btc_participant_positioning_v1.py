from __future__ import annotations
from datetime import UTC,datetime,timedelta
from pathlib import Path
from importlib.util import module_from_spec,spec_from_file_location
import hashlib,json,sys
import pytest

from screener_v33.spot_v4.macro_m9b_btc_participant_positioning_v1 import (
 summarize_btc_participant_positioning_proxy,SCHEMA,
)

NOW=datetime(2026,10,8,8,30,30,tzinfo=UTC)
ROOT=Path(__file__).resolve().parents[1]

def source():
 timestamp=int((NOW-timedelta(minutes=31)).timestamp()*1000)
 ratio={"status":"COMPLETE","timestamp":timestamp,
        "long_short_ratio":1.5,"long_account":.6,"short_account":.4}
 return {
  "available":True,
  "global_long_short":dict(ratio),
  "top_trader_accounts":dict(ratio),
  "top_trader_positions":dict(ratio),
  "open_interest":{
   "status":"COMPLETE","current_open_interest_value":150000000,
   "history_72h":[{"timestamp":timestamp,"open_interest_value":150000000}],
  },
 }

def fixture():
 file=ROOT/"tests/test_spot_v4_macro_m9b_btc_quality_v1.py"
 spec=spec_from_file_location("m9b_positioning_fixture",file)
 mod=module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
 return mod.packet()

def rehash(packet):
 packet["provenance"].pop("packet_sha256",None)
 packet["provenance"]["packet_sha256"]=hashlib.sha256(json.dumps(packet,
  ensure_ascii=False,sort_keys=True,separators=(",",":"),default=str).encode()).hexdigest()

def test_complete_binance_positioning_proxy_not_institutional_identity():
 d=summarize_btc_participant_positioning_proxy(source(),as_of=NOW)
 assert d["schema"]==SCHEMA
 assert d["status"]=="PARTICIPANT_POSITIONING_PROXY_AVAILABLE"
 assert len(d["positions"])==3
 assert d["positions"]["top_trader_positions"]["long_short_ratio"]==1.5
 assert d["open_interest_value_quote"]==150000000
 assert d["derivatives_positioning_only"] is True
 for name in ("institutional_identity_verified","etf_flow_verified","capital_origin_verified",
              "m9b_institutional_context_auto_complete","m9b_pre_pricing_auto_complete",
              "m9f_reaction_eligible"):
  assert d[name] is False
 assert d["decision_authority"]=="NONE"

@pytest.mark.parametrize("change,expected",[
 ("missing_ratio","POSITIONING_TOP_TRADER_POSITIONS_RATIO_MISSING"),
 ("negative_ratio","POSITIONING_TOP_TRADER_POSITIONS_RATIO_MISSING"),
 ("nan","POSITIONING_TOP_TRADER_POSITIONS_RATIO_MISSING"),
 ("stale","POSITIONING_TOP_TRADER_POSITIONS_TIMESTAMP_STALE_OR_MISSING"),
 ("future","POSITIONING_TOP_TRADER_POSITIONS_TIMESTAMP_STALE_OR_MISSING"),
 ("bad_accounts","POSITIONING_TOP_TRADER_POSITIONS_ACCOUNT_FRACTIONS_INVALID"),
 ("bad_oi","OI_SOURCE_VALUE_OR_TIME_UNAVAILABLE"),
 ("not_aligned","OI_LAST_HISTORY_VALUE_NOT_ALIGNED"),
 ("no_futures","BINANCE_USDM_FUTURES_UNAVAILABLE"),
])
def test_bad_or_unsupported_proxy_remains_wait(change,expected):
 src=source()
 p=src["top_trader_positions"]
 if change=="missing_ratio":p.pop("long_short_ratio")
 if change=="negative_ratio":p["long_short_ratio"]=-1
 if change=="nan":p["long_short_ratio"]=float("nan")
 if change=="stale":p["timestamp"]=int((NOW-timedelta(hours=8)).timestamp()*1000)
 if change=="future":p["timestamp"]=int((NOW+timedelta(hours=1)).timestamp()*1000)
 if change=="bad_accounts":p["long_account"]=.9
 if change=="bad_oi":src["open_interest"]["status"]="UNAVAILABLE"
 if change=="not_aligned":src["open_interest"]["history_72h"][-1]["open_interest_value"]=7
 if change=="no_futures":src["available"]=False
 d=summarize_btc_participant_positioning_proxy(src,as_of=NOW)
 assert d["status"]=="WAIT_PARTICIPANT_POSITIONING_SOURCE"
 assert expected in d["blockers"]
 assert d["positions"]=={}
 assert d["m9b_institutional_context_auto_complete"] is False

def test_missing_futures_data_not_inferred_from_current_btc_price():
 d=summarize_btc_participant_positioning_proxy(None,as_of=NOW)
 assert d["status"]=="WAIT_PARTICIPANT_POSITIONING_SOURCE"
 assert d["m9b_pre_pricing_auto_complete"] is False

def test_reject_naive_snapshot_timestamp():
 with pytest.raises(ValueError,match="AS_OF_TIMEZONE_REQUIRED"):
  summarize_btc_participant_positioning_proxy(source(),as_of=datetime(2026,10,8,8,30))

def test_btc_sop_sha_binds_positioning_proxy_but_weekly_institutional_stays_unavailable():
 from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
 from screener_v33.spot_v4.macro_weekly_source_packet_v1 import build_weekly_source_packet
 btc=fixture()
 src=source()
 futures=btc["flow_positioning"]["futures"]
 for k in ("global_long_short","top_trader_accounts","top_trader_positions"):
  futures[k]=src[k]
 src["open_interest"]["current_open_interest_value"]=futures["open_interest"]["current_open_interest_value"]
 src["open_interest"]["history_72h"]=[futures["open_interest"]["history_72h"][-1]]
 futures["open_interest"]["history_72h"]=futures["open_interest"]["history_72h"][:-1]+src["open_interest"]["history_72h"]
 rehash(btc)
 quality=assess_m9b_btc_sop_quality(btc,as_of=NOW)
 assert quality["participant_positioning_proxy_evidence"]["status"]=="PARTICIPANT_POSITIONING_PROXY_AVAILABLE"
 weekly=build_weekly_source_packet(
  week_id="2026-10-05/2026-10-11",generated_at=NOW.isoformat(),
  btc_sop_packet=btc,btc_source_quality=quality)
 record=weekly["institutional_context"]
 assert record["status"]=="UNAVAILABLE"
 assert record["btc_derivatives_participant_proxy_evidence"]["status"]=="PARTICIPANT_POSITIONING_PROXY_AVAILABLE"
 assert weekly["completeness"]["section_status"]["institutional_context"]=="UNAVAILABLE"
 assert weekly["completeness"]["section_status"]["pre_pricing_state"]=="UNAVAILABLE"
 assert weekly["completeness"]["gate_status"]=="WAIT_SOURCE"

def test_forged_packet_sha_prevents_any_positioning_evidence():
 from screener_v33.spot_v4.macro_m9b_btc_quality_v1 import assess_m9b_btc_sop_quality
 btc=fixture()
 btc["flow_positioning"]["futures"]["top_trader_positions"]=source()["top_trader_positions"]
 quality=assess_m9b_btc_sop_quality(btc,as_of=NOW)
 assert "SOP_PACKET_HASH_MISMATCH" in quality["blockers"]
 assert "participant_positioning_proxy_evidence" not in quality