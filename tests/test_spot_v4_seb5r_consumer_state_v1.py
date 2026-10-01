from __future__ import annotations

import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def canonical_context(
    *,
    symbol: str = "HEMIUSDT",
    opportunity_id: str = "UO-HEMI",
    generation_id: str = "UG-HEMI",
    signal_id: str = "BSP-HEMI",
    plan_status: str = "CANONICAL_READY",
    canonical_ready: bool = True,
):
    plan = {
        "symbol": symbol,
        "generation_id": generation_id,
        "entry_plan": {"entry_reference": 0.00637},
        "invalidation": {"structural_price": 0.00626},
        "targets": [
            {"level": 1, "price": 0.00663},
            {"level": 2, "price": 0.00690},
            {"level": 3, "price": 0.00718},
        ],
    }
    return {
        "symbol": symbol,
        "opportunity_id": opportunity_id,
        "generation_id": generation_id,
        "signal_id": signal_id,
        "plan_hash": "PLAN-HASH",
        "plan_status": plan_status,
        "canonical_ready": canonical_ready,
        "plan_complete": canonical_ready,
        "plan": plan,
    }


def early_row(
    *,
    symbol: str = "HEMIUSDT",
    opportunity_id: str = "UO-HEMI",
    generation_id: str | None = "UG-HEMI",
    current_ready: bool = True,
):
    return {
        "symbol": symbol,
        "episode_id": "EE-001",
        "current_bs_present": True,
        "current_bs_joined": True,
        "current_opportunity_id": opportunity_id,
        "current_generation_id": generation_id,
        "current_bs_status": "CANONICAL_READY" if current_ready else "WAIT_TARGET_EXIT_PLAN",
        "current_plan_available": current_ready,
        "current_ready": current_ready,
    }


def lifecycle_row(
    *,
    symbol: str = "HEMIUSDT",
    opportunity_id: str = "UO-HEMI",
    generation_id: str = "UG-HEMI",
    signal_id: str = "BSP-HEMI",
    reasons=None,
    current_fast_episode=None,
):
    return {
        "model": "SPOT_V4_FAST_ADMISSION_LIFECYCLE_V1",
        "schema_version": "1.0.0",
        "symbol": symbol,
        "opportunity_id": opportunity_id,
        "generation_id": generation_id,
        "signal_id": signal_id,
        "gate_admitted": False,
        "gate_reason_codes": list(reasons or ["SONAR_DECISION_MISSING"]),
        "lifecycle_state": "HISTORICAL_GENERATION_INACTIVE",
        "current_fast_strength_episode_id": current_fast_episode,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def test_seb5r_hemi_exact_consumer_join_explains_canonical_ready_paper_suppression():
    from spot_v4_web.adapter import _consumer_state_explanation

    early = early_row()
    ctx = canonical_context()
    result = _consumer_state_explanation(
        early,
        canonical_contexts={"UO-HEMI": ctx},
        signals_by_id={},
        lifecycle_rows=[lifecycle_row()],
        pending_rows=[],
    )

    assert result["model"] == "SPOT_V4_CONSUMER_STATE_EXPLANATION_V1"
    assert result["exact_identity_complete"] is True
    assert result["exact_identity_match"] is True
    assert result["signal_id"] == "BSP-HEMI"
    assert result["opportunity_id"] == "UO-HEMI"
    assert result["generation_id"] == "UG-HEMI"
    assert result["canonical_ready"] is True
    assert result["canonical_plan_geometry_available"] is True
    assert result["paper_signal_present"] is False
    assert result["paper_admission_state"] == "SUPPRESSED"
    assert result["paper_rejection_reasons"] == ["SONAR_DECISION_MISSING"]
    assert result["fast_admission_lifecycle_state"] == "HISTORICAL_GENERATION_INACTIVE"
    assert result["current_fast_strength_episode_id"] is None
    assert result["pending_decision_state"] == "NONE"
    assert result["consumer_actionability_state"] == "PAPER_ADMISSION_SUPPRESSED"
    assert result["decision_authority"] == "NONE"
    assert result["execution_effect"] == "NONE"


def test_seb5r_mismatched_lifecycle_or_pending_identity_is_never_joined_by_symbol():
    from spot_v4_web.adapter import _consumer_state_explanation

    early = early_row()
    ctx = canonical_context()
    wrong_lifecycle = lifecycle_row(opportunity_id="UO-OLD", generation_id="UG-OLD")
    wrong_pending = {
        "symbol": "HEMIUSDT",
        "opportunity_id": "UO-OLD",
        "generation_id": "UG-OLD",
        "signal_id": "BSP-HEMI",
        "state": "FAST_READY_PENDING_DECISION",
        "reason_codes": ["SONAR_DECISION_MISSING"],
        "fast_strength_episode_id": "FSI-OLD",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    result = _consumer_state_explanation(
        early,
        canonical_contexts={"UO-HEMI": ctx},
        signals_by_id={},
        lifecycle_rows=[wrong_lifecycle],
        pending_rows=[wrong_pending],
    )

    assert result["exact_identity_complete"] is True
    assert result["exact_identity_match"] is True
    assert result["paper_admission_state"] == "NOT_PAPER_ACTIVE"
    assert result["paper_rejection_reasons"] == []
    assert result["fast_admission_lifecycle_state"] is None
    assert result["current_fast_strength_episode_id"] is None
    assert result["pending_decision_state"] == "NONE"
    assert result["consumer_actionability_state"] == "CANONICAL_READY_NOT_PAPER_ACTIVE"


def test_seb5r_huma_terminal_consumer_state_stays_non_actionable():
    from spot_v4_web.adapter import _consumer_state_explanation

    early = early_row(
        symbol="HUMAUSDT",
        opportunity_id="UO-HUMA",
        generation_id="UG-HUMA",
    )
    ctx = canonical_context(
        symbol="HUMAUSDT",
        opportunity_id="UO-HUMA",
        generation_id="UG-HUMA",
        signal_id="BSP-HUMA",
    )
    signal = {
        "signal_id": "BSP-HUMA",
        "symbol": "HUMAUSDT",
        "opportunity_id": "UO-HUMA",
        "generation_id": "UG-HUMA",
        "position_state": "CLOSED_PRE_TP1_FAILURE",
        "terminal": True,
    }
    result = _consumer_state_explanation(
        early,
        canonical_contexts={"UO-HUMA": ctx},
        signals_by_id={"BSP-HUMA": signal},
        lifecycle_rows=[],
        pending_rows=[],
    )

    assert result["paper_signal_present"] is True
    assert result["paper_admission_state"] == "ADMITTED"
    assert result["paper_position_state"] == "CLOSED_PRE_TP1_FAILURE"
    assert result["consumer_actionability_state"] == "PAPER_TERMINAL"


def test_seb5r_movr_current_wait_cannot_inherit_historical_pending_ready():
    from spot_v4_web.adapter import _consumer_state_explanation

    early = early_row(
        symbol="MOVRUSDT",
        opportunity_id="UO-MOVR-CURRENT",
        generation_id=None,
        current_ready=False,
    )
    current = canonical_context(
        symbol="MOVRUSDT",
        opportunity_id="UO-MOVR-CURRENT",
        generation_id="UG-MOVR-CURRENT",
        signal_id="BSP-MOVR-CURRENT",
        plan_status="WAIT_TARGET_EXIT_PLAN",
        canonical_ready=False,
    )
    historical_pending = {
        "symbol": "MOVRUSDT",
        "opportunity_id": "UO-MOVR-OLD",
        "generation_id": "UG-MOVR-OLD",
        "signal_id": "BSP-MOVR-OLD",
        "state": "FAST_READY_PENDING_DECISION",
        "reason_codes": ["SONAR_DECISION_EVALUATION_STALE"],
        "fast_strength_episode_id": "FSI-CURRENT",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }
    result = _consumer_state_explanation(
        early,
        canonical_contexts={"UO-MOVR-CURRENT": current},
        signals_by_id={},
        lifecycle_rows=[],
        pending_rows=[historical_pending],
    )

    assert result["canonical_ready"] is False
    assert result["canonical_plan_geometry_available"] is False
    assert result["paper_admission_state"] == "NOT_APPLICABLE_CURRENT_BS_NOT_READY"
    assert result["pending_decision_state"] == "NONE"
    assert result["consumer_actionability_state"] == "CURRENT_BS_NOT_CANONICAL_READY"


def test_seb5r_deep_detail_surfaces_exact_consumer_state_without_active_geometry():
    import spot_v4_web.app as appmod

    consumer = {
        "model": "SPOT_V4_CONSUMER_STATE_EXPLANATION_V1",
        "exact_identity_complete": True,
        "exact_identity_match": True,
        "signal_id": "BSP-HEMI",
        "opportunity_id": "UO-HEMI",
        "generation_id": "UG-HEMI",
        "plan_hash": "PLAN-HASH",
        "canonical_plan_status": "CANONICAL_READY",
        "canonical_ready": True,
        "canonical_plan_geometry_available": True,
        "paper_signal_present": False,
        "paper_admission_state": "SUPPRESSED",
        "paper_position_state": None,
        "paper_rejection_reasons": ["SONAR_DECISION_MISSING"],
        "fast_admission_lifecycle_state": "HISTORICAL_GENERATION_INACTIVE",
        "current_fast_strength_episode_id": None,
        "pending_decision_state": "NONE",
        "consumer_actionability_state": "PAPER_ADMISSION_SUPPRESSED",
        "source_errors": [],
    }
    row = early_row()
    row.update(
        {
            "external_persistence": {"persistent": True, "multi_hit": True, "event_count": 3},
            "external_first_seen_at": "2026-10-01T10:35:09Z",
            "external_event_count": 3,
            "internal_current_state": {},
            "consumer_state": consumer,
        }
    )
    payload = {
        "rotation_candidates": [],
        "early_evidence_candidates": [row],
        "open_positions": [],
        "ready_pending_positions": [],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-01T18:07:30Z"},
    }
    original_snapshot = appmod._snapshot_cached
    original_latest = appmod._sonar_latest_only_cached
    original_recent = appmod._sonar_recent_cached
    try:
        appmod._snapshot_cached = lambda: payload
        appmod._sonar_latest_only_cached = lambda: {"rows": []}
        appmod._sonar_recent_cached = lambda source: ({}, {})
        result = appmod._candidate_deep_detail_payload("HEMIUSDT")
    finally:
        appmod._snapshot_cached = original_snapshot
        appmod._sonar_latest_only_cached = original_latest
        appmod._sonar_recent_cached = original_recent

    assert result["identity"]["signal_id"] == "BSP-HEMI"
    assert result["identity"]["opportunity_id"] == "UO-HEMI"
    assert result["identity"]["generation_id"] == "UG-HEMI"
    assert result["identity"]["plan_hash"] == "PLAN-HASH"
    deep_consumer = result["detection_evidence"]["early_evidence"]["consumer_state"]
    assert deep_consumer["canonical_plan_geometry_available"] is True
    assert deep_consumer["paper_admission_state"] == "SUPPRESSED"
    assert deep_consumer["paper_rejection_reasons"] == ["SONAR_DECISION_MISSING"]
    assert deep_consumer["consumer_actionability_state"] == "PAPER_ADMISSION_SUPPRESSED"
    assert result["extended_targets"]["available"] is False
    assert result["extended_targets"]["entry_reference"] is None
    assert result["ui"]["decision_authority"] == "NONE"
    assert result["ui"]["execution_effect"] == "NONE"


def test_seb5r_ui_explains_suppressed_terminal_and_preserves_real_ready_authority():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    action = (
        "function detailEarlyActionability(early, plan) {"
        + js.split("function detailEarlyActionability(early, plan) {", 1)[1]
        .split("function detailEarlyNextConditions", 1)[0]
    )
    nxt = (
        "function detailEarlyNextConditions(early, plan) {"
        + js.split("function detailEarlyNextConditions(early, plan) {", 1)[1]
        .split("function detailSonarRow", 1)[0]
    )
    script = r"""
const statusLabel=v=>String(v||"");
function planHasValidGeometry(plan){return Boolean(plan&&plan.valid);}
function detailActionability(c,plan){
  if(plan?.valid&&plan.position_state==="READY") return {entryNow:"YES · CURRENT PLAN",status:"READY",reason:"canonical"};
  if(plan?.valid&&plan.position_state==="OPEN") return {entryNow:"NO · POSITION ALREADY OPEN",status:"OPEN",reason:"canonical"};
  return {entryNow:"NO",status:"OBSERVATIONAL ONLY",reason:"none"};
}
function detailNextConditions(c,plan){
  if(plan?.valid&&plan.position_state==="READY") return ["canonical ready"];
  if(plan?.valid&&plan.position_state==="OPEN") return ["manage open"];
  return ["wait"];
}
""" + action + nxt + r"""
const hemi={
  current_ready:true,current_plan_available:true,
  consumer_state:{
    exact_identity_complete:true,exact_identity_match:true,canonical_ready:true,
    paper_admission_state:"SUPPRESSED",paper_position_state:null,
    paper_rejection_reasons:["SONAR_DECISION_MISSING"],
    consumer_actionability_state:"PAPER_ADMISSION_SUPPRESSED",
    current_fast_strength_episode_id:null
  }
};
const huma={
  current_ready:true,current_plan_available:true,
  consumer_state:{
    exact_identity_complete:true,exact_identity_match:true,canonical_ready:true,
    paper_admission_state:"ADMITTED",paper_position_state:"CLOSED_PRE_TP1_FAILURE",
    paper_rejection_reasons:[],
    consumer_actionability_state:"PAPER_TERMINAL",
    current_fast_strength_episode_id:null
  }
};
console.log(JSON.stringify({
  hemi:detailEarlyActionability(hemi,null),
  hemiNext:detailEarlyNextConditions(hemi,null),
  huma:detailEarlyActionability(huma,null),
  humaNext:detailEarlyNextConditions(huma,null),
  realReady:detailEarlyActionability(hemi,{valid:true,position_state:"READY"})
}));
"""
    result = subprocess.run(
        ["node", "-e", script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    data = json.loads(result.stdout)
    assert data["hemi"]["entryNow"] == "NO"
    assert data["hemi"]["status"] == "CANONICAL READY · PAPER SUPPRESSED"
    assert "SONAR_DECISION_MISSING" in data["hemi"]["reason"]
    assert any("new current FAST-strength episode" in item for item in data["hemiNext"])
    assert any("Do not reuse stale Canonical READY" in item for item in data["hemiNext"])
    assert data["huma"]["entryNow"] == "NO"
    assert data["huma"]["status"] == "CANONICAL READY · PAPER TERMINAL"
    assert "CLOSED_PRE_TP1_FAILURE" in data["huma"]["reason"]
    assert any("new opportunity / generation" in item for item in data["humaNext"])
    assert data["realReady"]["entryNow"] == "YES · CURRENT PLAN"


def test_seb5r_ui_fields_and_exact_identity_handoff_are_bounded():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    adapter = (ROOT / "spot_v4_web/adapter.py").read_text(encoding="utf-8")
    app = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")

    for label in (
        '["Canonical Geometry"',
        '["PAPER Admission"',
        '["PAPER Position"',
        '["PAPER Reason"',
        '["FAST Admission Lifecycle"',
        '["Current FAST Episode"',
        '["Pending Decision"',
        '["Consumer State"',
    ):
        assert label in js

    assert "SPOT_V4_CONSUMER_STATE_EXPLANATION_V1" in adapter
    assert "_exact_consumer_identity(" in adapter
    assert 'row["consumer_state"] = _consumer_state_explanation(' in adapter
    assert '"fast_admission_lifecycle.json"' in adapter
    assert '"fast_ready_pending_decision.json"' in adapter
    assert '"consumer_state": {' in app
    assert "paper_rejection_reasons" in app
    assert "ready_pending_positions" in js
    assert "ENTRY NOW" in js
