from pathlib import Path
S=Path(__file__).resolve().parents[1]/"spot_v4_web"/"static"
JS=(S/"app.js").read_text()
CSS=(S/"app.css").read_text()
H=(S/"index.html").read_text()
C=(S/"candidate.html").read_text()

def test_macro_health_git_evidence_preserved():
    for token in (
        "const hasIncompleteEvidence = degraded.length > 0 || macro.source_complete === false",
        "rawStatus === \"AVAILABLE\" && hasIncompleteEvidence",
        "minsRaw == null || minsRaw === \"\" ? null : Number(minsRaw)",
        "macro.minutes_to_event == null || macro.minutes_to_event === \"\"",
        "const reactionPending = macroView.hasEventMismatch || !macro.reaction_snapshot_id",
        'rows.find(x => x?.source === "MACRO_EVENT_STATE")',
        'status === "PARTIAL" ? "partial"',
    ):
        assert token in JS
    assert "Number.isFinite(Number(macro.minutes_to_event))" not in JS
    assert '.macro-context-cell[data-macro-status="partial"]' in CSS
    assert '.primary-macro-line.partial' in CSS

def test_p1_p4_combined_design_preserved_after_macro_merge():
    assert JS.count("function macroPresentationContext(")==1
    assert JS.count("function renderPrimary4(")==1
    assert JS.count("function renderPrimarySonarDialog(")==1
    assert 'openPrimarySonarSummary(row)' in JS
    assert 'attachPrimarySonarBadge(row.symbol,sonarBadge)' in JS
    assert 'id="primarySonarDialog"' in H
    assert 'id="candidateHistoryModal"' in C
    assert 'spot-p23-trading-lane-board-six-col-20261010-s5' in H
    assert 'spot-p23-trading-lane-board-six-col-20261010-s5' in C
