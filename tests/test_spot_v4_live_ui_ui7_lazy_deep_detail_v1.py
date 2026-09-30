from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _read(path):
    return (ROOT / path).read_text(encoding="utf-8")


def _block(text, start, end):
    return text.split(start, 1)[1].split(end, 1)[0]


def test_ui7_candidate_detail_has_lazy_controls_and_no_initial_deep_fetch():
    html = _read("spot_v4_web/static/index.html")
    js = _read("spot_v4_web/static/app.js")
    assert 'id="loadDeepDetailBtn"' in html
    assert 'id="expandAllDetailBtn"' in html
    assert "Load Deep Detail" in html
    assert "Expand All" in html
    assert 'fetch("/api/v2/candidate-detail/"' in js

    tail = js.split('loadData().finally(scheduleAutoRefresh);', 1)[1]
    assert "loadCandidateDeepDetail(" not in tail
    load_data = _block(js, "async function loadData", "function horizonNum")
    assert "/api/v2/candidate-detail/" not in load_data


def test_ui7_deep_endpoint_is_read_only_bounded_and_not_history_dump():
    app = _read("spot_v4_web/app.py")
    block = _block(app, "def _candidate_deep_detail_payload", '@app.get("/api/v2/market-movers/live")')
    assert '@app.get("/api/v2/candidate-detail/{symbol}")' in app
    assert '"decision_authority": "NONE"' in block
    assert '"execution_effect": "NONE"' in block
    assert '"presentation_only": True' in block
    assert '"lazy_loaded": True' in block
    assert '"max_sections": 4' in block
    assert '"history_dump": False' in block
    assert '"research_dump": False' in block
    assert "[:24]" in block
    assert "[:12]" in block
    assert "[:8]" in block
    assert "targets[:10]" in block


def test_ui7_extended_targets_come_only_from_current_open_plan():
    app = _read("spot_v4_web/app.py")
    block = _block(app, "def _candidate_deep_detail_payload", '@app.get("/api/v2/candidate-detail/{symbol}")')
    assert '(payload.get("open_positions") or [])' in block
    assert '(plan or {}).get("targets")' in block
    assert '"NO_CURRENT_PLAN_GEOMETRY"' in block
    assert "signal_history" not in block
    assert "ready_pending_positions" not in block


def test_ui7_cache_identity_is_versioned_and_generation_bound():
    app = _read("spot_v4_web/app.py")
    block = _block(app, "def _candidate_deep_detail_payload", '@app.get("/api/v2/candidate-detail/{symbol}")')
    assert '"SPOT_V4_WEB_CANDIDATE_DEEP_DETAIL_V1"' in block
    assert "source_evaluated_at" in block
    assert "opportunity_id" in block
    assert "plan_hash" in block
    assert '"cache_identity": cache_identity' in block


def test_ui7_stale_or_superseded_symbol_request_cannot_overwrite_detail():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "async function loadCandidateDeepDetail", "function candidateHumanReadableDetailText")
    assert "new AbortController()" in block
    assert "signal: controller.signal" in block
    assert 'error?.name === "AbortError"' in block
    assert "requestSeq !== state.deepDetailRequestSeq" in block
    assert "state.selected?.symbol !== symbol" in block
    assert "payload.source_evaluated_at !== currentSource" in block
    assert "cancelDeepDetailRequest()" in js
    assert "state.deepDetailAbort.abort()" in js


def test_ui7_expand_all_is_bounded_to_four_sections():
    js = _read("spot_v4_web/static/app.js")
    assert "const DEEP_DETAIL_MAX_SECTIONS = 4;" in js
    assert '.slice(0, DEEP_DETAIL_MAX_SECTIONS)' in js
    for section in ("detection", "structure", "targets", "identity"):
        assert f'data-deep-section="{section}"' in js
    assert 'loadCandidateDeepDetail(true)' in js


def test_ui7_copy_detail_is_human_readable_plain_text_not_json():
    js = _read("spot_v4_web/static/app.js")
    block = _block(js, "function candidateHumanReadableDetailText", 'function renderCandidateDetailV2')
    assert '"CANDIDATE DETAIL — HUMAN READABLE"' in block
    assert '"01 CURRENT CONDITION"' in block
    assert '"02 SONAR / EARLY DETECTION"' in block
    assert '"03 CURRENT ACTIONABILITY"' in block
    assert '"04 NEXT CONDITION"' in block
    assert '"05 SIGNAL / TRADE PLAN"' in block
    assert '"06 RISK / TARGET / ROOM"' in block
    assert '"DEEP DETAIL"' in block
    assert "JSON.stringify" not in block
    assert "NOT ACTIVE / NO CURRENT PLAN GEOMETRY" in block
    assert "Detection / ranking ≠ BUY / READY / execution" in block
    assert "copyText(candidateHumanReadableDetailText(state.selected))" in js


def test_ui7_deep_detail_separates_detection_structure_targets_and_identity():
    js = _read("spot_v4_web/static/app.js")
    for title in (
        "Detection Evidence",
        "Full Structure",
        "Extended Targets",
        "Cache / Version Identity",
    ):
        assert title in js
    assert "Magnitude room tidak dikonversi menjadi active target path." in js
    assert "Root Blocker:" in js
    assert "Blocker Chain:" in js
    assert "Cache Identity:" in js
