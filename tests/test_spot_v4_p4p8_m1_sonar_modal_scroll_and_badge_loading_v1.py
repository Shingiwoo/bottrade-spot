"""P4/P8 M1 add-on: one-scroll Sonar modal and bounded evidence loading."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"spot_v4_web/static"
JS=(ROOT/"app.js").read_text()
CSS=(ROOT/"app.css").read_text()
HOME=(ROOT/"index.html").read_text()
M1=(ROOT/"candidate.html").read_text()

def test_one_scroll_region_not_nested_dialog_scrollbars():
    assert '.primary-sonar-dialog {overflow:hidden;overscroll-behavior:contain;}' in CSS
    assert '.primary-sonar-shell {min-height:0;overflow:hidden;}' in CSS
    assert '.primary-sonar-head,.primary-sonar-actions {flex:0 0 auto;}' in CSS
    assert 'flex:1 1 auto;min-height:0;overflow-x:hidden;overflow-y:auto;' in CSS
    assert 'overscroll-behavior:contain;scrollbar-gutter:stable;' in CSS
    for token in ('primarySonarDialogTitle','primarySonarMilestones','primarySonarDetailBtn','primarySonarRefreshBtn'):
        assert 'id="'+token+'"' in HOME

def test_primary_four_badge_bounded_wait_and_symbol_identity():
    assert 'PRIMARY_SONAR_BADGE_WAIT_MS = 16000' in JS
    assert 'el.dataset.sonarStepSymbol===symbol' in JS
    assert 'setTimeout(()=>{' in JS
    assert 'STEP DATA_UNAVAILABLE · RECHECK' in JS
    assert 'Jurnal Sonar belum dapat diverifikasi' in JS
    assert 'clearTimeout(timer)' in JS
    assert 'if(isCurrent())applyPrimarySonarBadge(el,evidence)' in JS
    assert 'attachPrimarySonarBadge(row.symbol,sonarBadge)' in JS
    assert 'function primarySonarReadyEvent(' in JS
    assert 'CANONICAL_READY_EMITTED' in JS
    assert 'bukan current READY' in JS

def test_unrelated_current_manual_review_still_exists():
    assert 'id="candidateManualReview"' in M1
    assert 'spot-p4p8-current-manual-review-m1-20261011' in M1
    assert 'spot-p4p8-m1-sonar-scroll-loader-20261011' in HOME
