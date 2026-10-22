from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sonar_page_adds_decision_coverage_and_fast_evidence_panels():
    html = (ROOT / "spot_v4_web/static/sonar.html").read_text(encoding="utf-8")
    for text in (
        "FAST Decision Coverage",
        "Action distribution",
        "FAST evidence readiness",
        "Registered Episodes",
        "Actionable Registered",
        "Actionable Resolved 180m",
        "Pending 180m",
    ):
        assert text in html


def test_sonar_ui_consumes_registry_and_existing_decision_forward_summary():
    js = (ROOT / "spot_v4_web/static/sonar.js").read_text(encoding="utf-8")
    assert 'payload.fast_evidence?.status === "AVAILABLE"' in js
    assert "payload?.summary?.decision_forward" in js
    assert 'startsWith("FAST_")' in js
    for action in (
        "DIRECT_ENTRY",
        "BREAKOUT_CONFIRMATION",
        "WAIT_RETEST",
        "WAIT_RECLAIM",
        "WAIT_PULLBACK",
        "CHASE",
        "INVALID",
    ):
        assert f'"{action}"' in js


def test_sonar_evidence_readiness_is_render_only_not_recalculated():
    js = (ROOT / "spot_v4_web/static/sonar.js").read_text(encoding="utf-8")
    assert "row.review_ready === true" in js
    assert "row.promotion_ready === true" in js
    assert "sample_count) >=" not in js
    assert "decisive_count) >=" not in js
    assert "mature_count) >=" not in js
    assert "automatic_promotion" not in js


def test_sonar_pending_is_descriptive_cohort_arithmetic_only():
    js = (ROOT / "spot_v4_web/static/sonar.js").read_text(encoding="utf-8")
    assert "Math.max(0, actionable - resolved)" in js
    assert "Actionable Registered" in (ROOT / "spot_v4_web/static/sonar.html").read_text(encoding="utf-8")
    assert "eligible" not in (ROOT / "spot_v4_web/static/sonar.html").read_text(encoding="utf-8").lower()


def test_sonar_assets_are_versioned_for_e4():
    html = (ROOT / "spot_v4_web/static/sonar.html").read_text(encoding="utf-8")
    assert "/static/app.css?v=10a40" in html
    assert "/static/sonar.js?v=sonar-backend-fast-20261023" in html
