from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/index.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/app.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    return html, js, css


def _rotation_block(js):
    return js.split("function rotationSourceContract(row)", 1)[1].split("function readyPendingRows(payload)", 1)[0]


def test_fui2c_rotation_panel_keeps_source_identity_and_compact_schema():
    html, _, _ = _assets()
    assert "<h2>Rotation Candidates</h2>" in html
    assert "Current PRE-SIGNAL rows tetap dalam canonical presentation order" in html
    assert "UNIFIED dan RESERVE tetap dibedakan" in html
    assert "bukan Trade Decision Board" in html
    assert "bukan READY authority" in html
    assert "Rotasi / Gate BS" in html  # Rotation != canonical Movement Stage

    for heading in ("Coin", "Score", "Flow", "Freshness", "Move / Room"):
        assert f"<th>{heading}</th>" in html
    for removed in ("D1 / EMA50", "RS24/BTC", "RS7/BTC", "Taker Buy", "Generation"):
        assert f"<th>{removed}</th>" not in html


def test_fui2c_rotation_source_uses_only_rotation_candidates_no_generic_fallback():
    _, js, _ = _assets()
    block = _rotation_block(js)
    assert "Array.isArray(payload?.rotation_candidates)" in block
    assert "payload.candidates" not in block
    assert "rotationSourceContract(row).valid" in block


def test_fui2c_source_contract_distinguishes_unified_and_reserve_fail_closed():
    _, js, _ = _assets()
    block = _rotation_block(js)
    for token in (
        '"UNIFIED_OPPORTUNITY"',
        '"FRESH_ROTATION_RESERVE"',
        "canonical_identity_available",
        "reserve_discovery",
        "opportunity_id",
        '"INVALID_SOURCE"',
    ):
        assert token in block

    helpers = "function rotationSourceContract(row)" + block.split("function renderRows(payload)", 1)[0]
    script = """
""" + helpers + """
const payload={
 rotation_candidates:[
  {symbol:"U",presentation_scope:"UNIFIED_OPPORTUNITY",canonical_identity_available:true,reserve_discovery:false,opportunity_id:"UO-1",presentation_rank:1,source_rotation_rank:1},
  {symbol:"R",presentation_scope:"FRESH_ROTATION_RESERVE",canonical_identity_available:false,reserve_discovery:true,opportunity_id:null,presentation_rank:2,source_rotation_rank:4},
  {symbol:"BAD1",presentation_scope:"UNIFIED_OPPORTUNITY",canonical_identity_available:false,reserve_discovery:false,opportunity_id:"UO-X",presentation_rank:3},
  {symbol:"BAD2",presentation_scope:"FRESH_ROTATION_RESERVE",canonical_identity_available:false,reserve_discovery:true,opportunity_id:"UO-BAD",presentation_rank:4}
 ],
 candidates:[{symbol:"GENERIC"}]
};
console.log(JSON.stringify({
 rows:rotationSourceRows(payload).map(r=>r.symbol),
 unified:rotationSourceContract(payload.rotation_candidates[0]),
 reserve:rotationSourceContract(payload.rotation_candidates[1]),
 bad:rotationSourceContract(payload.rotation_candidates[2]),
 order:rotationSourceOrderStable(rotationSourceRows(payload))
}));
"""
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["rows"] == ["U", "R"]
    assert data["unified"]["kind"] == "UNIFIED" and data["unified"]["valid"] is True
    assert data["reserve"]["kind"] == "RESERVE" and data["reserve"]["valid"] is True
    assert data["bad"]["kind"] == "INVALID_SOURCE" and data["bad"]["valid"] is False
    assert data["order"] is True


def test_fui2c_preserves_incoming_presentation_order_without_resorting():
    _, js, _ = _assets()
    block = _rotation_block(js)
    render = block.split("function renderRows(payload)", 1)[1]
    assert "const rows = validRows.slice(0, 10);" in render
    assert ".sort(" not in render
    assert "c.presentation_rank ?? (idx + 1)" in render
    assert "source_rotation_rank" in render
    assert "rotationSourceOrderStable(validRows)" in render
    assert "source order preserved" in render
    assert "SOURCE ORDER WARNING" in render


def test_fui2c_row_provenance_is_retained_in_metadata_tooltip_and_visual_scope():
    _, js, css = _assets()
    block = _rotation_block(js)
    for token in (
        "tr.dataset.presentationRank",
        "tr.dataset.sourceRotationRank",
        "tr.dataset.presentationScope",
        "tr.dataset.opportunityId",
        "rotationSourceProvenanceText(c)",
        '"ROTATION_SOURCE"',
        "UNIFIED",
        "RESERVE",
    ):
        assert token in block or token in js
    assert ".rotation-source-provenance.unified" in css
    assert ".rotation-source-provenance.reserve" in css


def test_fui2c_selection_refresh_uses_valid_rotation_source_rows_and_source_label():
    _, js, _ = _assets()
    assert 'ROTATION_SOURCE: "Rotation Candidates · Source Pool"' in js
    assert "const visible = rotationSourceRows(state.payload || {});" in js
    candidate_lookup = js.split("function rotationCandidateForSymbol(symbol)", 1)[1].split("function currentExternalRow", 1)[0]
    assert "rotationSourceRows(state.payload || {})" in candidate_lookup
    assert "state.payload?.candidates" not in candidate_lookup


def test_fui2c_invalid_source_rows_are_excluded_and_panel_can_fail_closed():
    _, js, _ = _assets()
    block = _rotation_block(js)
    assert "Rotation source contract tidak valid; panel fail-closed." in block
    assert "invalid source excluded" in block


def test_fui2c_status_reports_unified_reserve_counts_and_presignal_scope():
    _, js, _ = _assets()
    block = _rotation_block(js)
    assert "UNIFIED " in block
    assert "RESERVE " in block
    assert "PRE-SIGNAL" in block


def test_fui2c_does_not_create_ready_or_execution_authority():
    _, js, _ = _assets()
    block = _rotation_block(js)
    assert "ready_pending_positions" not in block
    assert "active_signals" not in block
    assert "ENTRY NOW" not in block
    assert "buyOrder" not in block
    assert "sellOrder" not in block


def test_fui2c_assets_versioned():
    html, _, _ = _assets()
    assert "/static/app.js?v=spot-p4p8-m1-sonar-scroll-loader-20261011" in html
    assert "/static/app.css?v=spot-p4p8-m1-sonar-scroll-loader-20261011" in html
