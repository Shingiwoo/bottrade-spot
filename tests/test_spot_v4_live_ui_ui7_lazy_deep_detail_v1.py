from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def _block(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def test_ui7_candidate_detail_has_explicit_lazy_controls_and_no_initial_deep_fetch():
    html = _read("spot_v4_web/static/index.html")
    js = _read("spot_v4_web/static/app.js")
    candidate = _read("spot_v4_web/static/candidate.html")
    workspace_js = _read("spot_v4_web/static/candidate-workspace.js")
    assert 'id="showDetectionEvidenceBtn"' not in html
    assert 'id="openCandidateDetailBtn"' in candidate
    assert 'id="candidateDetailModal"' in candidate
    assert 'id="workspaceDetail"' in candidate
    assert 'fetch("/api/v2/candidate-detail/"' in js  # legacy function, not root startup
    tail = js.split('loadData().finally(scheduleAutoRefresh);', 1)[1]
    assert "loadCandidateDeepDetail(" not in tail
    load_data = _block(js, "async function loadData", "function horizonNum")
    assert "/api/v2/candidate-detail/" not in load_data
    # Modal itself opens only after an explicit operator click.
    assert '$("openCandidateDetailBtn").addEventListener("click"' in workspace_js
    assert 'if ($("openCandidateDetailBtn").disabled) return;' in workspace_js
    assert 'openWorkspaceModal("candidateDetailModal"' in workspace_js

def test_ui7_deep_endpoint_is_read_only_bounded_and_not_history_dump():
    app = _read("spot_v4_web/app.py")
    block = _block(app, "def _candidate_deep_detail_payload", '@app.get("/api/v2/market-movers/live")')
    assert '@app.get("/api/v2/candidate-detail/{symbol}")' in app
    assert '"decision_authority": "NONE"' in block
    assert '"execution_effect": "NONE"' in block
    assert '"presentation_only": True' in block
    assert '"lazy_loaded": True' in block
    assert '"max_sections": 3' in block
    assert '"deep_actions": ["detection", "structure", "targets"]' in block
    assert '"history_dump": False' in block
    assert '"research_dump": False' in block
    assert "[:24]" in block
    assert "[:12]" in block
    assert "[:8]" in block
    assert "targets[:10]" in block


def test_ui7_extended_targets_come_only_from_current_open_or_ready_plan_geometry():
    app = _read("spot_v4_web/app.py")
    block = _block(app, "def _candidate_deep_detail_payload", '@app.get("/api/v2/candidate-detail/{symbol}")')
    assert '(payload.get("open_positions") or [])' in block
    assert '(payload.get("ready_pending_positions") or [])' in block
    assert 'plan_state in {"READY", "OPEN"}' in block
    assert "plan_has_identity" in block
    assert "plan_has_geometry" in block
    assert '"NO_CURRENT_PLAN_GEOMETRY"' in block
    assert "signal_history" not in block


def test_ui7_cache_identity_is_versioned_generation_signal_and_plan_bound():
    app = _read("spot_v4_web/app.py")
    block = _block(app, "def _candidate_deep_detail_payload", '@app.get("/api/v2/candidate-detail/{symbol}")')
    assert '"SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1"' in block
    for token in ("source_evaluated_at", "opportunity_id", "generation_id", "plan_hash", "signal_id"):
        assert token in block
    assert '"cache_identity": cache_identity' in block


def test_ui7_stale_or_superseded_symbol_request_cannot_overwrite_detail():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "async function loadCandidateDeepDetail", "function candidateHumanReadableDetailText")
    assert "new AbortController()" in block
    assert "signal: controller.signal" in block
    assert 'error?.name === "AbortError"' in block
    assert "requestSeq !== state.deepDetailRequestSeq" in block
    assert "selectionVersion !== state.selectionVersion" in block
    assert "state.selected?.symbol !== symbol" in block
    assert "deepPayloadMatchesSelection(state.selected, payload)" in block
    assert "payload.source_evaluated_at !== currentSource" in block
    assert "cancelDeepDetailRequest()" in js
    assert "state.deepDetailAbort.abort()" in js


def test_ui7_deep_actions_are_exactly_three_and_render_one_explicit_section():
    js = _read("spot_v4_web/static/candidate-workspace.js")
    html = _read("spot_v4_web/static/candidate.html")
    body = _block(js,"function renderCandidateDetail(payload)", "const CHART_SLOTS =")
    # V4's modal shows four clearly separated observational evidence cards,
    # not V3's three root deep-action buttons.
    assert body.count('<section class="workspace-detail-card">') == 4
    for title in ("Current BS", "Structure / Qualification", "Detection Evidence", "PAPER Plan Geometry · Read-only"):
        assert f"<h3>{title}</h3>" in body
    assert 'const verifiedPlan = workspacePlanGeometryVerified(payload)' in body
    assert "CURRENT PLAN GEOMETRY = NOT VERIFIED" in body
    assert 'id="candidateDetailModal"' in html
    assert 'id="copyCandidateDetailBtn"' in html

def test_ui7_copy_detail_is_human_readable_plain_text_not_json():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "function candidateHumanReadableDetailText", 'function renderCandidateDetailV2')
    for label in (
        "BOTTRADE SPOT — CANDIDATE DETAIL",
        "01 CURRENT CONDITION",
        "02 SONAR / EARLY DETECTION",
        "03 CURRENT ACTIONABILITY",
        "04 NEXT CONDITION",
        "05 SIGNAL / TRADE PLAN",
        "06 RISK / TARGET / ROOM",
    ):
        assert label in block
    assert "JSON.stringify" not in block
    assert "Loaded: NO" not in block
    assert "Cache Identity:" not in block
    assert "NOT ACTIVE / NO CURRENT PLAN GEOMETRY" in block
    assert "Detection / ranking ≠ BUY / READY / execution" in block
    # V4 retains six-section human-readable semantics, but the actual Copy
    # action now belongs to /candidate rather than the retired inline control.
    workspace = _read("spot_v4_web/static/candidate-workspace.js")
    html = _read("spot_v4_web/static/candidate.html")
    assert 'id="copyCandidateDetailBtn"' in html
    assert "function candidateWorkspaceCopyText(payload, nowMs=Date.now())" in workspace
    assert '"BOTTRADE SPOT — CANDIDATE DETAIL"' in workspace
    assert 'lines.join("\\n")' in workspace
    assert "ENTRY NOW: NOT AUTHORIZED" in workspace
    assert "NO CURRENT PLAN GEOMETRY" in workspace
    assert "copyCandidateWorkspaceDetail()" in workspace


def test_ui7_deep_detail_separates_detection_structure_targets_without_identity_panel():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "function renderDeepDetailPayload", "function setDeepActionButtonsDisabled")
    for title in ("Detection Evidence", "Full Structure", "Extended Targets"):
        assert title in block
    assert "Cache / Version Identity" not in block
    assert "MAGNITUDE ROOM bukan ACTIVE TARGET PATH." in block
    assert "Root Blocker:" in block
    assert "Blocker Chain:" in block

def test_v4_chart_legend_has_no_literal_escaped_newline_between_overlay_badges():
    candidate = _read("spot_v4_web/static/candidate.html")
    assert 'CANDLE PROJECTION · NO BS AUTHORITY</span>\\n' not in candidate
    assert 'CANDLE PROJECTION · NO BS AUTHORITY</span>\n' in candidate
