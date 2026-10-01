from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_live_monitor_v2_is_separate_simple_page():
    html = (ROOT / "spot_v4_web/static/live-v2.html").read_text(encoding="utf-8")
    assert "<h1>Live Monitor V2</h1>" in html
    assert "External Radar" in html
    assert "Source Health" in html
    assert "Recent External Events" in html
    assert "/static/live-v2-base.css?v=5a890" in html
    assert "decision_authority" in html
    assert "execution_effect" in html


def test_live_monitor_v2_routes_are_read_only():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert '@app.get("/live-v2")' in app
    assert '@app.get("/api/v2/external-intel")' in app
    assert '"presentation_only": True' in app
    assert '"market_fetch": False' in app


def test_navigation_exposes_live_monitor_v2():
    for name in ("index.html", "observation.html", "performance.html", "sonar.html", "research.html"):
        html = (ROOT / "spot_v4_web/static" / name).read_text(encoding="utf-8")
        assert 'href="/live-v2">Live Monitor V2</a>' in html
