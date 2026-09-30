from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_false_negative_observation_route_and_fail_closed_contract_are_present():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/observation/false-negative")' in text
    assert "SPOT_V4_WEB_FALSE_NEGATIVE_OBSERVATION_V1" in text
    assert "FALSE_NEGATIVE_AUTHORITY_VIOLATION" in text
    assert "FALSE_NEGATIVE_AUTOMATIC_PROMOTION_VIOLATION" in text
    assert "FALSE_NEGATIVE_OUTCOME_FEEDBACK_VIOLATION" in text
    assert '"market_fetch": False' in text
    assert '"decision_authority": "NONE"' in text


def test_false_negative_outcome_is_horizon_snapshot_based():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert '"120m": "snapshot_120m"' in text
    assert '"360m": "snapshot_360m"' in text
    assert '"720m": "snapshot_720m"' in text
    assert 'if mfe >= 10:' in text
    assert 'return "HIT_10"' in text
    assert 'if mfe >= 4:' in text
    assert 'return "HIT_4"' in text
    assert 'return "NO_4_HIT"' in text
    assert 'return "PENDING"' in text


def test_observation_page_splits_post_exit_and_fast_false_negative_planes():
    html = (ROOT / "spot_v4_web/static/observation.html").read_text(encoding="utf-8")
    for value in (
        "Post-Exit Observation",
        "FAST False-Negative Observation",
        "False-Negative Queue",
        'id="fnLaneFilter"',
        'id="fnClassFilter"',
        'id="fnBtcFilter"',
        'id="fnHorizonFilter"',
        'id="fnOutcomeFilter"',
    ):
        assert value in html


def test_btc_regime_gap_is_explicit_and_not_backfilled_from_current_market():
    html = (ROOT / "spot_v4_web/static/observation.html").read_text(encoding="utf-8")
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert "NOT_RECORDED_IN_SOURCE_V1" in html
    assert '"btc_regime": None' in app
    assert '"btc_regime_available": False' in app
    assert '"btc_regime_status": "NOT_RECORDED_IN_SOURCE_V1"' in app
    assert "current BTC" not in app


def test_observation_ui_consumes_false_negative_and_registry_read_models_only():
    js = (ROOT / "spot_v4_web/static/observation.js").read_text(encoding="utf-8")
    assert "/api/v2/observation/false-negative" in js
    assert "/api/v2/research/evidence" in js
    assert "Promise.allSettled" in js
    assert 'startsWith("FAST_FALSE_NEGATIVE_")' in js
    assert "sample_count) >=" not in js
    assert "mature_count) >=" not in js
    assert "automatic_promotion" not in js
    assert "setInterval" not in js


def test_observation_assets_are_versioned_for_e5():
    html = (ROOT / "spot_v4_web/static/observation.html").read_text(encoding="utf-8")
    assert "/static/app.css?v=10a50" in html
    assert "/static/observation.js?v=10b3" in html
