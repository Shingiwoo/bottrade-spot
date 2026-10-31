from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v2_routes_and_cache_contract():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/observation")' in text
    assert '@app.get("/api/v2/performance")' in text
    assert "def _snapshot_cached()" in text
    assert "GZipMiddleware" in text
    assert 'public, max-age=31536000, immutable' in text


def test_observation_uses_v2_endpoint():
    text = (ROOT / "spot_v4_web/static/observation.js").read_text(encoding="utf-8")
    assert "/api/v2/observation" in text
    assert 'fetch("/api/latest"' not in text
    assert "payload.pagination" in text


def test_performance_uses_v2_endpoint_and_pagination():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    assert "/api/v2/performance" in js
    assert 'fetch("/api/latest"' not in js
    assert 'id="perfPrev"' in html
    assert 'id="perfNext"' in html
    assert "payload.pagination" in js


def test_health_reuses_validated_generation_cache():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    section = text.split('@app.get("/health")', 1)[1]
    assert "result = _snapshot_cached()" in section
    assert "result = snapshot(RESEARCH, DISCOVERY)" not in section


def test_observation_and_performance_pause_refresh_when_hidden():
    for name in ("observation.js", "performance.js"):
        text = (ROOT / "spot_v4_web/static" / name).read_text(encoding="utf-8")
        assert "setInterval" not in text
        assert "refreshTimer" in text
        assert "setTimeout" in text
        assert "clearTimeout" in text
        assert "document.hidden" in text
        assert 'addEventListener("visibilitychange"' in text
        assert 'addEventListener("pagehide"' in text


def test_refresh_asset_versions_are_bumped_for_immutable_cache():
    observation = (ROOT / "spot_v4_web/static/observation.html").read_text(encoding="utf-8")
    performance = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    assert '/static/observation.js?v=10b4' in observation
    assert '/static/performance.js?v=performance-p1-id-20261031-r1' in performance
