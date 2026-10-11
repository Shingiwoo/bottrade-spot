from pathlib import Path

import spot_v4_web.app as web


def _signal(symbol, decision_at, fill_at, lane="FAST", *, terminal=False, tp=0, state="OPEN"):
    return {
        "symbol": symbol,
        "decision_at": decision_at,
        "fill_at": fill_at,
        "lane": lane,
        "terminal": terminal,
        "highest_tp_hit": tp,
        # Execution TP1 authority is explicit; a ladder's highest target alone
        # cannot serve as an execution hit in the economic performance model.
        "execution_tp1_hit": tp >= 1 and fill_at is not None,
        "position_state": state,
        "lifecycle_state": "TP1_HIT" if tp else "OPEN",
    }


def test_performance_24_is_wib_calendar_fill_cohort_not_rolling_decision():
    source = {
        "ui": {"source_evaluated_at": "2026-10-01T15:22:00Z"},
        "signal_history": [
            _signal("TRBUSDT", "2026-09-29T23:55:34Z", "2026-09-30T17:41:00Z"),
            _signal("OLDUSDT", "2026-09-30T15:00:00Z", "2026-09-30T16:59:59Z"),
            _signal("NOFILLUSDT", "2026-10-01T01:00:00Z", None),
            _signal("NEXTUSDT", "2026-10-01T16:00:00Z", "2026-10-01T17:00:00Z"),
        ],
    }
    rows = web._performance_period_rows(source, "24")
    assert [row["symbol"] for row in rows] == ["TRBUSDT"]
    meta = web._performance_period_metadata(source, "24")
    assert meta["mode"] == "CALENDAR_WIB"
    assert meta["cohort_basis"] == "FILL_AT"
    assert meta["start_wib"].startswith("2026-10-01T00:00:00+07:00")
    assert meta["end_wib_exclusive"].startswith("2026-10-02T00:00:00+07:00")


def test_performance_summary_uses_period_status_and_lane_filtered_cohort(monkeypatch):
    source = {
        "activation_watermark": "2026-09-23T00:00:00Z",
        "ui": {"source_evaluated_at": "2026-10-01T15:22:00Z"},
        "signal_history": [
            _signal("TRBUSDT", "2026-09-29T23:55:34Z", "2026-09-30T17:41:00Z", "FAST", terminal=True, tp=0, state="CLOSED_PRE_TP1_FAILURE"),
            _signal("WINUSDT", "2026-09-30T23:24:36Z", "2026-10-01T03:25:00Z", "FAST", terminal=True, tp=2, state="CLOSED_TP1"),
            _signal("MEDUSDT", "2026-10-01T01:00:00Z", "2026-10-01T02:00:00Z", "MEDIUM", terminal=True, tp=1, state="CLOSED_TP1"),
        ],
    }
    monkeypatch.setattr(web, "_snapshot_cached", lambda: source)
    result = web.performance_latest(period="24", status="all", lane="FAST", page=1, page_size=25)
    assert result["summary"]["scope"] == "FILTERED_COHORT"
    assert result["summary"]["total"] == 2
    assert result["summary"]["filled"] == 2
    assert result["summary"]["terminal"] == 2
    assert result["summary"]["tp1_count"] == 1
    assert result["summary"]["tp1_rate_pct"] == 50.0
    assert {row["symbol"] for row in result["rows"]} == {"TRBUSDT", "WINUSDT"}


def test_observation_summary_follows_post_exit_filters(monkeypatch):
    source = {
        "ui": {"source_evaluated_at": "2026-10-01T15:22:00Z", "observation_active_count": 9},
        "observation_active_signals": [],
        "observation_monitoring": [
            {"symbol": "A", "lane": "FAST", "position_state": "CLOSED_TP1", "position_closed_at": "2026-10-01T14:00:00Z", "highest_tp_hit": 2},
            {"symbol": "B", "lane": "FAST", "position_state": "CLOSED_PRE_TP1_FAILURE", "position_closed_at": "2026-10-01T13:00:00Z", "highest_tp_hit": 0},
            {"symbol": "C", "lane": "MEDIUM", "position_state": "CLOSED_TP1", "position_closed_at": "2026-10-01T14:30:00Z", "highest_tp_hit": 3},
        ],
    }
    monkeypatch.setattr(web, "_snapshot_cached", lambda: source)
    result = web.observation_latest(lane="FAST", state="CLOSED_TP1", age="all", counterfactual="all")
    assert result["summary"]["observation_active"] == 9
    assert result["summary"]["observation_active_scope"] == "GLOBAL_SIGNAL_DEV"
    assert result["summary"]["scope"] == "FILTERED_POST_EXIT_ROWS"
    assert result["summary"]["monitoring_rows"] == 1
    assert result["summary"]["closed_tp1"] == 1
    assert result["summary"]["closed_pre_tp1"] == 0
    assert result["summary"]["counterfactual_tp2_plus"] == 1


def test_false_negative_summary_follows_same_filtered_rows(monkeypatch):
    source = {
        "model": "SPOT_V4_FAST_MARKET_MOVER_FALSE_NEGATIVE_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-10-01T15:00:00Z",
        "rows": [
            {"symbol": "A", "classification": "WAIT_RETEST", "registered_at": "2026-10-01T10:00:00Z", "resolved_360m": True, "snapshot_360m": {"mfe_pct": 7.0, "mae_pct": -1.0}},
            {"symbol": "B", "classification": "WAIT_RETEST", "registered_at": "2026-10-01T11:00:00Z", "resolved_360m": True, "snapshot_360m": {"mfe_pct": 3.0, "mae_pct": -2.0}},
            {"symbol": "C", "classification": "INVALID", "registered_at": "2026-10-01T12:00:00Z", "resolved_360m": True, "snapshot_360m": {"mfe_pct": 12.0, "mae_pct": -3.0}},
        ],
    }
    monkeypatch.setattr(web, "_false_negative_snapshot_cached", lambda: source)
    result = web.observation_false_negative_latest(classification="WAIT_RETEST", horizon="360m", outcome="all", page=1, page_size=25)
    summary = result["summary"]
    assert summary["scope"] == "FILTERED_FALSE_NEGATIVE_ROWS"
    assert summary["registered"] == 2
    assert summary["resolved"] == 2
    assert summary["horizon"]["hit_4pct"] == 1
    assert summary["horizon"]["hit_4pct_rate"] == 50.0
    assert summary["horizon"]["hit_6pct_rate"] == 50.0
    assert summary["horizon"]["hit_8pct_rate"] == 0.0
    assert summary["classification_counts"] == {"WAIT_RETEST": 2}


def test_research_comparison_summary_uses_same_lane_and_maturity_filters():
    js = Path("spot_v4_web/static/research.js").read_text(encoding="utf-8")
    html = Path("spot_v4_web/static/research.html").read_text(encoding="utf-8")
    assert "function filteredComparisonCohort()" in js
    assert "const cohort = filteredComparisonCohort();" in js
    assert "Filtered mature cohort · sebelum row limit" in js
    assert "Evidence Items (global)" in html
    assert "Ringkasan di bawah mengikuti filter Lane + Maturity" in html
