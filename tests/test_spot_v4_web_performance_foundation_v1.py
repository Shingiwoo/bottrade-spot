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
    assert '/static/performance.js?v=performance-p3-mobile-history-20261031-r1' in performance


def test_performance_p1_indonesian_filter_kpi_and_source_safety():
    from html.parser import HTMLParser

    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")

    class Check(HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids = {}
            self.select = None
            self.options = {}
            self.scope = []
            self.errors = []
        def handle_starttag(self, tag, attrs):
            attrs = dict(attrs)
            if "id" in attrs:
                if attrs["id"] in self.ids:
                    self.errors.append("Duplicate id: " + attrs["id"])
                self.ids[attrs["id"]] = tag
            if tag == "select":
                self.select = attrs.get("id")
                self.options[self.select] = []
            if tag == "option" and self.select:
                self.options[self.select].append(attrs.get("value"))
        def handle_endtag(self, tag):
            if tag == "select":
                self.select = None

    check = Check()
    check.feed(html)
    assert not check.errors, check.errors
    assert check.ids["period"] == "select"
    assert check.ids["filter"] == "select"
    assert check.ids["laneFilter"] == "select"
    assert check.options["period"] == ["all", "24", "168", "720"]
    assert check.options["laneFilter"] == ["all", "FAST", "MEDIUM", "SWING", "legacy"]
    assert check.options["filter"] == [
        "all", "active", "ready", "terminal",
        *["tp" + str(i) for i in range(1, 11)], "invalid"
    ]
    for key in ("total", "filled", "active", "terminal", "tp1"):
        assert check.ids[key] == "strong"
    assert len([k for k in ("total", "filled", "active", "terminal", "tp1") if k in check.ids]) == 5
    for text in (
        "Kinerja Sinyal", "Saring laporan", "Gaya Trading",
        "Entry terisi (PAPER)", "Status akhir (terminal)",
        "TP1 tercapai / entry terisi", "Bukan win rate real",
        "Laba/rugi terealisasi", "Belum tersedia",
        "Ringkasan dan riwayat mengikuti filter Periode, Status, dan Gaya Trading",
        "Statistik bukti di bawah mengikuti Periode saja",
    ):
        assert text in html, text
    assert "performance-p3-mobile-history-20261031-r1" in html
    assert html.count("<article") >= 6
    assert "font-size: 11px" in css.split("/* Performance P1:", 1)[1]
    assert ".performance-page .performance-controls" in css
    assert ".performance-page .metrics" in css
    assert "@media (max-width: 480px)" in css
    assert 'fetch("/api/v2/performance?" + performanceQuery().toString()' in js
    assert 'fetch("/api/v2/performance/evidence?period="' in js
    assert 'fetch("/api/v2/research/evidence"' in js
    assert 'status: $("filter").value || "all"' in js
    assert 'lane: $("laneFilter") ? $("laneFilter").value : "all"' in js
    assert 'String(summary.tp1_count || 0) + "/" + summary.filled' in js
    assert 'Number(summary.tp1_rate_pct || 0).toFixed(1)' in js
    assert "Hanya laporan, bukan izin transaksi" in js
    assert "scheduleRefresh();" in js
