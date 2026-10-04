from research import spot_v4_timing_advisor_v1 as m


def test_timing_advisor_has_no_trade_authority():
    assert m.SAFETY["entry_gate_authority"] is False
    assert m.SAFETY["ready_authority"] is False
    assert m.SAFETY["quality_ranking_authority"] is False
    assert m.SAFETY["candidate_drop_authority"] is False


def test_frozen_holdout_excludes_all_previous_symbols():
    assert not (set(m.FROZEN_HOLDOUT) & set(m.OLD_EXCLUDED))
    assert len(m.FROZEN_HOLDOUT) == 12
    assert len(set(m.FROZEN_HOLDOUT)) == 12


def test_summary_keeps_candidate_recall_and_tracks_regression():
    rows = [{
        "symbol": "XUSDT",
        "advisor_status": "EARLIER_WINDOW_ADVISED",
        "candidate_preserved": True,
        "lead_minutes_vs_baseline": 15.0,
        "entry_price_improvement_pct": 1.0,
        "baseline_outcome": {
            "TP1_first": True, "SL_first": False,
            "hit_plus_4": True, "hit_plus_10": False,
            "MFE_24h": 5.0, "MAE_24h": -1.0,
        },
        "advisory_outcome": {
            "TP1_first": False, "SL_first": True,
            "hit_plus_4": False, "hit_plus_10": False,
            "MFE_24h": 2.0, "MAE_24h": -3.0,
        },
    }]
    summary = m._summary(rows)
    assert summary["candidate_recall_pct"] == 100.0
    assert summary["earlier_advisory_count"] == 1
    assert summary["baseline_TP1_to_advisory_SL_regressions"] == ["XUSDT"]
