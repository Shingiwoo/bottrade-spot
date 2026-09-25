from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"screener_v33"/"spot_v4"/"expected_move_research_v1.py"
spec=importlib.util.spec_from_file_location("f2_model",P)
assert spec and spec.loader
m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m)

def fixture():
    return {
      "model":"SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1",
      "schema_version":"1.0.0",
      "identity":{"signal_id":"BSP-test","opportunity_id":"UO-test","generation_id":"UG-test","plan_hash":"p","symbol":"TESTUSDT"},
      "decision":{"lane":"FAST","decision_at":"2026-09-25T05:00:00Z","feature_cutoff_at":"2026-09-25T04:59:59Z","entry_reference":100.0},
      "authority":{"future_data_read":False,"outcome_source_read":False},
      "feature_snapshot_sha256":"a"*64,
      "candidate_stage_inputs":{"status":"COMPLETE","return_1h_pct":1.2,"return_4h_pct":3.0,"return_24h_pct":6.0,"volume_acceleration_1h":1.4},
      "relative_strength_vs_btc":{"status":"COMPLETE","rs_coin_minus_btc_pct":{"1h":0.8,"4h":1.7}},
      "structural_capacity":{
        "status":"PARTIAL","current_price":100.0,
        "prior_highs":{"24h":108.0,"7d":120.0,"30d":145.0,"1h_prior_20bar":106.0,"4h_prior_20bar":116.0},
        "room_pct":{"to_24h_high":8.0,"to_7d_high":20.0,"to_30d_high":45.0},
        "canonical_decision_liquidity":{"spread_pct":0.1,"quote_volume_24h":1000000},
      },
      "technical_smc":{"status":"COMPLETE","timeframes":{
        "15M":{"status":"COMPLETE","acceptance_inputs":{"ema13_acceptance_4_to_6_input":True},"volatility_inputs":{"recent_20bar_range_pct":5.0},"indicators":{"price_vs_ema13_pct":1.0,"price_vs_ema21_pct":1.2},"structure_inputs":{"higher_high_input":True,"higher_low_input":True,"bos_down_input":False}},
        "1H":{"status":"COMPLETE","volatility_inputs":{"recent_20bar_range_pct":14.0},"indicators":{"price_vs_ema13_pct":2.0,"price_vs_ema21_pct":2.5},"structure_inputs":{"higher_high_input":True,"higher_low_input":True,"bos_down_input":False}},
        "4H":{"status":"COMPLETE","volatility_inputs":{"recent_20bar_range_pct":32.0},"indicators":{"price_vs_ema13_pct":3.0,"price_vs_ema21_pct":4.0},"structure_inputs":{"higher_high_input":True,"higher_low_input":True,"bos_down_input":False}},
        "D1":{"status":"COMPLETE","volatility_inputs":{"recent_20bar_range_pct":80.0}},
      }},
    }

def test_precali_uses_f1_only_and_no_outcome():
    row=m.build_expected_move(fixture()); m.validate_expected_move(row)
    assert row["mode"]=="PRECALIBRATION"
    assert row["provenance"]["future_data_read"] is False
    assert row["provenance"]["outcome_source_read"] is False
    assert row["historical_calibration"]["a2_outcomes_used_for_prediction"] is False
    assert row["authority"]["decision_authority"]=="NONE"

def test_cases_derived_from_row_local_capacity_not_lane_band():
    row=m.build_expected_move(fixture())
    assert row["base_case_pct"]==9.5
    assert row["primary_case_pct"]==17.0
    assert row["stretch_case_pct"]==29.0
    assert row["capacity_evidence"]["d1_used_in_case_quantiles"] is False
    assert row["expected_window"]=="0-6H"

def test_lane_changes_window_not_capacity_cases():
    a=fixture(); b=fixture(); b["decision"]["lane"]="MEDIUM"
    ra=m.build_expected_move(a); rb=m.build_expected_move(b)
    assert (ra["base_case_pct"],ra["primary_case_pct"],ra["stretch_case_pct"]) == (rb["base_case_pct"],rb["primary_case_pct"],rb["stretch_case_pct"])
    assert ra["expected_window"] != rb["expected_window"]

def test_minimum_edge_floor_and_case_order():
    row=m.build_expected_move(fixture())
    assert row["minimum_edge_pct"]==4.0
    assert row["base_case_pct"]>=4.0
    assert row["base_case_pct"]<=row["primary_case_pct"]<=row["stretch_case_pct"]
    assert row["risk_adjusted_2r_recomputed"] is False

def test_future_or_outcome_tainted_f1_fails_closed():
    for key in ("future_data_read","outcome_source_read"):
        x=fixture(); x["authority"][key]=True
        try: m.build_expected_move(x)
        except ValueError: pass
        else: raise AssertionError(key)

def test_continuation_is_mechanical_and_uncalibrated():
    row=m.build_expected_move(fixture())
    assert row["continuation_capacity"]["calibrated"] is False
    assert row["continuation_capacity"]["state"] in {"STRONG","POSITIVE","MIXED","WEAK"}
    assert row["evidence_quality"] in {"MEDIUM","LOW"}
    assert row["evidence_quality_cap"]=="MEDIUM_UNTIL_H7_CALIBRATION"
