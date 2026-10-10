from pathlib import Path
P=Path(__file__).resolve().parents[1]/"spot_v4_web"
APP=(P/"app.py").read_text()
JS=(P/"static/app.js").read_text()
HTML=(P/"static/index.html").read_text()
CAND=(P/"static/candidate.html").read_text()

def test_macro_p1_compact_fields_retained():
    for name in ("reaction_source_status", "reaction_source_complete",
                 "reaction_missing_sources", "reaction_expected_event_id",
                 "reaction_latest_historical_event_id",
                 "macro_path_review_status", "macro_path_review_required",
                 "last_event_name", "last_event_observed_at_wib"):
        assert '"'+name+'"' in APP
    assert '"decision_authority": "NONE"' in APP
    assert '"execution_effect": "NONE"' in APP

def test_macro_p1_event_reaction_safety_and_p4_preserved():
    assert "const pathNeedsReview = macro.macro_path_review_required === true" in JS
    assert 'macro.macro_path_review_status === "REVIEW_REQUIRED_NEW_OFFICIAL_ACTUAL"' in JS
    assert 'macro.reaction_source_status === "PENDING_EVENT_REACTION"' in JS
    assert '"EVENT/REACTION MISMATCH"' in JS
    assert 'function openPrimarySonarSummary(row)' in JS
    assert 'id="primarySonarDialog"' in HTML
    assert 'id="candidateHistoryModal"' in CAND
    assert 'spot-p23-trading-lane-board-six-col-20261010-s5' in HTML
    assert 'spot-p23-trading-lane-board-six-col-20261010-s5' in CAND
