"""P1 source-only safety checks for preserved Live root navigation and hierarchy."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "spot_v4_web/static/index.html"
JS = ROOT / "spot_v4_web/static/app.js"
CSS = ROOT / "spot_v4_web/static/app.css"


def test_p1_existing_routes_are_in_single_accessible_menu():
    html = HTML.read_text(encoding="utf-8")
    nav = html.split('id="navMenu"', 1)[1].split("</details>", 1)[0]
    for href in ("/", "/sonar-v2", "/observation", "/performance", "/sonar", "/capital-rotation", "/research"):
        assert nav.count(f'href="{href}"') == 1
    assert 'id="navMenuTrigger"' in nav
    assert 'aria-expanded="false"' in nav
    assert nav.count('class="page-tabs nav-menu-links"') == 1
    for selector in ("refreshBtn", "copyTopBtn", "glossaryBtn"):
        assert html.count(f'id="{selector}"') == 1


def test_p1_v4_movers_once_in_ops_row_before_primary_and_board():
    html = HTML.read_text(encoding="utf-8")
    assert html.index('class="alert-focused-grid ops-trio"') < html.index('class="panel mover-panel"')
    assert html.index('class="panel mover-panel"') < html.index('id="primary4Grid"')
    assert html.index('id="primary4Grid"') < html.index('class="panel comparison-panel trade-decision-panel"')
    assert html.index('class="panel comparison-panel trade-decision-panel"') < html.index('class="panel comparison-panel rotation-source-panel"')
    assert html.count('class="panel mover-panel"') == 1
    assert html.index('class="panel comparison-panel rotation-source-panel"') < html.index('<h2>Open PAPER Positions</h2>')
    ids = re.findall(r'\bid="([^"]+)"', html)
    assert len(ids) == len(set(ids)), "Duplicated operator element IDs"
    for selector in (
        "btcRefPrice", "usdtRef", "marketFreshnessCompact", "bsFreshnessCompact", "activeCount",
        "liveAlertBanner", "customSignalRows", "focusedPositionRows", "focusedPositionAddBtn",
        "primary4Grid", "reconciliationGroupRows", "quickLensStatus",
        "windowMacroState", "windowMacroEventRisk", "windowMacroFreshness", "windowMacroNextEvent",
        "decisionBoardRows", "decisionBoardStatus", "gainerRows", "loserRows", "gainerCopyAll", "loserCopyAll",
        "rotationSourceStatus", "activeRows",
    ):
        assert html.count(f'id="{selector}"') == 1, selector
    for horizon in ("1h", "4h", "24h"):
        assert f'data-mover-window="{horizon}"' in html


def test_p1_menu_closes_with_escape_outside_and_restores_focus():
    js = JS.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    assert 'navMenu?.addEventListener("toggle"' in js
    assert 'navMenuTrigger?.setAttribute("aria-expanded"' in js
    assert 'navMenu.contains(event.target)' in js
    assert 'event.key === "Escape"' in js
    assert 'navMenuTrigger?.focus()' in js
    assert '.nav-menu .page-tabs' in css
    assert 'max-height: min(70vh, 470px)' in css
