from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    chart = (ROOT / "spot_v4_web/chart_data.py").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/candidate-workspace.css").read_text(encoding="utf-8")
    return app, chart, html, js, css


def test_cw4_backend_allows_only_frozen_selector_intervals():
    _, chart, _, _, _ = _assets()
    assert 'ALLOWED_INTERVALS = {"5m", "15m", "30m", "1h", "4h", "1d"}' in chart
    assert "DEFAULT_LIMIT = 180" in chart
    assert "MIN_LIMIT = 60" in chart
    assert "MAX_LIMIT = 240" in chart
    assert "INTERVAL_NOT_ENABLED_CW4" in chart


def test_cw4_has_three_same_symbol_chart_slots_with_frozen_defaults():
    _, _, html, _, _ = _assets()
    assert html.count('data-chart-slot=') == 3
    for slot in ("A", "B", "C"):
        assert f'data-chart-slot="{slot}"' in html
        assert f'id="candidateChart{slot}"' in html
        assert f'data-chart-tf-trigger="{slot}"' in html
        assert f'data-chart-refresh="{slot}"' in html
    assert 'data-chart-tf-label="A">5M</span>' in html
    assert 'data-chart-tf-label="B">15M</span>' in html
    assert 'data-chart-tf-label="C">1H</span>' in html
    assert "3 backend charts" in html


def test_cw4_every_selector_has_exact_frozen_interval_set():
    _, _, html, _, _ = _assets()
    intervals = [("5m","5M"),("15m","15M"),("30m","30M"),("1h","1H"),("4h","4H"),("1d","1D")]
    for slot in ("A", "B", "C"):
        block = html.split(f'data-chart-tf-menu="{slot}"', 1)[1].split("</div>", 1)[0]
        for value, label in intervals:
            assert f'data-value="{value}"' in block
            assert f'>{label}</button>' in block
        assert block.count('data-chart-interval-option=') == 6


def test_cw4_frontend_uses_independent_per_slot_request_state():
    _, _, _, js, _ = _assets()
    assert 'A: {interval:"5m", requestVersion:0, abort:null, payload:null, lwc:null, series:null, markers:null, priceLines:[]}' in js
    assert 'B: {interval:"15m", requestVersion:0, abort:null, payload:null, lwc:null, series:null, markers:null, priceLines:[]}' in js
    assert 'C: {interval:"1h", requestVersion:0, abort:null, payload:null, lwc:null, series:null, markers:null, priceLines:[]}' in js
    assert 'const CHART_SLOTS = ["A", "B", "C"];' in js
    assert "chart.requestVersion += 1;" in js
    assert "if (chart.abort) chart.abort.abort();" in js
    assert "selectionVersion !== workspaceState.requestVersion" in js
    assert "payload.interval !== chart.interval" in js


def test_cw4_frontend_never_fetches_binance_directly_and_keeps_no_bs_price_lines():
    _, _, html, js, _ = _assets()
    lower = js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower
    assert "websocket(" not in lower
    assert "no BS Entry/SL/TP lines" in html


def test_cw4_backend_fake_fetch_works_for_all_intervals():
    script = r"""
from spot_v4_web.chart_data import SpotKlineCache
import json
cache=SpotKlineCache()
seen=[]
def fetcher(url, timeout=8.0):
    seen.append(url)
    rows=[]
    for i in range(60):
        o=10.0+i/10
        rows.append([1700000000000+i*300000,str(o),str(o+1),str(o-1),str(o+.5),"1",
                     1700000299999+i*300000,"10",2,".5","5","0"])
    return rows
out={}
for idx,tf in enumerate(("5m","15m","30m","1h","4h","1d")):
    p=cache.snapshot("TESTUSDT",interval=tf,limit=60,fetcher=fetcher,now_mono=100+idx)
    out[tf]=[p["candle_count"],p["ui"]["decision_authority"],p["ui"]["browser_binance_connections"]]
print(json.dumps({"out":out,"seen":seen}))
"""
    result=subprocess.run(["python3","-c",script],cwd=ROOT,capture_output=True,text=True,check=True)
    data=json.loads(result.stdout)
    assert set(data["out"]) == {"5m","15m","30m","1h","4h","1d"}
    assert all(v == [60,"NONE",0] for v in data["out"].values())
    for tf in ("5m","15m","30m","1h","4h","1d"):
        assert any(f"interval={tf}" in url for url in data["seen"])


def test_cw4_desktop_three_column_and_mobile_one_column():
    _, _, _, _, css = _assets()
    assert "grid-template-columns:repeat(3,minmax(0,1fr));" in css
    assert "@media (max-width:760px)" in css
    mobile=css.split("@media (max-width:760px)",1)[1]
    assert ".candidate-multichart-grid" in mobile
    assert "grid-template-columns:1fr;" in mobile
