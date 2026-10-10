from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def _board_block(js):
    return js.split("function readyPendingRows(payload)", 1)[1].split("function renderActiveRows(payload)", 1)[0]


def test_fui2b_filters_match_v3_and_avoid_has_no_default_tab():
    html, _, _ = _assets()
    for value in ("ALL", "FAST", "MEDIUM", "SWING"):
        assert f'data-decision-lane="{value}"' in html
    assert 'data-decision-mode="HOLD"' not in html
    assert 'data-decision-lane="HOLD"' not in html
    for value in ("ALL", "ENTRY", "NEAR", "WATCH", "WAIT", "SKIP"):
        assert f'data-decision-action="{value}"' in html
    assert 'data-decision-action="AVOID"' not in html
    decision_shell = html.split('class="decision-filter-shell"', 1)[1].split('class="table-wrap comparison-table-wrap"', 1)[0]
    assert "disabled>" not in decision_shell


def test_fui2b_source_contract_forbids_active_signals_as_entry_authority():
    _, js, _ = _assets()
    block = _board_block(js)
    assert "payload?.rotation_candidates || payload?.candidates" in block
    assert "payload?.ready_pending_positions" in block
    assert "openPositionRows(payload)" in block
    assert "active_signals" not in block
    assert 'String(row.position_state || "").toUpperCase() === "READY"' in block
    assert ".filter(planHasValidGeometry)" in block


def test_fui2b_entry_now_requires_real_ready_geometry_only():
    _, js, _ = _assets()
    block = _board_block(js)
    assert "planHasValidGeometry(plan)" in block
    assert 'String(plan?.position_state || "").toUpperCase() !== "READY"' in block
    assert "CURRENT BS PLAN NOT VERIFIED" in block
    assert "CURRENT QUOTE NOT VERIFIED" in block
    assert "ENTRY ZONE NOT VERIFIED" in block
    assert 'status:"ENTRY NOW"' not in block
    assert "EXECUTABLE BUY QUOTE NOT VERIFIED" in block
    assert 'filter:"ENTRY"' not in block
    assert "horizonProjectionScore" not in block
    assert "rotationCandidateRankScore" not in block


def test_fui2b_priority_is_explicit_lexicographic_not_global_magic_score():
    _, js, _ = _assets()
    block = _board_block(js)
    for token in (
        "decisionActionBucket",
        "decisionFreshnessRank",
        "decisionStartRank",
        "decisionImmediateFlow",
        "decisionStructureRank",
        "decisionSonarSupport",
        "decisionRoomRank",
        "score_liquidity",
        "sourceRank",
    ):
        assert token in block
    assert "rows.sort(decisionBoardComparator(mode))" in block


def test_fui2b_potential_and_why_obey_sop_semantics():
    _, js, _ = _assets()
    block = _board_block(js)
    assert "plan?.targets" in block
    assert "return_pct" in block
    assert "horizonPotential(c)" in block
    assert "decisionImmediateFlow" in block
    assert "taker_buy_ratio_1h" in block
    assert "volume_accel_1h" in block
    assert "RS↑" in block
    assert "SONAR↑" in block
    assert "STRUCT✓" in block


def test_fui2b_rotation_is_open_context_only_and_no_auto_rotate():
    _, js, _ = _assets()
    block = _board_block(js)
    assert 'kind:"OPEN_CONTEXT"' in block
    assert 'modes:["ROTATION"]' in block
    assert "decisionRotationAnchor(payload)" in block
    assert '"compare vs "' in block
    assert '"verify a fresh Binance Spot best ask and available quantity before entry"' in block


def test_fui2b_ready_detail_is_current_plan_and_stale_ready_selection_fails_closed():
    _, js, _ = _assets()
    assert 'READY_PENDING: "Trade Decision Board · Current READY Plan"' in js
    assert 'source === "READY_PENDING" && currentRealPlan(sourceRow)' in js
    assert 'entryNow: verdict.filter === "ENTRY" ? "YES · CURRENT PLAN" : "NO · VERIFY CURRENT PRICE / PLAN"' in js
    assert "Manual decision only · no UI auto-execution" in js
    assert 'if (selection.source === "READY_PENDING")' in js
    assert "readyPendingRows(state.payload || {})" in js
    assert "function reconcileSelectedCurrentRow()" in js
    assert "selectionIdentityMatches" in js
    assert "invalidateSelection();" in js


def test_fui2b_sonar_refresh_updates_decision_evidence():
    _, js, _ = _assets()
    tail = js.split("renderLiveSonar(await response.json());", 1)[1].split("} catch", 1)[0]
    assert "renderDecisionBoard(state.payload);" in tail


def test_fui2b_synthetic_board_enforces_ready_open_near_wait_and_extended_contracts():
    _, js, _ = _assets()
    block = "function readyPendingRows(payload)" + _board_block(js)
    script = """
const state={decisionMode:"ALL",decisionAction:"ALL",liveSonarPayload:{rows:[]}};
const openPositionRows=p=>p.open_positions||[];
const planHasValidGeometry=p=>Boolean(p&&Number(p.entry_reference)>0&&Number(p.invalid_below)>0&&(p.targets||[]).some(t=>Number.isFinite(Number(t.price))));
const horizonNum=(v,f=0)=>Number.isFinite(Number(v))?Number(v):f;
const horizonExpectedStart=(c,h)=>(c.starts||{})[h]||{label:h==="HOLD"?"8–24h · REVIEW":"WAIT",velocity:"LOW"};
const horizonPotential=c=>({label:(c.room_to_30d_high_pct||0)>=20?"HIGH ROOM · +20%":(c.room_to_30d_high_pct||0)>=10?"MEDIUM ROOM · +10%":"LIMITED ROOM · +2%"});
const currentSonarForSymbol=s=>null;
const candidateRotationStrength=c=>({antiChase:Boolean(c.antiChase)});
const rootBlocker=c=>c.root||null;
const positionRotationHealth=p=>p.health||{state:"HOLD_HEALTHY"};
const canonicalLane=p=>p.lane||"—";
const fmtPrice=v=>String(v);
const fmtPct=v=>String(v);
""" + block + """
const payload={
 open_positions:[{symbol:"OPENUSDT",position_state:"OPEN",health:{state:"HOLD_STALLED"}}],
 rotation_candidates:[
  {symbol:"NEARUSDT",presentation_rank:1,change_1h_pct:.4,change_4h_pct:.5,volume_accel_1h:2,taker_buy_ratio_1h:.55,room_to_30d_high_pct:15,rs_24h_vs_btc_pct:2,structure_1h:"HL+NEAR_BOS",freshness_state:"FRESH",root:{status:"WAIT_RETEST",code:"PHASE3_RETEST_REQUIRED"},starts:{FAST:{label:"30–60m · BUILDING",velocity:"MEDIUM"},MEDIUM:{label:"2–4h · ACTIVE",velocity:"MEDIUM"},HOLD:{label:"8–24h · HEALTHY",velocity:"SLOW"}}},
  {symbol:"WAITUSDT",presentation_rank:2,change_1h_pct:-.3,change_4h_pct:-.5,volume_accel_1h:.8,taker_buy_ratio_1h:.4,room_to_30d_high_pct:12,rs_24h_vs_btc_pct:-1,structure_1h:"BASE",freshness_state:"DEVELOPING",root:{status:"WAIT_ENTRY_POLICY",code:"PHASE5_NOT_ENTRYABLE"},starts:{FAST:{label:">60m · WAIT",velocity:"LOW"},MEDIUM:{label:">8h · WAIT",velocity:"LOW"},HOLD:{label:"8–24h · HEALTHY",velocity:"SLOW"}}},
  {symbol:"CHASEUSDT",presentation_rank:3,change_1h_pct:8,change_4h_pct:10,volume_accel_1h:4,taker_buy_ratio_1h:.7,room_to_30d_high_pct:3,rs_24h_vs_btc_pct:8,structure_1h:"BOS",freshness_state:"FRESH",antiChase:true,root:{status:"WAIT_RETEST",code:"PHASE3_RETEST_REQUIRED"},starts:{FAST:{label:"15–30m · ACTIVE",velocity:"HIGH"},MEDIUM:{label:"2–4h · ACTIVE",velocity:"MEDIUM"},HOLD:{label:"8–24h · REVIEW",velocity:"LOW"}}}
 ],
 ready_pending_positions:[
  {symbol:"READYUSDT",position_state:"READY",lane:"FAST",entry_reference:10,invalid_below:9,targets:[{price:10.4,return_pct:4},{price:11,return_pct:10}]},
  {symbol:"BADREADY",position_state:"READY",lane:"FAST",entry_reference:null,invalid_below:9,targets:[{price:10.4,return_pct:4}]},
  {symbol:"OPENUSDT",position_state:"READY",lane:"FAST",entry_reference:10,invalid_below:9,targets:[{price:10.4,return_pct:4}]}
 ]
};
const compact=rows=>rows.map(r=>[r.symbol,r.kind,r.action.status,r.action.filter]);
const all=compact(decisionBoardView(payload));
state.decisionAction="ENTRY";
const entry=compact(decisionBoardView(payload));
state.decisionAction="ALL";
state.decisionMode="ROTATION";
const rotation=compact(decisionBoardView(payload));
console.log(JSON.stringify({all,entry,rotation}));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert any(row[:3] == ["READYUSDT", "READY", "WAIT"] for row in data["all"])
    assert any(row[0] == "NEARUSDT" and row[2] == "WATCH" for row in data["all"])  # Legacy rotation has no verified generation.
    assert any(row[0] == "WAITUSDT" and row[2] == "WAIT" for row in data["all"])
    assert any(row[0] == "CHASEUSDT" and row[2] == "EXTENDED" for row in data["all"])
    assert all(row[0] != "OPENUSDT" for row in data["all"])
    assert all(row[0] != "BADREADY" for row in data["all"])
    assert data["entry"] == []  # The legacy fixture has no verified exact plan/quote and must never be actionable.
    assert data["rotation"][0][0] == "OPENUSDT"
    assert data["rotation"][0][1] == "OPEN_CONTEXT"


def test_fui2b_assets_versioned():
    html, _, _ = _assets()
    assert "/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
    assert "/static/app.css?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
