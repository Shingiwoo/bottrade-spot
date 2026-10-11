"""V4 P1 presentation-only acceptance. Movers remain observational."""
import json
import subprocess
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = ROOT / "spot_v4_web/static/index.html"
JS = ROOT / "spot_v4_web/static/app.js"
CSS = ROOT / "spot_v4_web/static/app.css"


class _Tree(HTMLParser):
    def __init__(self):
        super().__init__()
        self.stack = []
        self.items = []
        self.ids = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        ident = a.get("id")
        if ident:
            self.ids.append(ident)
        if tag not in {"meta", "link", "img", "input", "br", "hr", "source", "area"}:
            self.stack.append((tag, a))
        if a.get("class", "").split() == ["panel", "mover-panel"]:
            self.items.append({
                "parent": [item[1].get("class", "") for item in self.stack[:-1]],
                "id": ident,
            })

    def handle_endtag(self, tag):
        if self.stack and self.stack[-1][0] == tag:
            self.stack.pop()


def test_v4_unique_mover_within_three_panel_row_and_preserved_green_areas():
    html = HTML.read_text(encoding="utf-8")
    p = _Tree()
    p.feed(html)
    assert len(p.items) == 1, p.items
    assert "alert-focused-grid ops-trio" in p.items[0]["parent"]
    assert len(p.ids) == len(set(p.ids)), "No duplicated control IDs"
    must = (
        "customSignalRows", "liveAlertBanner", "focusedPositionRows", "focusedPositionAddBtn",
        "gainerRows", "loserRows", "gainerCopyAll", "loserCopyAll",
        "primary4Grid", "reconciliationGroupRows", "decisionBoardRows",
        "rotationSourceStatus", "activeRows", "btcRefPrice", "usdtRef",
        "windowMacroState", "windowMacroEventRisk",
    )
    assert all(p.ids.count(k) == 1 for k in must)
    assert (html.index('class="panel custom-signal-panel"')
            < html.index('class="panel focused-position-panel"')
            < html.index('class="panel mover-panel"')
            < html.index('id="primary4Grid"')
            < html.index('class="panel comparison-panel trade-decision-panel"')
            < html.index('class="panel comparison-panel rotation-source-panel"')
            < html.index("<h2>Open PAPER Positions</h2>"))


def test_v4_source_horizons_and_responsive_local_scroll():
    html = HTML.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    js = JS.read_text(encoding="utf-8")
    assert html.count('class="panel mover-panel"') == 1
    for horizon in ("1h", "4h", "24h"):
        assert html.count(f'data-mover-window="{horizon}"') == 1
    assert "change_1h_pct" in js and "change_4h_pct" in js and "change_24h_pct" in js
    assert "movers.windows?.[windowName]" in js
    assert 'renderMoverSide(selected.gainers, "gainer"' in js
    assert 'renderMoverSide(selected.losers, "loser"' in js
    assert "const visible = (rows || []).slice(0, 10)" in js
    assert "grid-template-columns: minmax(0, 1fr) minmax(0, 1fr) minmax(0, 1.3fr)" in css
    assert "@media (max-width: 1159px)" in css
    assert ".ops-trio .mover-card .table-wrap" in css
    assert "overflow-x: auto;" in css
    assert "PAPER" in html and "Observational only" in html


def test_v4_mover_copy_all_uses_visible_window_with_no_false_success():
    js = JS.read_text(encoding="utf-8")
    snippet = "async function copyMoverSymbols" + js.split(
        "async function copyMoverSymbols", 1
    )[1].split("function renderMarketMovers", 1)[0]
    script = """
const copyCoinSymbol=s=>String(s||"").trim().toUpperCase();
const toast=[];
const showToast=s=>toast.push(s);
let writes=[],manual=[];
let navigator={clipboard:{writeText:async s=>{writes.push(s);}}};
const window={prompt:(msg,s)=>manual.push({msg,s})};
""" + snippet + """
(async()=>{
 const eleven=Array.from({length:11},(_,i)=>"COIN"+i+"USDT");
 const success=await copyMoverSymbols(eleven,"Top Gainers 1H");
 navigator.clipboard.writeText=async()=>{throw Error("DENIED");};
 const failed=await copyMoverSymbols(["LOSS1USDT","LOSS2USDT"],"Top Losers 4H");
 const empty=await copyMoverSymbols([],"Top Gainers 24H");
 console.log(JSON.stringify({success,failed,empty,writes,manual,toast}));
})().catch(e=>{throw e;});
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["success"] is True and data["failed"] is False and data["empty"] is False
    assert data["writes"][0].split("\n") == [f"COIN{i}USDT" for i in range(10)]
    assert len(data["manual"]) == 1
    assert data["manual"][0]["s"] == "LOSS1USDT\nLOSS2USDT"
    assert len(data["toast"]) == 1, "No false copied toast on permission denial"


def test_v4_no_event_handler_accumulation_on_market_refresh():
    js = JS.read_text(encoding="utf-8")
    render = js.split("function renderMarketMovers(payload) {", 1)[1].split(
        "function rotationSourceContract(row)", 1
    )[0]
    for key in (
        'windowContextToggle")?.addEventListener',
        'document.querySelectorAll("[data-quick-lens]")',
        'navMenu?.addEventListener("toggle"',
        'document.addEventListener("pointerdown"',
    ):
        assert key not in render.split("}\n\n// Bind operator actions once:")[0], key
    assert js.count('navMenu?.addEventListener("toggle"') == 1
    assert js.count('$("windowContextToggle")?.addEventListener') == 1
    assert js.count('$("quickLensReset")?.addEventListener') == 1
    assert '["loser", "loserCopyAll", selected.losers, "Top Losers"]' in js


def test_p1_s1_focused_positions_two_column_without_horizontal_scroll():
    html = HTML.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    js = JS.read_text(encoding="utf-8")
    assert 'aria-label="Focused Positions dan tindakan manual"' in html
    assert "<th>Keterangan</th><th>Action</th>" in html
    assert "focused-ops-facts" in js
    assert "actionStack.append(detailsButton, actionIcons)" in js
    assert "openFocusedPositionEditDialog" in js and "openFocusedPositionStopDialog" in js
    assert ".ops-trio .compact-ops-table" in css
    assert "overflow-x: hidden;" in css
    assert html.count('class="panel mover-panel"') == 1


def test_p1_s1_mover_cols_copy_and_equal_height_contract():
    html = HTML.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    js = JS.read_text(encoding="utf-8")
    assert html.count('<th>24H</th></tr>') == 2
    assert "<th>Δ Rank</th>" not in html
    assert "<th>State</th>" not in html
    assert html.count('⧉ Copy All</button>') == 2
    assert "mover-copy-one" in js
    assert "copyText(symbol)" in js
    assert "const visible = (rows || []).slice(0, 10)" in js
    assert 'grid-template-columns: repeat(2, minmax(0, 1fr));' in css
    assert ".alert-focused-grid.ops-trio > .panel" in css
    assert "align-self: stretch;" in css
