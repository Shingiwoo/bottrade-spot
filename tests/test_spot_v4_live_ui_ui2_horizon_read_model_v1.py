from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def test_ui2_horizon_read_model_is_preserved_but_standalone_root_tables_are_removed():
    html, js, _ = _assets()
    assert "function renderHorizonDecisionModel(payload)" in js
    assert "function horizonExpectedStart(c, horizon)" in js
    assert 'id="fastHorizonRows"' not in html
    assert 'id="mediumHorizonRows"' not in html
    assert 'id="holdHorizonRows"' not in html
    assert "FAST · NEXT 15–60 MIN" not in html
    assert "MEDIUM · NEXT 2–8 HOURS" not in html
    assert "HOLD / FRESH TODAY · 8–24H" not in html


def test_ui2_projection_is_read_only_and_uses_existing_current_evidence():
    _, js, _ = _assets()
    block = js.split("function horizonNum", 1)[1].split("function rotationLaneBudgetHours", 1)[0]

    assert "function horizonProjectionScore(c, horizon)" in js
    assert "function horizonExpectedStart(c, horizon)" in js
    assert "function horizonTriggerHint(c)" in js
    assert "function horizonPotential(c)" in js
    assert "UI_DECISION_PROJECTION_V1 · relative ranking · no READY mutation" in js

    for evidence in (
        "change_1h_pct",
        "change_4h_pct",
        "volume_accel_1h",
        "volume_accel_4h",
        "taker_buy_ratio_1h",
        "rs_24h_vs_btc_pct",
        "rs_7d_vs_btc_pct",
        "room_to_30d_high_pct",
        "flow_state",
        "freshness_state",
        "sonar_state",
    ):
        assert evidence in block

    assert 'reasons.has("1H_BOS")' in block
    assert 'reasons.has("1H_NEAR_BOS")' in block
    assert 'return "—";' in block
    assert "entry_reference" not in block
    assert "invalid_below" not in block
    assert "TP1" not in block
    assert "ready_mutation" not in block
    assert "stream.binance.com" not in block
    assert "api.binance.com" not in block


def test_ui2_keeps_expected_start_potential_and_capture_horizon_separate():
    _, js, _ = _assets()
    assert '"15–30m · ACTIVE"' in js
    assert '"30–60m · BUILDING"' in js
    assert '">60m · WAIT"' in js
    assert '"2–4h · ACTIVE"' in js
    assert '"4–8h · BUILDING"' in js
    assert '">8h · WAIT"' in js
    assert '"15–60m · EVIDENCE GAP"' in js
    assert '"2–8h · EVIDENCE GAP"' in js
    assert '"8–24h · HEALTHY"' in js
    assert 'role: "FAST_CASHFLOW", capture: "2–12h"' in js
    assert 'role: "CONTINUATION_CARRY", capture: "1–2d"' in js
    assert 'role: "FRESH_EXPANSION", capture: "8–24h review"' in js
    assert '"HIGH ROOM"' in js
    assert '"MEDIUM ROOM"' in js
    assert '"LIMITED ROOM"' in js


def test_ui2_rows_are_relative_top5_and_share_candidate_selection_shell():
    _, js, css = _assets()
    assert '.sort((a, b) => b.score - a.score)' in js
    assert ".slice(0, 5)" in js
    assert 'source: "HORIZON_FAST"' in js
    assert 'source: "HORIZON_MEDIUM"' in js
    assert 'source: "HORIZON_HOLD"' in js
    assert 'openCandidateWorkspace(c, meta.source)' in js
    assert 'const decisionSource = source.startsWith("DECISION_");' in js
    assert 'if (tupleComplete && (exactPlanSource || decisionSource))' in js
    assert "renderHorizonDecisionModel(state.payload || {});" in js
    assert ".horizon-grid" in css
    assert ".horizon-table" in css
