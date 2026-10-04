from research import spot_v4_timing_advisor_v2 as m


def test_v2_has_no_trade_or_geometry_authority():
    assert m.SAFETY["entry_gate_authority"] is False
    assert m.SAFETY["ready_authority"] is False
    assert m.SAFETY["quality_ranking_authority"] is False
    assert m.SAFETY["candidate_drop_authority"] is False
    assert m.SAFETY["frozen_geometry_replacement"] is False


def test_v2_fresh_holdout_is_unique_and_not_previously_seen():
    assert len(m.FROZEN_HOLDOUT) == 12
    assert len(set(m.FROZEN_HOLDOUT)) == 12
    assert not (set(m.FROZEN_HOLDOUT) & set(m.OLD_EXCLUDED))


def test_v2_summary_tracks_tp1_to_sl_regression():
    rows=[{
      "symbol":"XUSDT","advisor_status":"EARLIER_WINDOW_ADVISED",
      "stable_plan_found":True,"candidate_preserved":True,
      "lead_minutes_vs_baseline":10.0,"entry_price_improvement_pct":1.0,
      "baseline_outcome":{"TP1_first":True,"SL_first":False,"hit_plus_4":True,"hit_plus_10":False,"MFE_24h":5.0,"MAE_24h":-1.0},
      "advisory_outcome":{"TP1_first":False,"SL_first":True,"hit_plus_4":False,"hit_plus_10":False,"MFE_24h":2.0,"MAE_24h":-3.0}
    }]
    s=m._summary(rows)
    assert s["candidate_recall_pct"] == 100.0
    assert s["stable_plan_found_pct"] == 100.0
    assert s["baseline_TP1_to_advisory_SL_regressions"] == ["XUSDT"]
