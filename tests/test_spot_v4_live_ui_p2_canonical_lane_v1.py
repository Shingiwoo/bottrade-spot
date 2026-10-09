"""P2: exact generation Lane projection and separate UI Lane/horizon authority."""
from pathlib import Path
import json
import subprocess

from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation

ROOT = Path(__file__).resolve().parents[1]
OWNER = "SPOT_V4_CANONICAL_BS_PLAN_READY_V1"
NOW = "2026-10-09T03:30:00Z"


def _build(*, context=None, opportunity=True, early=None):
    base = {"symbol": "AAAUSDT", "opportunity_id": "OPP-A", "sources": ["PURE_BS"], "pure_bs_selected": True}
    canonical = {
        "symbol": "AAAUSDT", "opportunity_id": "OPP-A", "generation_id": "GEN-A",
        "lane": "FAST", "authority_mode": "CANONICAL_ACTIVE",
        "decision_authority": OWNER, "shadow_only": False,
        "symbol_only_join": False, "retrospective_join": False,
        "plan_status": "WAIT_TARGET_EXIT_PLAN",
    }
    if context:
        canonical.update(context)
    return build_candidate_reconciliation(
        unified_opportunities=[base] if opportunity else [],
        canonical_contexts=[canonical],
        ready_pending_positions=[],
        early_evidence_candidates=[early] if early else [],
        signal_history=[],
        market_movers={},
        evaluated_at=NOW,
        enable_primary4=False,
    )


def _match(result):
    return next(row for row in result["rows"] if row["symbol"] == "AAAUSDT" and row["opportunity_id"] == "OPP-A")


def test_p2_current_canonical_exact_generation_can_project_lane():
    row = _match(_build())
    assert row["generation_id"] == "GEN-A"
    assert row["canonical_lane"] == "FAST"
    assert row["canonical_lane_source"] == "CURRENT_BS_EXACT_GENERATION"


def test_p2_missing_or_orphan_identity_never_projects_lane():
    for context, opportunity in (({"generation_id": None}, True), ({}, False), ({"symbol": "OTHERUSDT"}, True), ({"opportunity_id": "OTHER-OPP"}, True)):
        result = _build(context=context, opportunity=opportunity)
        assert all(row["canonical_lane"] is None for row in result["rows"])


def test_p2_research_stale_legacy_or_unsafe_lanes_unclassified():
    for defect in (
        {"lane": "HOLD"},
        {"lane": "ROTATION"},
        {"authority_mode": "SHADOW_ONLY"},
        {"decision_authority": "RESEARCH"},
        {"shadow_only": True},
        {"symbol_only_join": True},
        {"retrospective_join": True},
    ):
        assert _match(_build(context=defect))["canonical_lane"] is None, defect


def test_p2_different_early_generation_clears_lane():
    # Existing reconciliation may overlay current Early Evidence generation.
    # Exact-lane projection must fail closed if resulting row identity differs.
    early = {"symbol": "AAAUSDT", "current_opportunity_id": "OPP-A", "current_generation_id": "GEN-B"}
    assert _match(_build(early=early))["canonical_lane"] is None


def test_p2_dom_filters_exact_and_legacy_horizon_unexposed():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    for lane in ("ALL", "FAST", "MEDIUM", "SWING"):
        assert html.count(f'data-decision-lane="{lane}"') == 1
    assert "data-decision-mode" not in html
    assert "data-decision-lane=\"HOLD\"" not in html
    assert "data-decision-lane=\"ROTATION\"" not in html
    assert "BELUM TERKLASIFIKASI" in (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")


def test_p2_board_cannot_infer_lane_from_fast_horizon_or_other_opportunity():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    block = js.split("function decisionVerifiedLaneForCandidate",1)[1].split("function decisionBoardBaseRows",1)[0]
    script = """
const decisionVerifiedLaneForCandidate = """ + "function" + block.split("function decisionVerifiedLaneForReady",1)[0] + """
const decisionVerifiedLaneForReady = function""" + block.split("function decisionVerifiedLaneForReady",1)[1].split("function decisionLaneLabel",1)[0] + """
const payload = { candidate_reconciliation: { rows: [
 {symbol:"AAAUSDT",opportunity_id:"OPP-A",generation_id:"GEN-A",canonical_lane:"MEDIUM",canonical_lane_source:"CURRENT_BS_EXACT_GENERATION"},
 {symbol:"AAAUSDT",opportunity_id:"OPP-B",generation_id:"GEN-B",canonical_lane:"FAST",canonical_lane_source:"CURRENT_BS_EXACT_GENERATION"}
]}};
const test = [
 decisionVerifiedLaneForCandidate({symbol:"AAAUSDT",opportunity_id:"OPP-A"},payload),
 decisionVerifiedLaneForCandidate({symbol:"AAAUSDT",opportunity_id:"OPP-B"},payload),
 decisionVerifiedLaneForCandidate({symbol:"AAAUSDT"},payload),
 decisionVerifiedLaneForCandidate({symbol:"AAAUSDT",opportunity_id:"OPP-C"},payload),
 decisionVerifiedLaneForReady({lane:"SWING",symbol:"AAAUSDT"}),
 decisionVerifiedLaneForReady({lane:"SWING",opportunity_id:"OPP-A",generation_id:"GEN-A"}),
 decisionVerifiedLaneForReady({lane:"HOLD",opportunity_id:"OPP-A",generation_id:"GEN-A"})
];
console.log(JSON.stringify(test));
"""
    result = subprocess.run(["node","-e",script],cwd=ROOT,check=True,capture_output=True,text=True)
    assert json.loads(result.stdout) == ["MEDIUM","FAST",None,None,None,"SWING",None]
