from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def test_ui3_candidate_detail_uses_required_01_to_06_reading_order():
    html, js, css = _assets()
    assert 'id="candidateDetailTitle"' in html
    render_block = js.split("function renderCandidateDetailV2", 1)[1].split("async function loadCandidateSonar", 1)[0]
    positions = [render_block.index(f'data-detail-section="{n:02d}"') for n in range(1, 5)]
    assert positions == sorted(positions)
    assert render_block.index("detailSignalPlanHtml(plan)") > positions[-1]
    assert render_block.index("detailRiskHtml(c, plan)") > render_block.index("detailSignalPlanHtml(plan)")
    for label in (
        "CURRENT CONDITION",
        "SONAR / EARLY DETECTION",
        "CURRENT ACTIONABILITY",
        "NEXT CONDITION",
        "SIGNAL / TRADE PLAN",
        "RISK / TARGET / ROOM",
    ):
        assert label in js
    assert ".candidate-detail-v2" in css
    assert "@media (max-width:760px)" in css


def test_ui3_signal_and_risk_sections_require_real_open_plan_geometry():
    _, js, _ = _assets()
    assert "function planHasValidGeometry(plan)" in js
    assert 'if (!planHasValidGeometry(plan)) return "";' in js
    assert "activePlanForSymbol(symbol)" in js
    assert "entry_reference" in js
    assert "invalid_below" in js
    assert "Array.isArray(plan.targets)" in js
    assert "POSITION ALREADY OPEN" in js
    assert "duplicate entry" in js


def test_ui3_pre_ready_actionability_and_next_condition_remain_fail_closed():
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
    assert "Current State" in js
    assert "Current Score" in js
    assert "Peak State" in js
    assert "Peak Score" in js
    assert "Peak memory 24H:" in js
    assert "History tidak pernah dikonversi menjadi entry authority." in js
    assert "peak_sonar_state" in js
    assert "peak_attention_score" in js


def test_ui3_ignores_late_sonar_response_after_symbol_changes_or_clear():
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
