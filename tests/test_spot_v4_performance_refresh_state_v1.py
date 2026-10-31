from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_performance_auto_refresh_preserves_selected_detail_state():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "let selectedSignalKey = null;" in js
    assert "function signalKey(s)" in js
    assert "function selectedSignal()" in js
    assert "const keep = selectedSignal();" in js
    assert "renderDetail(keep);" in js
    assert 'resetDetail("Sinyal yang dipilih tidak ada di halaman ini.")' in js


def test_performance_auto_refresh_preserves_scroll_position():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "const scrollX = window.scrollX;" in js
    assert "const scrollY = window.scrollY;" in js
    assert "window.scrollTo(scrollX, scrollY)" in js


def test_performance_table_refresh_is_atomic_not_progressive_clear():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "const fragment = document.createDocumentFragment();" in js
    assert "fragment.append(tr);" in js
    assert "history.replaceChildren(fragment);" in js


def test_auto_refresh_does_not_scroll_detail_into_view():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "function renderDetail(s, {scroll=false}={})" in js
    assert 'renderDetail(s, {scroll:true});' in js
    assert "renderDetail(keep);" in js


def test_refresh_guard_prevents_overlapping_fetches():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "let refreshInFlight = false;" in js
    assert "if (refreshInFlight || document.hidden) return;" in js
    assert "finally {" in js
    assert "refreshInFlight = false;" in js


def test_filter_and_period_are_not_reset_by_auto_refresh():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert 'period: $("period").value || "all"' in js
    assert 'status: $("filter").value || "all"' in js
    assert '.value = "all"' not in js


def test_performance_cache_key_is_bumped():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text()
    assert "/static/performance.js?v=performance-p3-mobile-history-20261031-r1" in html
