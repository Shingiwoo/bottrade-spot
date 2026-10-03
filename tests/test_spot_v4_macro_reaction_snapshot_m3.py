from __future__ import annotations
from pathlib import Path
import pytest
from screener_v33.spot_v4.macro_reaction_snapshot_v1 import (
    MacroReactionValidationError, build_reaction_snapshot,
    classify_priced_in, classify_reaction, extract_btc_evidence_from_sop_packet,
    publish_reaction_snapshot,
)

def packet(price=100000.0, generated="2026-10-09T12:29:00Z"):
    return {
      "packet_version":"SOP_ANALYSIS_DATA_PACKET_V2","schema_version":"2.2.0","packet_class":"SOP_V2_1_DATA_REQUIREMENTS_PACKET",
      "symbol":"BTCUSDT","generated_at":generated,
      "authority":{"decision_authority":"NONE","execution_effect":"NONE"},
      "candidate_stage_inputs":{"current_price":price,"return_1h_pct":0.2,"return_4h_pct":0.8,"return_24h_pct":1.5},
      "flow_positioning":{
        "spot":{"volume_1h_quote":1e9,"rvol_1h_vs_prior3h":1.3,"taker_buy_ratio_1h":0.56},
        "futures":{
          "open_interest":{"current_open_interest":1000,"current_open_interest_value":1e8,"change_1h_pct":2.0,"change_8h_pct":4.0,"change_24h_pct":6.0},
          "funding":{"last_funding_rate_pct":0.01},
          "global_long_short":{"long_short_ratio":1.2,"long_pct":54.5,"short_pct":45.5,"timestamp":1},
          "top_trader_accounts":{"long_short_ratio":1.3,"long_pct":56.5,"short_pct":43.5,"timestamp":1},
          "top_trader_positions":{"long_short_ratio":1.9,"long_pct":65.5,"short_pct":34.5,"timestamp":1},
          "taker_long_short":{"buy_sell_ratio":1.15,"buy_vol":115,"sell_vol":100},
          "volume_1h_quote":2e9,"taker_buy_ratio_1h":0.55,
        }},
      "technical_smc":{"timeframes":{"1H":{"status":"COMPLETE"},"15M":{"status":"COMPLETE"}},"required_order":["1H","15M"]},
      "target_inputs":{"current_price":price},"invalidation_inputs":{},
      "provenance":{"packet_sha256":"abc123"},
    }

def event(friendly=True):
    return {
      "schema":"SPOT_V4_MACRO_EVENT_STATE_V1","event_state_id":"MES-1","event_id":"EV-1","event_cluster_id":"CL-1","baseline_id":"MW-1",
      "scheduled_at_utc":"2026-10-09T12:30:00+00:00",
      "btc_surprise_class":"DOVISH_OR_BTC_FRIENDLY_SURPRISE" if friendly else "HAWKISH_OR_BTC_UNFRIENDLY_SURPRISE",
    }

def cross(at="2026-10-09T12:29:00+00:00", dxy=-0.2, us2y=-5.0):
    return {
      "us2y":{"value":4.8,"change_from_reference":us2y,"change_unit":"BPS","observed_at":at,"source":"FRED:DGS2","reference":"DGS2"},
      "us10y":{"value":5.2,"change_from_reference":-3.0,"change_unit":"BPS","observed_at":at,"source":"FRED:DGS10","reference":"DGS10"},
      "dxy":{"value":100.0,"change_from_reference":dxy,"change_unit":"PCT","observed_at":at,"source":"PUBLIC:DXY","reference":"DXY"},
      "oil":{"value":95.0,"change_from_reference":0.5,"change_unit":"PCT","observed_at":at,"source":"FRED:DCOILWTICO","reference":"DCOILWTICO"},
    }

def snap(cp, observed, price, t0=100000.0, ref=99000.0, friendly=True, tech="UNRESOLVED", cross_data=None):
    p=packet(price, observed.replace("+00:00","Z"))
    b=extract_btc_evidence_from_sop_packet(p)
    return build_reaction_snapshot(event(friendly),checkpoint=cp,observed_at=observed,btc_evidence=b,
        cross_market_evidence=cross_data or cross(observed),technical_acceptance=tech,t0_btc_price=t0,reference_btc_price=ref)

def test_extract_reuses_existing_packet():
    e=extract_btc_evidence_from_sop_packet(packet())
    assert e["source"]=="SOP_ANALYSIS_DATA_PACKET_V2"
    assert e["futures"]["open_interest"]["change_24h_pct"]==6.0
    assert e["spot"]["rvol_1h_vs_prior3h"]==1.3

def test_non_btc_packet_rejected():
    p=packet(); p["symbol"]="ETHUSDT"
    with pytest.raises(MacroReactionValidationError,match="BTCUSDT_REQUIRED"):
        extract_btc_evidence_from_sop_packet(p)

def test_pre_event_snapshot_and_checkpoint_target():
    s=snap("T-30M","2026-10-09T12:00:00+00:00",99500)
    assert s["checkpoint_target_utc"].startswith("2026-10-09T12:00:00")
    assert s["decision_authority"]=="NONE"

def test_post_event_before_release_rejected():
    with pytest.raises(MacroReactionValidationError,match="POST_EVENT"):
        snap("T+5M","2026-10-09T12:29:00+00:00",100100)

def test_t0_more_than_five_minutes_rejected():
    with pytest.raises(MacroReactionValidationError,match="T0_MUST"):
        snap("T0","2026-10-09T12:40:00+00:00",100100)

def test_cross_market_lookahead_rejected():
    bad=cross("2026-10-09T12:31:00+00:00")
    with pytest.raises(MacroReactionValidationError,match="LOOKAHEAD"):
        snap("T0","2026-10-09T12:30:00+00:00",100000,cross_data=bad)

def test_source_freshness_is_recorded():
    s=snap("T+5M","2026-10-09T12:35:00+00:00",100600,cross_data=cross("2026-10-09T12:34:00+00:00"))
    assert any(x["age_seconds_at_snapshot"]==60 for x in s["source_freshness"] if x.get("series")=="dxy")

def test_priced_in_mostly():
    pre=snap("T-30M","2026-10-09T12:00:00+00:00",100500,ref=99000,cross_data=cross("2026-10-09T12:00:00+00:00",-0.3,-8))
    r=classify_priced_in([pre],expected_btc_direction="POSITIVE",policy={"btc_material_move_pct":0.5,"dxy_material_change":0.1,"yield_material_change_bps":3})
    assert r["state"] in {"MOSTLY_PRICED","OVERPRICED"}

def test_priced_in_opposite():
    pre=snap("T-30M","2026-10-09T12:00:00+00:00",98000,ref=99000,cross_data=cross("2026-10-09T12:00:00+00:00",0.2,5))
    r=classify_priced_in([pre],expected_btc_direction="POSITIVE",policy={"btc_material_move_pct":0.5,"dxy_material_change":0.1,"yield_material_change_bps":3})
    assert r["state"]=="PRE_POSITIONED_OPPOSITE"

def test_priced_in_without_policy_is_unclear():
    assert classify_priced_in([],expected_btc_direction="POSITIVE",policy={})["state"]=="UNCLEAR"

def test_reaction_instant_and_positive_accepted():
    s5=snap("T+5M","2026-10-09T12:35:00+00:00",100700,tech="BULLISH_ACCEPTED",cross_data=cross("2026-10-09T12:35:00+00:00",-0.2,-5))
    s1=snap("T+1H","2026-10-09T13:30:00+00:00",101200,tech="BULLISH_ACCEPTED",cross_data=cross("2026-10-09T13:30:00+00:00",-0.3,-7))
    r=classify_reaction(event(True),[s5,s1],policy={"btc_material_move_pct":0.5,"dxy_material_change":0.1,"yield_material_change_bps":3})
    assert r["reaction_timing"]=="INSTANT"
    assert r["catalyst_state"]=="POSITIVE_CATALYST_ACCEPTED"

def test_reaction_fade_reversal():
    s5=snap("T+5M","2026-10-09T12:35:00+00:00",100700)
    s1=snap("T+1H","2026-10-09T13:30:00+00:00",99300,tech="BEARISH_ACCEPTED",cross_data=cross("2026-10-09T13:30:00+00:00",0.2,4))
    r=classify_reaction(event(True),[s5,s1],policy={"btc_material_move_pct":0.5,"dxy_material_change":0.1,"yield_material_change_bps":3})
    assert r["reaction_timing"]=="FADE_REVERSAL"
    assert r["catalyst_state"]=="POSITIVE_CATALYST_FAILED"

def test_negative_catalyst_absorbed():
    s1=snap("T+1H","2026-10-09T13:30:00+00:00",100800,friendly=False,tech="RECLAIMED",cross_data=cross("2026-10-09T13:30:00+00:00",-0.2,-4))
    r=classify_reaction(event(False),[s1],policy={"btc_material_move_pct":0.5,"dxy_material_change":0.1,"yield_material_change_bps":3})
    assert r["catalyst_state"]=="NEGATIVE_CATALYST_ABSORBED"

def test_no_reaction():
    s1=snap("T+1H","2026-10-09T13:30:00+00:00",100100,tech="NEUTRAL")
    r=classify_reaction(event(True),[s1],policy={"btc_material_move_pct":0.5})
    assert r["reaction_timing"]=="NO_REACTION"

def test_publish_is_immutable(tmp_path: Path):
    s=snap("T+5M","2026-10-09T12:35:00+00:00",100700)
    root=tmp_path/"spot_v4_weekly_macro_context_v1"
    a=publish_reaction_snapshot(s,state_root=root); b=publish_reaction_snapshot(s,state_root=root)
    assert a["created"] is True and b["created"] is False
    assert (root/"latest_reaction_snapshot.json").exists()

def test_legacy_namespace_rejected(tmp_path: Path):
    s=snap("T+5M","2026-10-09T12:35:00+00:00",100700)
    with pytest.raises(Exception,match="LEGACY_MACRO_NAMESPACE_FORBIDDEN"):
        publish_reaction_snapshot(s,state_root=tmp_path/"spot_v4_macro_context_v1")
