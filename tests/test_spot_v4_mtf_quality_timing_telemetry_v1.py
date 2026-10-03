from research import mtf_quality_timing_telemetry_v1 as m

def test_preregistered_telemetry_never_has_ready_authority():
    assert m.MODEL == "SPOT_V4_MTF_QUALITY_TIMING_TELEMETRY_V1"
    assert m.base.SAFETY["ready_mutation"] is False

def test_holdout_selection_is_deterministic_and_excludes_legacy():
    d={"rows":[
      {"symbol":"AAAUSDT","owner_plans":[{"decision_at":"2026-01-01T00:00:00Z","entry_price":1,"invalidation_price":.9,"targets":[{"price":1.1}]}]},
      {"symbol":"BBBUSDT","owner_plans":[{"decision_at":"2026-01-01T00:00:00Z","entry_price":1,"invalidation_price":.9,"targets":[{"price":1.1}]}]},
      {"symbol":"OPNUSDT","owner_plans":[{"decision_at":"2026-01-01T00:00:00Z","entry_price":1,"invalidation_price":.9,"targets":[{"price":1.1}]}]}
    ]}
    assert m._plan_symbols(d) == m._plan_symbols(d)
    assert "OPNUSDT" not in m._plan_symbols(d)
    assert set(m._plan_symbols(d)) == {"AAAUSDT","BBBUSDT"}

def test_summary_preserves_candidate_recall():
    rows=[{"candidate_preserved":True,"source":"FALLBACK_FROZEN_BASELINE",
           "advisory_lead_minutes_vs_baseline":0,"entry_price_improvement_pct":0,
           "TP1_first":False,"SL_first":True,"hit_plus_4":False,"hit_plus_10":False,
           "MFE_24h":2,"MAE_24h":-1,"baseline_telemetry":{"score":0}}]
    s=m._summary(rows)
    assert s["candidate_recall_pct"] == 100.0
    assert s["fallback_count"] == 1
