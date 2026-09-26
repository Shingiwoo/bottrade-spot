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
