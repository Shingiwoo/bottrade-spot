from __future__ import annotations

from datetime import UTC, datetime, timedelta
from copy import deepcopy
import hashlib
import json
import pytest

from screener_v33.spot_v4.macro_reaction_evidence_v1 import (
    normalize_market_observation, assemble_m9f_evidence,
    OBSERVATION_SCHEMA,
)
from screener_v33.spot_v4.macro_reaction_scheduler_v1 import M9FPlanningError
from screener_v33.spot_v4.macro_reaction_snapshot_v1 import build_reaction_snapshot

EVENT_AT = datetime(2026, 10, 9, 14, 0, tzinfo=UTC)
CHECKED_AT = EVENT_AT + timedelta(minutes=5, seconds=10)


def event(*, official=True):
    return {
        "schema":"SPOT_V4_MACRO_EVENT_STATE_V1",
        "event_state_id":"MES-PIT-TEST",
        "baseline_id":"MW-W41", "event_id":"UMICH-CONSUMER-SENTIMENT-PREL-2026-10-09",
        "event_cluster_id":None,
        "scheduled_at_utc":EVENT_AT.isoformat(),
        "observed_at":(EVENT_AT+timedelta(seconds=15)).isoformat(),
        "lifecycle":"OFFICIAL_ACTUAL" if official else "WAIT_OFFICIAL",
        "actual_status":"OFFICIAL_VERIFIED" if official else "WAIT_OFFICIAL",
        "actual_verified":official,
        "actual_source":{"source_id":"UMICH-PIT-TEST"} if official else None,
    }


def packet():
    raw = {
        "symbol":"BTCUSDT", "packet_version":"SOP_ANALYSIS_DATA_PACKET_V2",
        "generated_at":(CHECKED_AT-timedelta(seconds=10)).isoformat(),
        "authority":{"decision_authority":"NONE", "execution_effect":"NONE"},
        "provenance":{"source_contract":"SOP_ANALYSIS_DATA_PACKET_V2"},
        "candidate_stage_inputs":{"current_price":100050.0},
        "flow_positioning":{
            "spot":{"volume_1h_quote":1200000.0,"rvol_1h_vs_prior3h":1.1,"taker_buy_ratio_1h":0.56},
            "futures":{
                "open_interest":{"current_open_interest_value":100000000.0},
                "funding":{"last_funding_rate_pct":0.0},
                "taker_long_short":{"buy_sell_ratio":1.12},
            },
        },
    }
    digest = hashlib.sha256(
        json.dumps(raw,sort_keys=True,separators=(",",":"),ensure_ascii=False,default=str).encode()
    ).hexdigest()
    raw["provenance"]["packet_sha256"] = digest
    return raw


def btc_manifest(p):
    stamp = (CHECKED_AT - timedelta(seconds=10)).isoformat()
    return {
        "packet_sha256": p["provenance"]["packet_sha256"],
        "sources": {
            key:{
                "source":provider,
                "source_record_id":key+":fixture",
                "source_observed_at":stamp,
                "retrieved_at":(CHECKED_AT-timedelta(seconds=5)).isoformat(),
            }
            for key,provider in (
                ("spot","BINANCE_SPOT"),
                ("futures_oi","BINANCE_USDM"),
                ("futures_funding","BINANCE_USDM"),
                ("futures_taker","BINANCE_USDM"),
            )
        },
    }


INSTRUMENTS = {
    "us2y": ("US_2Y_TREASURY_YIELD", "PERCENT_APY", 3.95),
    "us10y": ("US_10Y_TREASURY_YIELD", "PERCENT_APY", 4.16),
    "dxy": ("US_DOLLAR_INDEX", "INDEX_POINTS", 97.9),
    "oil": ("WTI_CRUDE_OIL", "USD_PER_BARREL", 81.4),
}


def markets():
    rows={}
    for key,(symbol,unit,value) in INSTRUMENTS.items():
        rows[key]={
            "schema":OBSERVATION_SCHEMA,
            "instrument":symbol,
            "unit":unit,
            "value":value,
            "source":"TEST_INTRADAY_PROVIDER",
            "source_record_id":f"TEST:{key}:2026-10-09T14:05:05Z",
            "source_observed_at":(CHECKED_AT-timedelta(seconds=5)).isoformat(),
            "retrieved_at":(CHECKED_AT-timedelta(seconds=2)).isoformat(),
            "observation_method":"INTRADAY_TICK",
        }
    return rows


def assembly(*, pkt=None, captures=None, market=None, official=True, at=CHECKED_AT):
    p = pkt if pkt is not None else packet()
    return assemble_m9f_evidence(
        event(official=official),checkpoint="T+5M",as_of=at,
        btc_packet=p,
        btc_capture_manifest=captures if captures is not None else btc_manifest(p),
        cross_observations=market if market is not None else markets(),
    )


def test_complete_causal_sources_can_feed_existing_m3_builder():
    result=assembly()
    assert result["status"]=="READY_FOR_M3_BUILDER"
    assert result["blockers"]==[]
    assert result["file_mutation"] is False
    assert result["m3_snapshot_published"] is False
    assert result["network_call_count"]==0
    assert result["btc_evidence"]["btc"]["price"]==100050
    snap=build_reaction_snapshot(
        event(),checkpoint="T+5M",observed_at=CHECKED_AT.isoformat(),
        btc_evidence=result["btc_evidence"],
        cross_market_evidence=result["cross_market_evidence"],
    )
    assert snap["checkpoint"]=="T+5M"
    assert snap["cross_market"]["us2y"]["value"]==3.95
    assert snap["decision_authority"]=="NONE"


@pytest.mark.parametrize("key", ["us2y","us10y","dxy","oil"])
def test_missing_each_cross_market_series_fails_closed(key):
    market=markets()
    market.pop(key)
    result=assembly(market=market)
    assert result["status"]=="WAIT_SOURCE"
    assert key.upper()+"_MISSING_INTRADAY_PROVIDER" in result["blockers"]
    assert result["btc_evidence"] is None


@pytest.mark.parametrize("bad_field,bad_value", [
    ("observation_method","OFFICIAL_DAILY_CLOSE"),
    ("unit","USD"),
    ("source",""),
    ("source_record_id",None),
    ("source_observed_at",None),
    ("retrieved_at",None),
    ("value",float("nan")),
])
def test_market_source_provenance_must_be_intraday_and_complete(bad_field,bad_value):
    market=markets()
    market["us2y"][bad_field]=bad_value
    result=assembly(market=market)
    assert result["status"]=="WAIT_SOURCE"
    assert any(x.startswith("US2Y_") for x in result["blockers"])


def test_received_now_cannot_disguise_stale_underlying_quote():
    m=markets()
    m["dxy"]["source_observed_at"]=(CHECKED_AT-timedelta(minutes=16)).isoformat()
    result=assembly(market=m)
    assert "DXY_MARKET_OBSERVATION_STALE" in result["blockers"]


def test_retrieval_and_observation_are_both_causal():
    for field in ("source_observed_at","retrieved_at"):
        m=markets()
        m["oil"][field]=(CHECKED_AT+timedelta(seconds=1)).isoformat()
        result=assembly(market=m)
        assert "OIL_LOOKAHEAD_OR_BACKDATED_RETRIEVAL" in result["blockers"]


def test_btc_packet_hash_mutation_and_wrong_sidecar_fail_closed():
    p=packet()
    p["candidate_stage_inputs"]["current_price"]=99999999.0
    result=assembly(pkt=p)
    assert "BTC_PACKET_HASH_UNVERIFIED" in result["blockers"]
    p=packet()
    manifest=btc_manifest(p)
    manifest["packet_sha256"]="not-the-same-packet"
    result=assembly(pkt=p,captures=manifest)
    assert "BTC_CAPTURE_MANIFEST_PACKET_HASH_MISMATCH" in result["blockers"]


def test_btc_leg_source_timestamps_are_required():
    p=packet()
    manifest=btc_manifest(p)
    manifest["sources"]["futures_taker"]["source_observed_at"]=(CHECKED_AT-timedelta(minutes=10)).isoformat()
    manifest["sources"]["spot"].pop("source_record_id")
    result=assembly(pkt=p,captures=manifest)
    assert "BTC_FUTURES_TAKER_STALE_OR_LOOKAHEAD" in result["blockers"]
    assert "BTC_SPOT_PROVENANCE_MISSING" in result["blockers"]


def test_market_closure_daily_yield_does_not_pass_even_if_fetched_now():
    obs=markets()["us2y"]
    obs["observation_method"]="OFFICIAL_DAILY_CLOSE"
    obs["source_observed_at"]=CHECKED_AT.isoformat()
    obs["retrieved_at"]=CHECKED_AT.isoformat()
    with pytest.raises(M9FPlanningError,match="INTRADAY_OBSERVATION_REQUIRED"):
        normalize_market_observation("us2y",obs,as_of=CHECKED_AT,max_age_seconds=120)


def test_no_official_event_waits_even_when_market_sources_are_present():
    result=assembly(official=False)
    assert result["status"]=="WAIT_OFFICIAL_ACTUAL"
    assert result["m3_snapshot_published"] is False


def test_expired_checkpoint_never_backfills_price():
    late=CHECKED_AT+timedelta(minutes=3)
    result=assembly(at=late)
    assert result["status"]=="MISSED_NO_CAUSAL_SNAPSHOT"
    assert result["btc_evidence"] is None