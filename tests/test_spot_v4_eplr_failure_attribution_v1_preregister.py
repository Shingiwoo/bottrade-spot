from pathlib import Path
import importlib.util,sys
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research/spot_v4_eplr_failure_attribution_v1_preregister.py"
spec=importlib.util.spec_from_file_location("d",P); M=importlib.util.module_from_spec(spec); sys.modules[spec.name]=M; spec.loader.exec_module(M)
TC=ROOT/"research/fixtures/spot_v4_strategy_matrix_eplr_plan_outcome_bridge_v1_preregister.json"
V31=ROOT/"research/fixtures/spot_v4_p2_v3_1_point_in_time_full_plan_dataset_v1.json"
def result(): return M.build(TC,V31,"2026-09-20T05:15:00Z")
def test_exact_admissible_freeze():
 r=result(); assert r["row_count"]==10; assert len({x["entry_plan_id"] for x in r["rows"]})==10; assert all(x["entry_plan_id"].startswith("EPLR-") for x in r["rows"])
def test_no_outcome_before_recovery_open():
 r=result(); assert r["outcome_source_read"] is False; assert r["market_outcome_read"] is False; assert all(M.forbidden_outcome_key(x) is None for x in r["rows"])
def test_existing_forensic_policy_reused():
 p=M.POLICY; assert p["post_stop_lookahead_hours"]==48.0; assert p["direction_recovery_floor_pct"]==2.0; assert p["stop_then_original_tp1_class"]=="REPAIR_LATE_OR_TIGHT_EXECUTION"; assert p["stop_incomplete_window_class"]=="UNRESOLVED_DIRECTION_OR_EXECUTION"
def test_no_v11_backfill_or_promotion():
 p=M.POLICY; assert p["early_setup_v1_1_historical_backfill_allowed"] is False; assert p["classifier_promotion_allowed"] is False; assert p["production_repair_allowed"] is False
def test_causal_features_present():
 r=result(); assert all("causal_features" in x for x in r["rows"]); assert all(x["causal_features"]["latest_closed_5m_above_ema13"] is not None for x in r["rows"])
