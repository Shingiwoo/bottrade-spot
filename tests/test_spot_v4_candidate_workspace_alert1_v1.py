from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
APP_PYTHON = Path("/home/market-intelligence-research/fresh-rotation-ui-venv/bin/python")


def _assets():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    backend = (ROOT / "spot_v4_web/alert_data.py").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    return app, backend, html, js


def _js_function(js: str, name: str, next_name: str) -> str:
    return "function " + name + js.split("function " + name, 1)[1].split(
        "function " + next_name, 1
    )[0]


def test_alert1_backend_price_cache_fresh_cache_and_stale_fallback():
    script = r'''
from spot_v4_web.alert_data import SpotAlertPriceCache
calls=[]
def ok(url, timeout=5):
    calls.append(url)
    return {"symbol":"TESTUSDT","price":"12.5"}
cache=SpotAlertPriceCache()
a=cache.snapshot("TESTUSDT",fetcher=ok,now_mono=100)
b=cache.snapshot("TESTUSDT",fetcher=ok,now_mono=101)
def fail(url, timeout=5):
    calls.append(url)
    raise TimeoutError("boom")
c=cache.snapshot("TESTUSDT",fetcher=fail,now_mono=112)
print(__import__("json").dumps({
  "a":[a["price"],a["stale"],a["cache"]["hit"]],
  "b":[b["price"],b["stale"],b["cache"]["hit"]],
  "c":[c["price"],c["stale"],c["cache"]["hit"],bool(c["fetch_error"])],
  "calls":len(calls),
  "url":calls[0],
}))
'''
    result = subprocess.run(
        ["python3", "-c", script], cwd=ROOT, capture_output=True, text=True, check=True
    )
    data = json.loads(result.stdout)
    assert data["a"] == [12.5, False, False]
    assert data["b"] == [12.5, False, True]
    assert data["c"] == [12.5, True, True, True]
    assert data["calls"] == 2
    assert "/api/v3/ticker/price?" in data["url"]
    assert "symbol=TESTUSDT" in data["url"]
    assert "symbolStatus=TRADING" in data["url"]


def test_alert1_endpoint_is_read_only_and_bs_ready_is_canonical():
    script = r'''
import spot_v4_web.app as mod

class FakeMover:
    def ensure_started(self, seed=None): pass
    def symbol_status(self, symbol, refresh_if_empty=False):
        return {"universe_ready":True,"supported":True,"symbol":symbol}

class FakePrice:
    def snapshot(self, symbol):
        return {
          "symbol":symbol,"price":10.0,"stale":False,"age_ms":1,
          "decision_authority":"NONE","execution_effect":"NONE",
          "browser_binance_connections":0,
        }

payload={
  "ui":{"status":"FRESH","source_evaluated_at":"2026-10-02T08:00:00Z"},
  "market_movers":{},
  "rotation_candidates":[{"symbol":"TESTUSDT","opportunity_id":"OPP-1"}],
  "ready_pending_positions":[{
    "symbol":"TESTUSDT","position_state":"READY","signal_id":"SIG-1",
    "plan_hash":"PLAN-1","generation_id":"GEN-1","opportunity_id":"OPP-1",
    "entry_reference":10.1,"invalid_below":9.5,
  }],
  "open_positions":[],
}
old_snapshot=mod._snapshot_cached
old_mover=mod.MARKET_MOVER_STREAM
old_price=mod.SPOT_ALERT_PRICE_CACHE
try:
    mod._snapshot_cached=lambda:payload
    mod.MARKET_MOVER_STREAM=FakeMover()
    mod.SPOT_ALERT_PRICE_CACHE=FakePrice()
    out=mod.candidate_alert_snapshot("TEST")
finally:
    mod._snapshot_cached=old_snapshot
    mod.MARKET_MOVER_STREAM=old_mover
    mod.SPOT_ALERT_PRICE_CACHE=old_price

print(__import__("json").dumps(out))
'''
    result = subprocess.run(
        [str(APP_PYTHON), "-c", script], cwd=ROOT, capture_output=True, text=True, check=True
    )
    out = json.loads(result.stdout)
    assert out["symbol"] == "TESTUSDT"
    assert out["bs"]["state"] == "READY"
    assert out["bs"]["signal_id"] == "SIG-1"
    assert out["bs"]["entry_reference"] == 10.1
    assert out["ui"]["supported_bs_alert_states"] == ["READY"]
    for key in (
        "bs_mutation","ready_mutation","paper_mutation","telegram_mutation",
        "be_mutation","live_order_mutation",
    ):
        assert out["ui"][key] is False
    assert out["ui"]["decision_authority"] == "NONE"
    assert out["ui"]["execution_effect"] == "NONE"


def test_alert1_ui_has_strict_preview_arm_cancel_and_expiry_lifecycle():
    _, _, html, js = _assets()
    assert 'id="alertForm"' in html
    assert 'id="alertJsonPreview"' in html
    assert 'id="armAlertBtn"' in html
    assert 'data-alert-cancel=' in js
    assert '"ARMED","TRIGGERED","CANCELLED","EXPIRED"' in js
    assert "JSON.stringify(" in js
    assert "markExpiredAlerts" in js
    assert 'row.status = "CANCELLED"' in js
    assert 'row.status = "EXPIRED"' in js


def test_alert1_conditions_reject_stale_market_and_read_actual_bs_ready():
    _, _, _, js = _assets()
    block = _js_function(js, "alertConditionTrue(row, snapshot) {", "markExpiredAlerts")
    script = block + r'''
const rows={
  above:{alert_type:"PRICE",condition:"ABOVE",threshold:{price:11}},
  move:{alert_type:"MOVE",condition:"UP_PCT",threshold:{pct:5},baseline_price:10},
  bs:{alert_type:"BS_ENTRY",condition:"READY"},
};
const fresh={market:{price:12,stale:false},bs:{state:"READY",stale:false}};
const stale={market:{price:12,stale:true},bs:{state:"READY",stale:true}};
console.log(JSON.stringify({
  aboveFresh:alertConditionTrue(rows.above,fresh),
  aboveStale:alertConditionTrue(rows.above,stale),
  moveFresh:alertConditionTrue(rows.move,fresh),
  moveStale:alertConditionTrue(rows.move,stale),
  bsFresh:alertConditionTrue(rows.bs,fresh),
  bsStale:alertConditionTrue(rows.bs,stale),
}));
'''
    result = subprocess.run(
        ["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True
    )
    data = json.loads(result.stdout)
    assert data == {
        "aboveFresh": True,
        "aboveStale": None,
        "moveFresh": True,
        "moveStale": None,
        "bsFresh": True,
        "bsStale": False,
    }


def test_alert1_one_shot_and_repeat_semantics_are_distinct():
    _, _, _, js = _assets()
    trigger = "function triggerAlert(row, snapshot, nowMs) {" + js.split(
        "function triggerAlert(row, snapshot, nowMs) {", 1
    )[1].split("async function evaluateAlertEngine", 1)[0]
    script = r'''
function emitWebNotification(){}
''' + trigger + r'''
const one={alert_type:"PRICE",repeat:false,status:"ARMED",trigger_count:0,latched:false};
const repeat={alert_type:"PRICE",repeat:true,status:"ARMED",trigger_count:0,latched:false};
triggerAlert(one,{},1000);
triggerAlert(repeat,{},1000);
console.log(JSON.stringify({
  one:[one.status,one.trigger_count,one.latched],
  repeat:[repeat.status,repeat.trigger_count,repeat.latched],
}));
'''
    result = subprocess.run(
        ["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True
    )
    data = json.loads(result.stdout)
    assert data["one"] == ["TRIGGERED", 1, True]
    assert data["repeat"] == ["ARMED", 1, True]
    assert '.filter(row => row.status === "ARMED")' in js
    assert 'else if (!condition && row.latched)' in js
    assert 'row.last_eval_result = "REARMED_AFTER_RECROSS"' in js


def test_alert1_expired_alert_is_removed_from_armed_evaluation():
    _, _, _, js = _assets()
    block = _js_function(js, "markExpiredAlerts(nowMs=Date.now()) {", "triggerAlert")
    script = r'''
const workspaceState={alerts:{rows:[
  {status:"ARMED",expires_at_ms:999},
  {status:"ARMED",expires_at_ms:2000},
]}};
''' + block + r'''
const changed=markExpiredAlerts(1000);
console.log(JSON.stringify({changed,rows:workspaceState.alerts.rows}));
'''
    result = subprocess.run(
        ["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True
    )
    data = json.loads(result.stdout)
    assert data["changed"] is True
    assert data["rows"][0]["status"] == "EXPIRED"
    assert data["rows"][1]["status"] == "ARMED"


def test_alert1_bs_entry_only_supports_ready_and_rejects_already_true():
    _, _, html, js = _assets()
    assert '<option value="BS_ENTRY">BS Entry</option>' in html
    assert 'BS_ENTRY: [' in js
    assert '["READY", "Canonical BS state = READY"]' in js
    assert 'if (condition !== "READY") return {ok:false, error:"UNSUPPORTED_BS_STATE"};' in js
    assert 'if (snapshot?.bs?.state === "READY") throw new Error("BS_READY_ALREADY_TRUE");' in js


def test_alert1_browser_never_calls_binance_and_backend_flags_are_strict():
    app, _, _, js = _assets()
    lower = js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower
    assert '"/api/v2/candidate-alert-snapshot/"' in js
    assert '"browser_binance_connections": 0' in app
    assert '"live_order_mutation": False' in app


def test_alert1_asset_versions_and_workspace_activation_marker():
    app, _, html, _ = _assets()
    assert "/static/candidate-workspace.js?v=spot-p4p8-current-manual-review-m1-20261011" in html
    assert "/static/candidate-workspace.css?v=spot-p4p8-current-manual-review-m1-20261011" in html
    assert 'id="alertStatusLabel"' in html
    assert "P7 · SERVER EVALUATED ALERTS" in html
    assert '"alerts_active": True' in app
    assert '"alerts_model": "SPOT_V4_BROWSER_LOCAL_ALERT1_V1"' in app
