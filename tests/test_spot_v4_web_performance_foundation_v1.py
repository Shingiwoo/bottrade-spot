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
