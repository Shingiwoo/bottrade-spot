"""P3 Primary-4 fail-closed presentation regression (no BS mutation)."""
from pathlib import Path

JS = Path(__file__).resolve().parents[1] / "spot_v4_web/static/app.js"


def test_p3_primary4_operator_status_consistent_with_board_near_gate():
    source = JS.read_text(encoding="utf-8")
    guard = source.split("function verifiedNearForPresentation(", 1)[1].split(
        "function operatorReconciliationDisposition(", 1
    )[0]
    assert "CURRENT_BS_EXACT_GENERATION" in guard
    assert '"NEAR_ENTRY"' in guard
    assert "row?.generation_id" in guard
    assert "decisionCurrentGenerationForCandidate" in guard
    assert "decisionActionForCandidate" in guard
    assert 'owner).filter === "NEAR"' in guard
    assert "matches.length !== 1" in guard


def test_p3_primary4_and_quick_lens_fail_closed_on_unverified_near():
    source = JS.read_text(encoding="utf-8")
    guard = source.split("function operatorReconciliationDisposition(", 1)[1].split(
        "function renderQuickLensState()", 1
    )[0]
    assert "verifiedNearForPresentation(row, payload)" in guard
    assert '"WATCH · BS NEAR UNVERIFIED"' in guard
    assert 'if (lens === "NEAR_ENTRY" && !verifiedNearForPresentation(row, payload)) return false;' in guard
    assert 'if (!quickLensMatches(row, payload)) card.classList.add("lens-dim");' in source
    assert ".filter(row => quickLensMatches(row, payload))" in source
    assert 'const presentation = operatorReconciliationDisposition(row, payload);' in source
    assert 'Reconciliation proximity only · no entry authority' in source
    assert "primaryRowForSlot(payload, slot)" in source
