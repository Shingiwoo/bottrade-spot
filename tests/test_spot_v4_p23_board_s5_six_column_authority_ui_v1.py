"""P2/P3 S5 board layout and read-only canonical disclosure."""
from pathlib import Path
R=Path(__file__).resolve().parents[1]/"spot_v4_web/static"
H=(R/"index.html").read_text(); J=(R/"app.js").read_text()
C=(R/"app.css").read_text();W=(R/"candidate.html").read_text()

def test_exact_six_columns_and_controls():
    cols=("Coin / Lane","Current Action","WHY / Alasan","NEXT / Pemicu","Current Evidence","Entry / SL / TP")
    assert H.count('<th scope="col">')==6
    for col in cols:assert f'<th scope="col">{col}</th>' in H
    assert "MAIN OPERATOR WORKFLOW" in H and "READ ONLY" in H
    for name in ("ALL","FAST","MEDIUM","SWING"):assert f'data-decision-lane="{name}"' in H
    for name in ("ALL","ENTRY","NEAR","WATCH","WAIT","SKIP"):assert f'data-decision-action="{name}"' in H

def test_safe_dom_and_operator_why_next():
    render=J.split("function renderDecisionBoard(payload) {",1)[1].split("function renderActiveRows(payload)",1)[0]
    assert "decisionBoardAppend(" in render
    assert "x.textContent=String" in J
    for marker in ("decisionBoardOperatorWhy(row)","decisionBoardOperatorNext(row)",
                   "decisionBoardCurrentEvidence(row,payload)","decisionBoardPlanLines(row,payload)",
                   "NO CANONICAL PLAN","CURRENT CANONICAL PLAN",
                   "openCandidateWorkspace(row.plan", "openCandidateWorkspace(row.candidate"):
        assert marker in render

def test_ready_current_plan_disclosure_is_fail_closed():
    block=J.split("function decisionBoardVerifiedPlan(row, payload",1)[1].split("function decisionBoardCurrentEvidence(",1)[0]
    for token in ("planHasValidGeometry", "opportunity_id","generation_id","signal_id","plan_hash",
                  "ready_pending_positions","open_positions","CANONICAL_READY",
                  "EXACT_ACTIVE_BS_AND_PAPER_READY","CURRENT_BS_EXACT_GENERATION",
                  "CURRENT_CANONICAL_PLAN","source_evaluated_at","evaluated_at","nowMs-n<=300000"):
        assert token in block
    assert "decisionActionForReady(row.plan" not in block
    assert "market_movers" not in block
    assert "EXECUTABLE BUY QUOTE NOT VERIFIED" in J

def test_unrelated_ui_untouched_and_asset_versions():
    for token in ("primary4Grid","focusedPositionRows","liveAlertPager","decisionBoardRows"):
        assert f'id="{token}"' in H
    assert 'overflow-x:auto' in C and '.decision-col-evidence' in C
    version="spot-p23-trading-lane-board-six-col-20261010-s5"
    assert f'/static/app.js?v={version}' in H
    assert f'/static/app.css?v={version}' in H
    assert f'/static/app.css?v={version}' in W
