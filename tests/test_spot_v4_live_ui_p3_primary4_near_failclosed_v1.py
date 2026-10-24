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


def test_p3_primary4_and_quick_lens_use_m37_tradeability_without_forging_ready():
    source = JS.read_text(encoding="utf-8")
    assert "function primaryTradeabilityPresentation(row, payload)" in source
    assert '"READY · CANONICAL"' in source
    assert '"NEAR ENTRY · M19 QUALIFIED"' in source
    assert '"REENTRY · M19 RECLAIM"' in source
    assert '["NEAR_ENTRY","REENTRY"].includes(String(row?.primary4_tradeability_state || ""))' in source
    assert 'if (!quickLensMatches(row, payload)) card.classList.add("lens-dim");' in source
    assert 'const presentation = primaryTradeabilityPresentation(row, payload);' in source
    assert "primaryRowForSlot(payload, slot)" in source
