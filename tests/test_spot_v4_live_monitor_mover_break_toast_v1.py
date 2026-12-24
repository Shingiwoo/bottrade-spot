from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "spot_v4_web/static"


def test_main_page_loads_toast_script_once():
    html = (STATIC / "index.html").read_text(encoding="utf-8")
    assert html.count("/static/mover-break-toast.js?v=20261224-v2") == 1
    assert (STATIC / "mover-break-toast.js").is_file()


def test_toast_is_fixed_top_center_and_dismissible():
    css = (STATIC / "app.css").read_text(encoding="utf-8")
    assert ".mover-break-toasts {" in css
    assert "position: fixed;" in css
    assert "top: 18px;" in css
    assert "left: 50%;" in css
    assert "transform: translateX(-50%);" in css
    assert ".mover-break-close" in css


def test_toast_carries_own_styles_for_cached_app_css():
    js = (STATIC / "mover-break-toast.js").read_text(encoding="utf-8")
    assert "moverBreakToastStyles" in js
    assert "#moverBreakToasts{position:fixed;top:18px;left:50%" in js


def test_toast_uses_existing_endpoints_only():
    js = (STATIC / "mover-break-toast.js").read_text(encoding="utf-8")
    assert "/api/v2/market-movers/live?top_n=20" in js
    assert "/api/v2/resistance-break/" in js
    # No new data source, no trading authority, no auto-fetch loop burst.
    assert "binance.com" not in js
    assert "decision_authority" in js
    assert "MAX_TOASTS = 3" in js
    assert "MAX_SYMBOLS = 8" in js
    assert "REFRESH_MS = 60000" in js
    assert "sessionStorage" in js


def test_toast_only_fires_on_confirmed_break():
    js = (STATIC / "mover-break-toast.js").read_text(encoding="utf-8")
    assert "Number(breakData.broken_count || 0) <= 0" in js
    assert "informasi saja" in js
