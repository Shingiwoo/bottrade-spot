from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def _between(js, start, end):
    return js.split(start, 1)[1].split(end, 1)[0]


def test_fui4_default_detail_is_compact_01_to_04_then_conditional_plan_sections():
    _, js, css = _assets()
    block = _between(js, 'function renderCandidateDetailV2(c, source="ROTATION", sourceRow=null) {', "async function loadCandidateSonar(symbol)")
    positions = [block.index(f'data-detail-section="{n:02d}"') for n in range(1, 5)]
    assert positions == sorted(positions)
    assert block.index("detailSignalPlanHtml(plan)") > positions[-1]
    assert block.index("detailRiskHtml(c, plan)") > block.index("detailSignalPlanHtml(plan)")
    assert 'candidate-detail-v3' in block
    assert ".candidate-detail-v3" in css


def test_fui4_current_condition_contains_operator_fields_without_old_diagnostic_dump():
    _, js, _ = _assets()
    block = _between(js, 'function renderCandidateDetailV2(c, source="ROTATION", sourceRow=null) {', "async function loadCandidateSonar(symbol)")
    for label in (
        '["Price"',
        '["Selected From"',
        '["Stage"',
        '["Structure"',
        '["RS vs BTC"',
        '["Flow"',
        '["Anti-Chase"',
        '["Horizon"',
        '["Expected Start"',
        '["Expected Move"',
    ):
        assert label in block
    for legacy in (
        '<span>4H Structure</span>',
        '<span>1H Structure</span>',
        '<span>Freshness</span>',
        '<span>Room</span>',
        '<span>Macro</span>',
        '<span>Capital Role</span>',
        '<span>Capture Horizon</span>',
        '<span>Capital Velocity</span>',
    ):
        assert legacy not in block


def test_fui4_sonar_and_actionability_are_compact():
    _, js, _ = _assets()
    block = _between(js, 'function renderCandidateDetailV2(c, source="ROTATION", sourceRow=null) {', "async function loadCandidateSonar(symbol)")
    for label in ('["Detection"', '["First Detected"', '["Peak"', '["Peak Detected"', '["Current"', '["Pulse"'):
        assert label in block
    for label in ('["Entry Now"', '["Status"', '["Main Reason"'):
        assert label in block
    assert "History tidak pernah dikonversi menjadi entry authority." not in block
    assert "Sonar evidence is read-only detection context" in block


def test_fui4_current_real_plan_is_distinct_from_valid_geometry():
    _, js, _ = _assets()
    assert "function currentRealPlan(plan)" in js
    current = _between(js, "function currentRealPlan(plan) {", "function currentRealPlanForSymbol")
    assert '["READY", "OPEN"].includes(positionState)' in current
    assert "signal_id" in current and "plan_hash" in current and "generation_id" in current and "opportunity_id" in current
    geometry = _between(js, "function planHasValidGeometry(plan) {", "function detailSonarRow")
    assert "entry_reference" in geometry
    assert "invalid_below" in geometry
    assert "targets.some" in geometry


def test_fui4_signal_plan_requires_real_current_plan_and_omits_missing_fields():
    _, js, _ = _assets()
    block = _between(js, "function detailSignalPlanHtml(plan) {", "function detailRiskHtml(c, plan)")
    assert 'if (!detailPlanEvidenceSafe(plan)) return "";' in block
    assert "detailKvRows(rows)" in block
    assert '["Fill", Number.isFinite(fill) && fill > 0 ? fmtPrice(fill) : null]' in block
    assert '["Strategy", plan.strategy_id || null]' in block
    assert '["Profile", plan.profile_id || null]' in block

    helpers = """
const statusLabel=v=>String(v||"");
const canonicalLane=p=>String(p.lane||"");
const fmtPrice=v=>String(v);
const fmtPct=v=>String(v);
const localTime=v=>String(v);
const detailPlanEvidenceSafe=p=>Boolean(p&&p.position_state==="READY"&&p.verified===true);
""" + "function currentRealPlan(plan) {" + _between(js, "function currentRealPlan(plan) {", "function currentRealPlanForSymbol") + \
        "function detailKvRows(rows) {" + _between(js, "function detailKvRows(rows) {", "function detailAntiChaseText") + \
        "function detailSignalPlanHtml(plan) {" + block

    script = helpers + r"""
const wait={position_state:"WAIT",signal_id:"S",entry_reference:1,invalid_below:.9,targets:[{price:1.1,return_pct:10}]};
const ready={position_state:"READY",verified:true,signal_id:"S",lane:"FAST",entry_reference:1,fill_price:null,invalid_below:.9,targets:[{label:"TP1",price:1.04,return_pct:4},{label:"TP2",price:1.08,return_pct:8}],observed_at:"now"};
console.log(JSON.stringify({wait:detailSignalPlanHtml(wait),ready:detailSignalPlanHtml(ready)}));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["wait"] == ""
    assert 'data-detail-section="05"' in data["ready"]
    assert "Entry Reference" in data["ready"]
    assert "Invalidation" in data["ready"]
    assert "TP1" in data["ready"]
    assert "TP2" in data["ready"]
    assert ">Fill<" not in data["ready"]
    assert ">Strategy<" not in data["ready"]
    assert ">Profile<" not in data["ready"]


def test_fui4_risk_section_requires_real_plan_plus_valid_geometry():
    _, js, _ = _assets()
    block = _between(js, "function detailRiskHtml(c, plan) {", "function currentDeepDetail(symbol)")
    assert 'if (!detailPlanEvidenceSafe(plan) || !planHasValidGeometry(plan)) return "";' in block
    assert "Math.abs(entry - invalid) / entry * 100" in block
    assert "TP1 Edge" in block


def test_fui4_current_real_plan_lookup_includes_open_and_current_ready():
    _, js, _ = _assets()
    block = _between(js, "function currentRealPlanForSymbol(symbol) {", "function planHasValidGeometry")
    assert "activePlanForSymbol(symbol)" in block
    assert "readyPendingRows(state.payload || {})" in block
    render = _between(js, 'function renderCandidateDetailV2(c, source="ROTATION", sourceRow=null) {', "async function loadCandidateSonar(symbol)")
    assert "currentRealPlanForSymbol(symbol)" in render
    assert 'source === "READY_PENDING" && currentRealPlan(sourceRow)' in render


def test_fui4_pre_ready_wait_invalid_cannot_render_05_or_06_from_fake_geometry():
    _, js, _ = _assets()
    current = "function currentRealPlan(plan) {" + _between(js, "function currentRealPlan(plan) {", "function currentRealPlanForSymbol")
    geometry = "function planHasValidGeometry(plan) {" + _between(js, "function planHasValidGeometry(plan) {", "function detailSonarRow")
    kv = "function detailKvRows(rows) {" + _between(js, "function detailKvRows(rows) {", "function detailAntiChaseText")
    plan_html = "function detailSignalPlanHtml(plan) {" + _between(js, "function detailSignalPlanHtml(plan) {", "function detailRiskHtml(c, plan)")
    risk_html = "function detailRiskHtml(c, plan) {" + _between(js, "function detailRiskHtml(c, plan) {", "function currentDeepDetail(symbol)")
    script = """
const statusLabel=v=>String(v||"");
const canonicalLane=p=>String(p.lane||"");
const fmtPrice=v=>String(v);
const fmtPct=v=>String(v);
const fmtNum=v=>String(v);
const localTime=v=>String(v);
const detailPlanEvidenceSafe=p=>Boolean(p&&p.position_state==="READY"&&p.verified===true);
""" + current + geometry + kv + plan_html + risk_html + r"""
const fake={position_state:"WAIT",signal_id:"S",entry_reference:1,invalid_below:.9,targets:[{price:1.1,return_pct:10}],highest_tp_hit:0,target_count:1,mfe_pct:0,mae_pct:0};
console.log(JSON.stringify({p:detailSignalPlanHtml(fake),r:detailRiskHtml(null,fake)}));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data == {"p": "", "r": ""}


def test_fui4_assets_versioned():
    html, _, _ = _assets()
    assert "/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
    assert "/static/app.css?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
