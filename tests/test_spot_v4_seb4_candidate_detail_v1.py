from __future__ import annotations

import json
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def early_row(symbol="HEMIUSDT", *, current_bs=True, opportunity_id="UO-HEMI"):
    return {
        "symbol": symbol,
        "episode_id": "EE-HEMI-001",
        "external_first_seen_at": "2026-10-01T10:35:09Z",
        "external_last_seen_at": "2026-10-01T11:01:15Z",
        "external_peak_at": "2026-10-01T11:01:15Z",
        "external_runtime_first_ingested_at": "2026-10-01T10:39:25Z",
        "external_runtime_last_ingested_at": "2026-10-01T11:09:32Z",
        "external_event_count": 3,
        "external_sources": ["COINSONAR_V2"],
        "external_event_types": ["MICRO_ACCELERATION"],
        "external_persistence": {
            "persistent": True,
            "multi_hit": True,
            "event_count": 3,
        },
        "external_peak_micro_move_pct": 1.7,
        "external_peak_alerts_this_hour": 3,
        "external_peak_dominant_side": "BUYS",
        "external_peak_dominant_pct": 79.0,
        "external_current_state": {
            "event_type": "MICRO_ACCELERATION",
            "direction": "UP",
            "price": 0.00662,
            "micro_price_change_pct": 0.8,
            "alerts_this_hour": 3,
            "dominant_side": "BUYS",
            "dominant_pct": 67.0,
        },
        "internal_detected_now": True,
        "internal_first_seen_at": None,
        "internal_first_seen_status": "NOT_AVAILABLE_CAUSALLY",
        "internal_bridge_first_seen_at": "2026-10-01T12:10:00Z",
        "internal_peak_at": "2026-10-01T12:10:00Z",
        "internal_peak_state": "EARLY_ARMED",
        "internal_current_state": {
            "micro_state": "EARLY_ARMED",
            "micro_rank_1m": 6,
            "micro_volume_ratio": 2.13,
            "micro_persistent_up": True,
            "sonar_state": "WATCH",
            "activity_state": "ACTIVE",
            "attention_score": 7,
            "extension_flag": None,
        },
        "freshness_state": "STALE",
        "evidence_age_sec": 3600,
        "current_opportunity_id": opportunity_id if current_bs else None,
        "current_generation_id": None,
        "current_generation_instance_id": None,
        "current_bs_present": current_bs,
        "current_bs_joined": current_bs,
        "current_bs_join": {
            "status": "JOINED_CURRENT_OPPORTUNITY" if current_bs else "NO_CURRENT_OPPORTUNITY",
            "relation": "EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY" if current_bs else None,
            "generation_binding_status": "NO_ACTIVE_GENERATION",
        },
        "current_bs_status": "WAIT_TARGET_EXIT_PLAN" if current_bs else "NO_CURRENT_OPPORTUNITY",
        "current_blocker": "PHASE5_NOT_ENTRYABLE" if current_bs else None,
        "current_blockers": ["PHASE5_NOT_ENTRYABLE"] if current_bs else [],
        "current_plan_available": False,
        "current_ready": False,
        "join_relation": "EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY" if current_bs else None,
        "generation_binding_status": "NO_ACTIVE_GENERATION",
        "attention_scope": "CURRENT_BS_CONTEXT" if current_bs else "EXTERNAL_ONLY",
        "standalone_attention_eligible": True,
        "attention_only": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "automatic_promotion": False,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
    }


def test_seb4_compact_adapter_preserves_internal_unknown_without_guessing():
    from spot_v4_web.adapter import _early_evidence_compact_row

    raw = early_row()
    compact = _early_evidence_compact_row(raw)
    assert compact["external_first_seen_at"] == "2026-10-01T10:35:09Z"
    assert compact["external_runtime_first_ingested_at"] == "2026-10-01T10:39:25Z"
    assert compact["external_persistence"]["event_count"] == 3
    assert compact["internal_first_seen_at"] is None
    assert compact["internal_first_seen_status"] == "NOT_AVAILABLE_CAUSALLY"
    assert compact["internal_peak_state"] == "EARLY_ARMED"
    assert compact["internal_current_state"]["micro_state"] == "EARLY_ARMED"
    assert compact["current_bs_joined"] is True
    assert compact["decision_authority"] == "NONE"
    assert compact["execution_effect"] == "NONE"


def test_seb4_backend_early_only_detail_preserves_episode_and_current_gate():
    import spot_v4_web.app as appmod

    row = early_row()
    payload = {
        "rotation_candidates": [],
        "early_evidence_candidates": [row],
        "open_positions": [],
        "ready_pending_positions": [],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-01T12:10:00Z"},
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

    early = result["detection_evidence"]["early_evidence"]
    assert result["identity"]["episode_id"] == "EE-HEMI-001"
    assert result["identity"]["opportunity_id"] == "UO-HEMI"
    assert result["identity"]["generation_id"] is None
    assert early["external_detected"] is True
    assert early["external_first_seen_at"] == "2026-10-01T10:35:09Z"
    assert early["external_event_count"] == 3
    assert early["external_persistent"] is True
    assert early["internal_first_seen_at"] is None
    assert early["internal_first_seen_status"] == "NOT_AVAILABLE_CAUSALLY"
    assert early["internal_peak_state"] == "EARLY_ARMED"
    assert early["current_bs_present"] is True
    assert early["current_bs_status"] == "WAIT_TARGET_EXIT_PLAN"
    assert early["current_blocker"] == "PHASE5_NOT_ENTRYABLE"
    assert early["current_plan_available"] is False
    assert early["current_ready"] is False
    assert result["extended_targets"]["available"] is False
    assert result["ui"]["decision_authority"] == "NONE"
    assert result["ui"]["execution_effect"] == "NONE"


def test_seb4_backend_movr_current_extended_does_not_erase_early_peak():
    import spot_v4_web.app as appmod

    row = early_row("MOVRUSDT", opportunity_id="UO-MOVR")
    row["episode_id"] = "EE-MOVR-001"
    row["internal_peak_state"] = "EARLY_ARMED"
    row["internal_peak_at"] = "2026-10-01T05:20:00Z"
    row["internal_current_state"] = {
        "micro_state": "MICRO_WATCH",
        "micro_rank_1m": None,
        "micro_volume_ratio": None,
        "micro_persistent_up": False,
        "sonar_state": "WATCH",
        "activity_state": "EXTENDED",
        "attention_score": 4,
        "extension_flag": True,
    }
    row["current_bs_status"] = "WAIT_TARGET_EXIT_PLAN"
    payload = {
        "rotation_candidates": [],
        "early_evidence_candidates": [row],
        "open_positions": [],
        "ready_pending_positions": [],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-01T12:10:00Z"},
    }
    original_snapshot = appmod._snapshot_cached
    original_latest = appmod._sonar_latest_only_cached
    original_recent = appmod._sonar_recent_cached
    try:
        appmod._snapshot_cached = lambda: payload
        appmod._sonar_latest_only_cached = lambda: {"rows": []}
        appmod._sonar_recent_cached = lambda source: ({}, {})
        result = appmod._candidate_deep_detail_payload("MOVRUSDT")
    finally:
        appmod._snapshot_cached = original_snapshot
        appmod._sonar_latest_only_cached = original_latest
        appmod._sonar_recent_cached = original_recent

    early = result["detection_evidence"]["early_evidence"]
    assert early["internal_peak_state"] == "EARLY_ARMED"
    assert early["internal_current_state"]["activity_state"] == "EXTENDED"
    assert early["internal_first_seen_at"] is None
    assert early["internal_first_seen_status"] == "NOT_AVAILABLE_CAUSALLY"


def test_seb4_external_only_detail_has_no_synthetic_current_identity_or_plan():
    import spot_v4_web.app as appmod

    row = early_row("EXTUSDT", current_bs=False, opportunity_id=None)
    row["episode_id"] = "EE-EXT-001"
    row["freshness_state"] = "FRESH"
    payload = {
        "rotation_candidates": [],
        "early_evidence_candidates": [row],
        "open_positions": [],
        "ready_pending_positions": [],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-01T12:10:00Z"},
    }
    original_snapshot = appmod._snapshot_cached
    original_latest = appmod._sonar_latest_only_cached
    original_recent = appmod._sonar_recent_cached
    try:
        appmod._snapshot_cached = lambda: payload
        appmod._sonar_latest_only_cached = lambda: {"rows": []}
        appmod._sonar_recent_cached = lambda source: ({}, {})
        result = appmod._candidate_deep_detail_payload("EXTUSDT")
    finally:
        appmod._snapshot_cached = original_snapshot
        appmod._sonar_latest_only_cached = original_latest
        appmod._sonar_recent_cached = original_recent

    assert result["identity"]["episode_id"] == "EE-EXT-001"
    assert result["identity"]["opportunity_id"] is None
    assert result["identity"]["generation_id"] is None
    assert result["extended_targets"]["available"] is False
    assert result["extended_targets"]["entry_reference"] is None
    assert result["extended_targets"]["invalid_below"] is None
    assert result["detection_evidence"]["early_evidence"]["current_bs_present"] is False
    assert result["detection_evidence"]["early_evidence"]["current_ready"] is False


def test_seb4_ui_clickable_early_rows_use_episode_identity_and_keep_authority_boundary():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    board = js.split("function renderDecisionBoard(payload)", 1)[1].split("function renderDecisionFilterState", 1)[0]
    assert 'openCandidateWorkspace(row.earlyEvidence,"EARLY_EVIDENCE")' in board
    assert 'tr.classList.add("attention-only")' in board
    assert "detailEarlyEvidenceRow" in js
    assert 'EARLY_EVIDENCE: "Trade Decision Board · Early Evidence"' in js
    assert 'episodeId: String(row?.episode_id || identity.episode_id || "")' in js
    assert '["opportunityId", "generationId", "signalId", "planHash", "episodeId"]' in js
    assert '"Early Evidence tidak boleh membuat NEAR ENTRY / ENTRY NOW / READY"' in js


def test_seb4_basic_detail_contains_acceptance_fields_and_no_internal_timestamp_guess():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    block = js.split('function renderCandidateDetailV2(c, source="ROTATION", sourceRow=null) {', 1)[1].split("async function loadCandidateSonar", 1)[0]
    for label in (
        '["External Detected"',
        '["External First Seen"',
        '["External Peak"',
        '["External Persistence"',
        '["Internal Detected"',
        '["Internal First Seen"',
        '["Internal Peak"',
        '["Internal Current"',
        '["Current BS Candidate"',
        '["Current Gate"',
        '["Entry Now"',
        '["Main Reason"',
    ):
        assert label in block
    assert 'early.internal_first_seen_status || "NOT AVAILABLE"' in block
    assert "detailEarlyActionability(early, plan)" in block
    assert "detailEarlyNextConditions(early, plan)" in block


def test_seb4_early_actionability_is_never_created_by_external_evidence_alone():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    action = "function detailEarlyActionability(early, plan) {" + js.split("function detailEarlyActionability(early, plan) {", 1)[1].split("function detailEarlyNextConditions", 1)[0]
    nxt = "function detailEarlyNextConditions(early, plan) {" + js.split("function detailEarlyNextConditions(early, plan) {", 1)[1].split("function detailSonarRow", 1)[0]
    script = """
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
""" + action + nxt + """
const ext={external_persistence:{persistent:true},current_bs_present:false,current_bs_status:"NO_CURRENT_OPPORTUNITY",current_blocker:null};
const blocked={external_persistence:{persistent:true},current_bs_present:true,current_bs_status:"WAIT_TARGET_EXIT_PLAN",current_blocker:"PHASE5_NOT_ENTRYABLE"};
const mirror={external_persistence:{persistent:true},current_bs_present:true,current_bs_status:"CANONICAL_READY",current_blocker:null,current_plan_available:true,current_ready:true};
console.log(JSON.stringify({
 ext:detailEarlyActionability(ext,null),
 extNext:detailEarlyNextConditions(ext,null),
 blocked:detailEarlyActionability(blocked,null),
 blockedNext:detailEarlyNextConditions(blocked,null),
 mirror:detailEarlyActionability(mirror,null),
 mirrorNext:detailEarlyNextConditions(mirror,null),
 ready:detailEarlyActionability(ext,{valid:true,position_state:"READY"})
}));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["ext"]["entryNow"] == "NO"
    assert data["ext"]["reason"] == "WAIT CURRENT BS QUALIFICATION"
    assert "WAIT CURRENT BS QUALIFICATION" in data["extNext"]
    assert data["blocked"]["entryNow"] == "NO"
    assert "PHASE5_NOT_ENTRYABLE" in data["blocked"]["reason"]
    assert any("PHASE5_NOT_ENTRYABLE" in item for item in data["blockedNext"])
    assert data["mirror"]["entryNow"] == "NO"
    assert data["mirror"]["status"] == "READY MIRROR · PLAN GEOMETRY NOT AVAILABLE"
    assert "ready_pending_positions" in data["mirror"]["reason"]
    assert any("ready_pending_positions" in item for item in data["mirrorNext"])
    assert data["ready"]["entryNow"] == "YES · CURRENT PLAN"


def test_seb4_deep_detection_is_lazy_and_preserves_causal_clocks():
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    deep = js.split("function renderDeepDetailPayload", 1)[1].split("function setDeepActionButtonsDisabled", 1)[0]
    assert "External Runtime First Ingested" in deep
    assert "Internal First Seen" in deep
    assert 'early.internal_first_seen_status || "NOT AVAILABLE"' in deep
    assert "Current BS Join" in deep
    assert "Current Blocker" in deep
    load = js.split("async function loadCandidateDeepDetail", 1)[1].split("function copyDetailValuePresent", 1)[0]
    assert 'fetch("/api/v2/candidate-detail/"' in load
    render = js.split('function renderCandidateDetailV2(c, source="ROTATION", sourceRow=null) {', 1)[1].split("async function loadCandidateSonar", 1)[0]
    assert "loadCandidateDeepDetail(" not in render


def test_seb4_asset_version():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    assert "/static/app.js?v=spot-live-ui-p3-s14-20261010" in html
