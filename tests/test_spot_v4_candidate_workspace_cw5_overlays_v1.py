from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    overlay = (ROOT / "spot_v4_web/chart_overlays.py").read_text(encoding="utf-8")
    chart = (ROOT / "spot_v4_web/chart_data.py").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    return overlay, chart, html, js


def test_cw5_overlay_contract_is_presentation_only():
    overlay, chart, html, js = _assets()
    assert 'MODEL = "PRESENTATION_CANDLE_PROJECTION_V1"' in overlay
    assert '"decision_authority": "NONE"' in overlay
    assert '"execution_effect": "NONE"' in overlay
    assert '"provenance": "PRESENTATION_ONLY_NOT_BS_STRUCTURE"' in overlay
    assert 'build_presentation_overlays(candles)' in chart
    assert '"overlays": ["SNR", "HH_HL_LH_LL"]' in chart
    assert '"overlay_provenance": "PRESENTATION_CANDLE_PROJECTION_V1"' in chart
    assert '"overlay_bs_authority": False' in chart
    assert "no BS Entry/SL/TP lines" in html
    assert "CANDLE PROJECTION · NO BS AUTHORITY" in html
    assert 'payload?.ui?.overlay_bs_authority !== false' in js


def test_cw5_swing_projection_generates_hh_hl_lh_ll_and_snr():
    script = r"""
from spot_v4_web.chart_overlays import build_presentation_overlays
candles=[]
for i in range(24):
    candles.append({
        "open_time_ms":1700000000000+i*300000,
        "open":100.0,"high":102.0,"low":98.0,"close":100.0,
    })
for idx,price in ((3,110.0),(9,115.0),(15,112.0)):
    candles[idx]["high"]=price
for idx,price in ((6,90.0),(12,95.0),(18,88.0)):
    candles[idx]["low"]=price
out=build_presentation_overlays(candles)
print(__import__("json").dumps(out))
"""
    result=subprocess.run(["python3","-c",script],cwd=ROOT,capture_output=True,text=True,check=True)
    out=json.loads(result.stdout)
    labels={p["label"] for p in out["pivots"]}
    assert {"HH","HL","LH","LL"} <= labels
    sides={p["side"] for p in out["snr_levels"]}
    assert "SUPPORT" in sides
    assert "RESISTANCE" in sides
    assert out["decision_authority"]=="NONE"
    assert out["execution_effect"]=="NONE"
    assert out["source"]=="CHART_CANDLES_ONLY"
    assert out["method"]["confirmed_only"] is True
    assert out["method"]["confirmation_bars_right"]==2


def test_cw5_projection_does_not_read_bs_structure_fields():
    overlay, _, _, _ = _assets()
    lower=overlay.lower()
    assert "structure_1h" not in lower
    assert "structure_4h" not in lower
    assert "candidate_detail" not in lower
    assert "entry" not in lower
    assert "stop" not in lower
    assert "target" not in lower


def test_cw5_frontend_draws_only_payload_projection_overlays():
    _, _, _, js = _assets()
    block=js.split("function drawChart(slot, payload)",1)[1].split("async function loadChart",1)[0]
    assert "payload?.presentation_overlays || {}" in block
    assert "overlay.snr_levels" in block
    assert "overlay.pivots" in block
    assert '["HH", "HL", "LH", "LL"].includes(point.label)' in block
    assert 'level.side === "SUPPORT"' in block
    assert 'overlay.provenance || "projection unavailable"' in block
    lower=block.lower()
    assert "structure_1h" not in lower
    assert "structure_4h" not in lower


def test_cw5_keeps_browser_binance_connections_zero():
    _, chart, _, js = _assets()
    assert '"browser_binance_connections": 0' in chart
    lower=js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower
    assert "websocket(" not in lower


def test_cw5_projection_is_deterministic_for_same_candles():
    script = r"""
from spot_v4_web.chart_overlays import build_presentation_overlays
rows=[{"open_time_ms":i,"open":10,"high":11+(3 if i in (5,11) else 0),
       "low":9-(2 if i in (8,14) else 0),"close":10} for i in range(20)]
a=build_presentation_overlays(rows)
b=build_presentation_overlays(rows)
print(__import__("json").dumps({"same":a==b,"model":a["model"]}))
"""
    result=subprocess.run(["python3","-c",script],cwd=ROOT,capture_output=True,text=True,check=True)
    data=json.loads(result.stdout)
    assert data == {"same":True,"model":"PRESENTATION_CANDLE_PROJECTION_V1"}
