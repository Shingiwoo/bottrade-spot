from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sonar_api_routes_are_read_only_and_paginated():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/sonar")' in text
    assert '@app.get("/api/v2/sonar/{symbol}")' in text
    assert "def _sonar_snapshot_cached()" in text
    assert '"presentation_only": True' in text
    assert '"market_fetch": False' in text
    assert "_page(projected, page, page_size)" in text


def test_sonar_list_projection_excludes_full_evidence_blob():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    section = text.split("def _sonar_row_projection", 1)[1].split("def _unavailable_response", 1)[0]
    assert '"sonar_pulse_label"' in section
    assert '"attention_score"' in section
    assert '"gainer_rank_delta_1h"' in section
    assert '"evidence_flags"' not in section


def test_sonar_page_route_nav_and_lightweight_refresh_contract():
    app_text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/sonar.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/sonar.js").read_text(encoding="utf-8")
    assert '@app.get("/sonar")' in app_text
    assert 'href="/sonar"' in html
    assert "/api/v2/sonar?" in js
    assert "/api/v2/sonar/" in js
    assert "document.hidden" in js
    assert "visibilitychange" in js
    assert "setInterval" not in js
    assert "setTimeout(load, 30000)" in js
    assert "replaceChildren" in js
    assert "chart" not in js.lower()


def test_all_primary_pages_link_to_sonar():
    for name in ("index.html", "observation.html", "performance.html", "research.html"):
        text = (ROOT / "spot_v4_web/static" / name).read_text(encoding="utf-8")
        assert 'href="/sonar">Sonar</a>' in text
        assert "$1" not in text
        assert "$2" not in text


def test_live_monitor_embeds_top8_sonar_watch_next_to_reflowed_metrics():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")

    assert 'class="live-summary-grid"' in html
    assert 'id="liveSonarRows"' in html
    assert 'id="liveSonarStatus"' in html
    assert "Sonar · Current Pulse Top 8" in html

    for metric_id in (
        "captured", "universe", "stage1", "stage2",
        "flowpool", "topn", "activeCount", "observationCount",
    ):
        assert f'id="{metric_id}"' in html

    assert "/api/v2/sonar?page=1&page_size=25&state=all&min_score=0&pulse_only=true" in js
    assert "Number(row?.sonar_pulse_count || 0) > 0" in js
    assert ".slice(0, 8)" in js
    assert "Number(b.sonar_pulse_count || 0) - Number(a.sonar_pulse_count || 0)" in js
    assert "Number(b.attention_score || 0) - Number(a.attention_score || 0)" in js
    assert "liveSonarSeenMs(b) - liveSonarSeenMs(a)" in js
    assert "void loadLiveSonarWatch();" in js

    assert ".live-summary-grid" in css
    assert ".live-metrics" in css
    assert ".live-sonar-card" in css
    assert ".live-sonar-row" in css


def test_live_monitor_sonar_is_x1_plus_not_x4_gate_and_assets_are_versioned():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")

    assert 'pulse_only=true' in js
    assert "sonar_pulse_count || 0) > 0" in js
    assert "sonar_pulse_count || 0) >= 4" not in js
    assert "/static/app.js?v=10a25" in html
    assert "/static/app.css?v=10a24" in html


def test_live_metric_cards_are_center_aligned():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert ".live-metrics article {" in css
    section = css.split(".live-metrics article {", 1)[1].split("}", 1)[0]
    assert "justify-content: center;" in section
    assert "align-items: center;" in section
    assert "text-align: center;" in section
    assert "gap: 4px;" in section
    assert ".live-metrics article > span" in css
    assert ".live-metrics article > strong" in css
    assert "/static/app.css?v=10a24" in html


def test_sonar_metrics_use_explicit_causal_forward_semantics():
    html = (ROOT / "spot_v4_web/static/sonar.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/sonar.js").read_text(encoding="utf-8")
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert "Forward Samples" not in html
    for label in (
        "Pulse Registrations",
        "Unique Opportunities",
        "Decision Samples",
        "Resolved 180m",
        "Current Calibration",
    ):
        assert label in html
    assert "forward_v2_latest.json" in app
    assert "summary_latest.json" in app
    assert "forward_legacy" in app
    assert "pulse_registrations" in js
    assert "unique_opportunities" in js
    assert "registered_episodes" in js
