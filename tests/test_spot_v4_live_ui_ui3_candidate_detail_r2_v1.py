from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def test_ui3_candidate_detail_uses_required_01_to_06_reading_order():
    # Current V4 root has no inline detail. Operator opens a distinct
    # Workspace modal with protected, provenance-aware evidence.
    html, js, css = _assets()
    workspace = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    detail_js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    assert 'id="candidateDetailTitle"' not in html
    assert 'id="candidateDetailModal"' in workspace
    assert 'id="copyCandidateDetailBtn"' in workspace
    assert 'id="openCandidateDetailBtn"' in workspace
    body = detail_js.split("function renderCandidateDetail(payload)",1)[1].split("const CHART_SLOTS =",1)[0]
    ordered = [body.index(f"<h3>{label}</h3>") for label in (
        "Current BS", "Structure / Qualification", "Detection Evidence", "PAPER Plan Geometry · Read-only"
    )]
    assert ordered == sorted(ordered)
    assert "workspacePlanGeometryVerified(payload)" in body
    assert "CURRENT PLAN GEOMETRY = NOT VERIFIED" in body
    assert "BS/BE ENTRY authorization NOT verified" in body
    assert "function candidateWorkspaceCopyText(payload, nowMs=Date.now())" in detail_js
    assert "ENTRY NOW: NOT AUTHORIZED" in detail_js
    assert ".candidate-detail-v2" in css

def test_ui3_signal_and_risk_sections_require_current_real_plan_and_geometry():
    _, js, _ = _assets()
    assert "function currentRealPlan(plan)" in js
    assert "function planHasValidGeometry(plan)" in js
    assert 'if (!detailPlanEvidenceSafe(plan)) return "";' in js
    assert 'if (!detailPlanEvidenceSafe(plan) || !planHasValidGeometry(plan)) return "";' in js
    assert "currentRealPlanForSymbol(symbol)" in js
    assert "entry_reference" in js
    assert "invalid_below" in js
    assert "Array.isArray(plan.targets)" in js
    assert "POSITION ALREADY OPEN" in js
    assert "duplicate entry" in js

    _, js, _ = _assets()
    assert 'entryNow: "NO"' in js
    assert "rootBlocker(c)" in js
    assert "Belum ada immutable current plan pada presentation source." in js
    assert "Coin belum memiliki current Rotation/BS opportunity pada Live snapshot." in js
    assert "Tidak ada plan geometry untuk entry dari surface observasional ini" in js


def test_ui3_sonar_uses_symbol_read_model_without_inventing_peak_memory():
    _, js, _ = _assets()
    assert 'fetch("/api/v2/sonar/" + encodeURIComponent(symbol)' in js
    assert "first_seen_at" in js
    assert '["Detection"' in js
    assert '["Current"' in js
    assert '["Peak"' in js
    assert "Sonar evidence is read-only detection context" in js
    assert "peak_sonar_state" in js
    assert "peak_attention_score" in js

    _, js, _ = _assets()
    assert "const requestSeq = ++state.detailRequestSeq;" in js
    assert "requestSeq !== state.detailRequestSeq" in js
    assert "state.selected?.symbol !== symbol" in js
    assert "state.detailRequestSeq += 1;" in js


def test_ui3_real_plan_risk_is_derived_only_from_real_geometry():
    _, js, _ = _assets()
    assert "Math.abs(entry - invalid) / entry * 100" in js
    assert "t1?.return_pct" in js
    assert "room_to_30d_high_pct" in js
    assert "score_liquidity" in js
