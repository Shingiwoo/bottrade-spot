from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def _block(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def test_fui5_exposes_three_explicit_deep_actions_only():
    # V3 root's three buttons were superseded by V4 Workspace's explicit
    # read-only Candidate Detail modal. Four evidence sections are visible
    # only in that modal; numeric PAPER targets require separate provenance.
    root = _read("spot_v4_web/static/index.html")
    html = _read("spot_v4_web/static/candidate.html")
    js = _read("spot_v4_web/static/candidate-workspace.js")
    assert 'id="showDetectionEvidenceBtn"' not in root
    assert 'id="openCandidateDetailBtn"' in html
    assert 'id="candidateDetailModal"' in html
    assert 'id="workspaceDetail"' in html
    assert 'function renderCandidateDetail(payload)' in js
    for title in ("Current BS", "Structure / Qualification", "Detection Evidence", "PAPER Plan Geometry · Read-only"):
        assert f"<h3>{title}</h3>" in js
    assert 'const verifiedPlan = workspacePlanGeometryVerified(payload)' in js
    assert "CURRENT PLAN GEOMETRY = NOT VERIFIED" in js
    assert 'if ($("openCandidateDetailBtn").disabled) return;' in js
    assert 'openWorkspaceModal("candidateDetailModal"' in js

def test_fui5_initial_root_and_candidate_selection_do_not_auto_fetch_deep():
    js = _read("spot_v4_web/static/app.js")
    load_data = _block(js, "async function loadData", "function horizonNum")
    select_candidate = _block(js, "function selectCandidate", "async function loadData")
    render_detail = _block(js, "function renderCandidateDetailV2", "async function loadCandidateSonar")
    assert "/api/v2/candidate-detail/" not in load_data
    assert "loadCandidateDeepDetail(" not in select_candidate
    assert "loadCandidateDeepDetail(" not in render_detail


def test_fui5_first_explicit_action_fetches_once_then_cache_reuses_payload():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "async function loadCandidateDeepDetail", "function candidateHumanReadableDetailText")
    assert "if (!DEEP_DETAIL_ACTIONS.has(section)) return;" in block
    assert "const cached = currentDeepDetail(symbol);" in block
    assert "cached.lastSection = section;" in block
    assert "renderDeepDetailPayload(cached.payload, section);" in block
    assert block.index("if (cached)") < block.index('fetch("/api/v2/candidate-detail/"')
    assert "lastSection: section" in block


def test_fui5_deep_render_shows_only_requested_section_and_hides_cache_identity_panel():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "function renderDeepDetailPayload", "function setDeepActionButtonsDisabled")
    assert 'data-deep-section="${section}"' in block
    assert "let title = \"Detection Evidence\"" in block
    assert 'section === "structure"' in block
    assert 'section === "targets"' in block
    assert "Cache / Version Identity" not in block
    assert "MAGNITUDE ROOM bukan ACTIVE TARGET PATH." in block


def test_fui5_backend_supports_current_ready_plan_extended_targets(monkeypatch):
    import spot_v4_web.app as appmod

    targets = [
        {"label": f"TP{i}", "level": i, "price": 1.0 + i * 0.1, "return_pct": i * 10.0}
        for i in range(1, 13)
    ]
    payload = {
        "rotation_candidates": [],
        "open_positions": [],
        "ready_pending_positions": [{
            "symbol": "READYUSDT",
            "position_state": "READY",
            "signal_id": "SIG-R",
            "plan_hash": "PLAN-R",
            "generation_id": "GEN-R",
            "opportunity_id": "OPP-R",
            "entry_reference": 1.0,
            "invalid_below": 0.9,
            "targets": targets,
            "highest_tp_hit": 0,
            "target_count": 12,
        }],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-01T01:00:00Z"},
    }
    monkeypatch.setattr(appmod, "_snapshot_cached", lambda: payload)
    monkeypatch.setattr(appmod, "_sonar_latest_only_cached", lambda: {"rows": []})
    monkeypatch.setattr(appmod, "_sonar_recent_cached", lambda source: ({}, {}))

    result = appmod._candidate_deep_detail_payload("READYUSDT")
    ext = result["extended_targets"]
    assert ext["available"] is True
    assert ext["plan_state"] == "READY"
    assert ext["entry_reference"] == 1.0
    assert ext["invalid_below"] == 0.9
    assert len(ext["targets"]) == 10
    assert ext["truncated"] is True
    assert result["identity"]["opportunity_id"] == "OPP-R"
    assert result["identity"]["generation_id"] == "GEN-R"
    assert result["identity"]["plan_hash"] == "PLAN-R"
    assert result["identity"]["signal_id"] == "SIG-R"
    assert result["ui"]["max_sections"] == 3
    assert result["ui"]["deep_actions"] == ["detection", "structure", "targets"]


def test_fui5_backend_rejects_wait_geometry_as_active_target_path(monkeypatch):
    import spot_v4_web.app as appmod

    payload = {
        "rotation_candidates": [],
        "open_positions": [],
        "ready_pending_positions": [{
            "symbol": "WAITUSDT",
            "position_state": "WAIT",
            "signal_id": "SIG-W",
            "plan_hash": "PLAN-W",
            "generation_id": "GEN-W",
            "opportunity_id": "OPP-W",
            "entry_reference": 1.0,
            "invalid_below": 0.9,
            "targets": [{"label": "TP1", "level": 1, "price": 1.1, "return_pct": 10.0}],
        }],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-01T01:00:00Z"},
    }
    monkeypatch.setattr(appmod, "_snapshot_cached", lambda: payload)
    monkeypatch.setattr(appmod, "_sonar_latest_only_cached", lambda: {"rows": []})
    monkeypatch.setattr(appmod, "_sonar_recent_cached", lambda source: ({}, {}))

    result = appmod._candidate_deep_detail_payload("WAITUSDT")
    ext = result["extended_targets"]
    assert ext["available"] is False
    assert ext["reason"] == "NO_CURRENT_PLAN_GEOMETRY"
    assert ext["entry_reference"] is None
    assert ext["invalid_below"] is None
    assert ext["targets"] == []


def test_fui5_backend_open_plan_identity_survives_without_rotation_candidate(monkeypatch):
    import spot_v4_web.app as appmod

    payload = {
        "rotation_candidates": [],
        "open_positions": [{
            "symbol": "OPENUSDT",
            "position_state": "OPEN",
            "signal_id": "SIG-O",
            "plan_hash": "PLAN-O",
            "generation_id": "GEN-O",
            "opportunity_id": "OPP-O",
            "entry_reference": 2.0,
            "invalid_below": 1.8,
            "targets": [{"label": "TP1", "level": 1, "price": 2.2, "return_pct": 10.0}],
        }],
        "ready_pending_positions": [],
        "market_movers": {"rank_index": {}},
        "ui": {"source_evaluated_at": "2026-10-01T01:00:00Z"},
    }
    monkeypatch.setattr(appmod, "_snapshot_cached", lambda: payload)
    monkeypatch.setattr(appmod, "_sonar_latest_only_cached", lambda: {"rows": []})
    monkeypatch.setattr(appmod, "_sonar_recent_cached", lambda source: ({}, {}))

    result = appmod._candidate_deep_detail_payload("OPENUSDT")
    assert result["detection_evidence"]["candidate_present"] is False
    assert result["extended_targets"]["available"] is True
    assert result["identity"]["opportunity_id"] == "OPP-O"
    assert result["identity"]["generation_id"] == "GEN-O"


def test_fui5_assets_versioned():
    html = _read("spot_v4_web/static/index.html")
    assert "/static/app.js?v=spot-p23-trading-lane-board-six-col-20261010-s5" in html
