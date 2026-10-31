from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_performance_evidence_route_is_read_only_and_cohort_separated():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/performance/evidence")' in text
    assert "SPOT_V4_WEB_PERFORMANCE_EVIDENCE_V1" in text
    assert "POST_ACTIVATION_CANONICAL_SIGNAL_DEV" in text
    assert "A2_CANONICAL_READY_RESEARCH_OUTCOME_INDEPENDENT_OF_EXIT" in text
    assert '"decision_authority": "NONE"' in text
    assert '"market_fetch": False' in text
    assert '"automatic_promotion": False' in text
    assert '"cohort_mixing": False' in text


def test_lane_metric_contract_keeps_pre_tp1_separate_from_decisive():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    # Economic terminal truth takes precedence over presentation status,
    # with historical position_state as an explicit backwards-compatible fallback.
    assert '(row.get("economic_position_state") or row.get("position_state")) == "CLOSED_INVALID"' in text
    assert 'row.get("position_state") == "CLOSED_PRE_TP1_FAILURE"' in text
    assert "decisive = tp1_plus + invalid_before_tp1" in text
    assert '"pre_tp1_failure": pre_tp1_failure' in text


def test_macro_regime_breakdown_uses_persisted_signal_dev_field():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert 'row.get("macro_regime")' in text
    assert '"macro_regime": regime' in text


def test_performance_page_has_lane_regime_horizon_and_registry_sections():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    for value in (
        "Lane Performance Evidence",
        "BTC / USDT.D Regime Breakdown",
        "A2 Multi-Horizon MFE / MAE",
        "Performance Evidence Readiness",
        'id="lanePerformanceRows"',
        'id="regimePerformanceRows"',
        'id="horizonPerformanceRows"',
        'id="performanceEvidenceCards"',
    ):
        assert value in html


def test_performance_ui_consumes_server_evidence_without_threshold_decisions():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    assert "/api/v2/performance/evidence" in js
    assert "/api/v2/research/evidence" in js
    assert "Promise.allSettled" in js
    assert '"A2_MULTI_HORIZON_OUTCOME"' in js
    assert '"R4_FORWARD_OUTCOME"' in js
    assert '"R4_1_TARGET_PROFILE"' in js
    assert '"R5_FORWARD_PROMOTION_COHORT"' in js
    assert "sample_count) >=" not in js
    assert "decisive_count) >=" not in js
    assert "automatic_promotion" not in js
    assert "setInterval" not in js


def test_performance_assets_are_versioned_for_e6():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    assert "/static/app.css?v=performance-p2-lanes-20261031-r1" in html
    assert "/static/performance.js?v=performance-p2-lanes-20261031-r1" in html
