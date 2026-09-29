from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_research_page_keeps_legacy_sections_and_adds_evidence_control_center():
    html = (ROOT / 'spot_v4_web/static/research.html').read_text(encoding='utf-8')
    for text in ('Evidence Control Center', 'Needs Attention', 'Evidence Queue', 'A1 · Analytical Horizon', 'A2 · Actual Market Path', 'A3 · Expected Move PRECALIBRATION', 'Predicted vs Actual'):
        assert text in html
    assert 'READY_FOR_EVALUATION' in html
    assert 'Ready for Review' in html
    assert 'Auto Promotion' in html


def test_research_ui_consumes_evidence_api_and_does_not_decide_promotion():
    js = (ROOT / 'spot_v4_web/static/research.js').read_text(encoding='utf-8')
    assert 'fetch("/api/v2/research/evidence"' in js
    assert 'promotion_ready=false' in js
    assert 'promotion_ready=true' in js
    assert 'required_decisive != null' in js
    assert 'decisive_count) >=' not in js
    assert 'sample_count) >=' not in js


def test_research_evidence_filters_and_attention_are_present():
    html = (ROOT / 'spot_v4_web/static/research.html').read_text(encoding='utf-8')
    js = (ROOT / 'spot_v4_web/static/research.js').read_text(encoding='utf-8')
    for element_id in ('evidenceHealthFilter', 'evidenceMaturityFilter', 'evidenceScopeFilter', 'evidenceAttention', 'evidenceRows'):
        assert f'id="{element_id}"' in html
    assert 'technical_health === "BROKEN"' in js
    assert 'governance_state === "WAIT_DEPENDENCY"' in js
    assert 'governance_state === "READY_FOR_REVIEW"' in js


def test_research_refresh_pauses_when_hidden():
    js = (ROOT / 'spot_v4_web/static/research.js').read_text(encoding='utf-8')
    assert 'setInterval' not in js
    assert 'setTimeout' in js
    assert 'document.hidden' in js
    assert 'visibilitychange' in js
    assert 'pagehide' in js


def test_research_assets_are_version_bumped_for_e3():
    html = (ROOT / 'spot_v4_web/static/research.html').read_text(encoding='utf-8')
    assert '/static/app.css?v=10a30' in html
    assert '/static/research.js?v=10a30' in html
