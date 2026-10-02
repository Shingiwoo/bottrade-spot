from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    return app, html, js


def _validator_js():
    _, _, js = _assets()
    block = js.split('const CUSTOM_PLAN_SCHEMA = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1";', 1)[1]
    block = 'const CUSTOM_PLAN_SCHEMA = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1";' + block
    block = block.split("function invalidateCustomPlanImport", 1)[0]
    normalize = r'''
function normalizeCandidateSymbol(value) {
  let raw = String(value || "").trim().toUpperCase().replace(/\s+/gu, "");
  if (!raw || !/^[\p{L}\p{N}]+$/u.test(raw) || raw.length > 32) return null;
  if (!raw.endsWith("USDT")) raw += "USDT";
  if (raw === "USDT" || raw.length <= 4) return null;
  return raw;
}
'''
    return normalize + block


def _valid_plan():
    return {
        "schema": "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1",
        "symbol": "HEMIUSDT",
        "side": "LONG",
        "timeframe": "15M",
        "entry": {"type": "ZONE", "low": 0.00642, "high": 0.00650},
        "conditions": {
            "all": [
                {"type": "PRICE_IN_ZONE"},
                {"type": "CANDLE_CLOSE_ABOVE", "price": 0.00644, "timeframe": "15M"},
                {"type": "HL_CONFIRMED", "timeframe": "15M", "within_bars": 6},
                {"type": "BS_STATUS_IN", "states": ["NONE", "CANDIDATE"]},
            ]
        },
        "invalidation": 0.00628,
        "targets": [0.00675, 0.00705],
        "expires_in_hours": 8,
        "repeat": False,
        "note": "manual plan",
    }


def _run_validator(plan_text):
    script = _validator_js() + "\nconst result=parseAndValidateCustomPlan(" + json.dumps(plan_text) + ");\nconsole.log(JSON.stringify(result));\n"
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    return json.loads(result.stdout)


def test_alert2_valid_schema_and_authority_boundary():
    out = _run_validator(json.dumps(_valid_plan()))
    assert out["ok"] is True
    plan = out["plan"]
    assert plan["symbol"] == "HEMIUSDT"
    assert plan["entry"] == {"type": "ZONE", "low": 0.00642, "high": 0.0065}
    assert plan["authority"] == "USER_MANUAL_ALERT"
    assert plan["decision_authority"] == "NONE"
    assert plan["execution_effect"] == "NONE"
    assert plan["canonical_ready"] is False
    assert plan["automatic_promotion"] is False
    for key in ("ready_mutation","paper_mutation","canonical_telegram_signal_mutation","be_mutation","live_order_change"):
        assert plan[key] is False


def test_alert2_malformed_unknown_disabled_and_geometry_reject():
    assert _run_validator("{bad") == {"ok": False, "error": "MALFORMED_JSON"}

    plan = _valid_plan()
    plan["conditions"]["all"][1] = {"type": "SNR_RECLAIM", "timeframe": "15M"}
    assert _run_validator(json.dumps(plan))["error"] == "CONDITION_NOT_ENABLED_V1_SNR_RECLAIM"

    plan = _valid_plan()
    plan["conditions"]["all"][1] = {"type": "DO_WHATEVER"}
    assert _run_validator(json.dumps(plan))["error"] == "UNKNOWN_CONDITION_DO_WHATEVER"

    plan = _valid_plan()
    plan["invalidation"] = 0.00645
    assert _run_validator(json.dumps(plan))["error"] == "LONG_INVALIDATION_MUST_BE_BELOW_ENTRY"

    plan = _valid_plan()
    plan["targets"] = [0.00705, 0.00675]
    assert _run_validator(json.dumps(plan))["error"] == "LONG_TARGETS_MUST_ASCEND"

    plan = _valid_plan()
    plan["shell"] = "rm -rf /"
    assert _run_validator(json.dumps(plan))["error"] == "PLAN_UNKNOWN_KEY_shell"


def test_alert2_price_in_zone_required_exactly_once():
    plan = _valid_plan()
    plan["conditions"]["all"] = [{"type": "HL_CONFIRMED", "timeframe": "15M"}]
    assert _run_validator(json.dumps(plan))["error"] == "PRICE_IN_ZONE_REQUIRED_EXACTLY_ONCE"

    plan = _valid_plan()
    plan["conditions"]["all"].append({"type": "PRICE_IN_ZONE"})
    assert _run_validator(json.dumps(plan))["error"] == "DUPLICATE_CONDITION_PRICE_IN_ZONE"


def test_alert2_no_expression_execution_and_exact_whitelist():
    _, _, js = _assets()
    custom = js.split('const CUSTOM_PLAN_SCHEMA = "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1";', 1)[1]
    custom = custom.split("function renderWorkspace", 1)[0]
    assert "eval(" not in custom
    assert "new Function" not in custom
    assert "Function(" not in custom
    expected = (
        "PRICE_IN_ZONE","PRICE_ABOVE","PRICE_BELOW","CANDLE_CLOSE_ABOVE","CANDLE_CLOSE_BELOW",
        "MOVE_UP_PCT","MOVE_DOWN_PCT","HH_CONFIRMED","HL_CONFIRMED","LH_CONFIRMED","LL_CONFIRMED",
        "BS_STATUS_IN",
    )
    enabled = js.split("const CUSTOM_PLAN_CONDITIONS = new Set([", 1)[1].split("]);", 1)[0]
    for item in expected:
        assert f'"{item}"' in enabled
    disabled = js.split("const CUSTOM_PLAN_UNSUPPORTED_CANDIDATE_CONDITIONS", 1)[1].split("]);", 1)[0]
    for item in ("SNR_BREAK","SNR_RECLAIM","SNR_RETEST","BLOCKER_CLEARED"):
        assert f'"{item}"' not in enabled
        assert f'"{item}"' in disabled


def test_alert2_ui_requires_validate_preview_then_arm():
    app, html, js = _assets()
    assert 'id="customPlanInput"' in html
    assert 'id="validateCustomPlanBtn"' in html
    assert 'id="armCustomPlanBtn"' in html
    assert 'id="armCustomPlanBtn" class="btn primary" type="button" disabled' in html
    assert "NORMALIZED STRICT JSON PREVIEW" in html
    assert "CUSTOM PLAN · NOT CANONICAL READY" in html
    assert 'invalidateCustomPlanImport("INPUT CHANGED · REVALIDATE")' in js
    assert '"VALIDATE IMPORT BEFORE ARM"' in js
    assert '"CUSTOM_CONDITION_ALREADY_TRUE"' in js
    assert '"custom_plan_active": True' in app
    assert '"custom_plan_model": "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1"' in app


def test_alert2_condition_evaluation_is_causal():
    _, _, js = _assets()
    start = js.index("function latestClosedCandle")
    end = js.index("function loadAlertRows", start)
    block = js[start:end]
    script = r'''
const CUSTOM_PLAN_TF = new Map([["15M","15m"]]);
''' + block + r'''
const now=2000;
const row={symbol:"HEMIUSDT",baseline_price:0.006,custom_plan:{timeframe:"15M",entry:{low:0.00642,high:0.00650},conditions:{all:[]}}};
const snapshot={market:{price:0.00646,stale:false},bs:{state:"CANDIDATE",stale:false}};
const charts=new Map([["HEMIUSDT|15m",{
  candle_count:180,
  candles:[{close:0.00646,close_time_ms:1500},{close:0.00630,close_time_ms:2500}],
  presentation_overlays:{pivots:[{label:"HL",index:177}]}
}]]);
const closeRes=customPlanConditionResult({type:"CANDLE_CLOSE_ABOVE",price:0.00644,timeframe:"15M"},row,snapshot,charts,now);
const hlRes=customPlanConditionResult({type:"HL_CONFIRMED",timeframe:"15M",within_bars:6},row,snapshot,charts,now);
const bsRes=customPlanConditionResult({type:"BS_STATUS_IN",states:["CANDIDATE"]},row,snapshot,charts,now);
const staleMarket=customPlanConditionResult({type:"PRICE_IN_ZONE"},row,{market:{price:0.00646,stale:true},bs:{state:"NONE",stale:false}},charts,now);
const staleBs=customPlanConditionResult({type:"BS_STATUS_IN",states:["NONE"]},row,{market:{price:0.00646,stale:false},bs:{state:"NONE",stale:true}},charts,now);
console.log(JSON.stringify({closeRes,hlRes,bsRes,staleMarket,staleBs}));
'''
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["closeRes"] == {"ok": True, "value": True}
    assert data["hlRes"] == {"ok": True, "value": True}
    assert data["bsRes"] == {"ok": True, "value": True}
    assert data["staleMarket"]["reason"] == "STALE_MARKET"
    assert data["staleBs"]["reason"] == "STALE_BS"


def test_alert2_custom_rows_local_only_and_never_browser_binance():
    app, _, js = _assets()
    assert '["PRICE","MOVE","BS_ENTRY","CUSTOM_PLAN"].includes(row.alert_type)' in js
    assert 'alert_type:"CUSTOM_PLAN"' in js
    assert 'source:"USER_CUSTOM_PLAN"' in js
    assert 'canonical_ready:false' in js
    assert 'automatic_promotion:false' in js
    assert 'canonical_telegram_signal_mutation:false' in js
    lower = js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower
    assert '"/api/v2/candidate-chart/"' in js
    assert '"/api/v2/candidate-alert-snapshot/"' in js
    assert '"browser_binance_connections": 0' in app


def test_alert2_assets_versioned_and_alert1_preserved():
    app, html, js = _assets()
    assert "/static/candidate-workspace.js?v=layout1a1" in html
    assert "/static/candidate-workspace.css?v=layout1a1" in html
    assert "P7 · BROWSER LOCAL ALERTS" in html
    assert 'id="alertStatusLabel"' in html
    assert '"alerts_model": "SPOT_V4_BROWSER_LOCAL_ALERT1_V1"' in app
    assert "function buildAlertDraft()" in js
    assert "async function armAlertFromForm(event)" in js
