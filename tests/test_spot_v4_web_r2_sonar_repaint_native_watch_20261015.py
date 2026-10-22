"""UI-only fixes cannot promote Native WATCH or reset Sonar request lifetime."""
from pathlib import Path
import re
S=Path(__file__).resolve().parents[1]/'spot_v4_web/static'
JS=(S/'app.js').read_text()
HTML=(S/'index.html').read_text()

def test_cached_per_symbol_sonar_deadline_never_resets_on_card_repaint():
    fn=JS.split('function attachPrimarySonarBadge(symbol,el){',1)[1].split('\nfunction renderPrimarySonarDialog(',1)[0]
    assert 'const pendingEvidence=primarySonarEvidence(symbol);' in fn
    assert 'const entry=primarySonarCache.get(symbol);' in fn
    assert 'entry?.pending ? Math.max(0, Date.now()-entry.at)' in fn
    assert 'PRIMARY_SONAR_BADGE_WAIT_MS-elapsed' in fn
    assert 'if(entry?.pending && remaining===0)unavailable(' in fn
    assert 'STEP DATA_UNAVAILABLE · RECHECK' in JS
    assert 'pendingEvidence.then(' in fn
    assert 'if(isCurrent())applyPrimarySonarBadge(el,evidence)' in fn
    assert 'primarySonarEvidence(symbol).then(' not in fn

def test_native_watch_current_not_primary_reordering_or_ready():
    fn=JS.split('function renderPrimary4(payload) {',1)[1].split('\nfunction reconciliationGroup(',1)[0]
    assert 'const nativeStatus = $("reconciliationNativeWatchStatus")' in fn
    assert 'row?.native_watch_status === "EXACT_CURRENT_OWNER_WATCH_ONLY"' in fn
    assert 'row?.native_pattern_lane_watch' in fn
    assert 'reconciliationRows(payload).filter(' in fn
    assert 'observational, NOT READY' in fn
    assert 'no exact-current owner evidence · NOT READY' in fn
    assert 'Stage current unchanged' in fn
    assert 'id="reconciliationNativeWatchStatus"' in HTML
    assert '.slice(0, 16)' in JS
    assert 'function operatorReconciliationDisposition(row, payload)' in JS
    assert 'current_disposition' in JS

def test_browser_cache_busted_and_no_new_execution_controls():
    # The active Web changed cache-buster versions; validate the invariant,
    # not a retired 2026-10-15 asset revision.
    assert re.search(r'/static/app\\.js\\?v=[A-Za-z0-9][A-Za-z0-9_-]{5,}', HTML)
    assert 'id="reconciliationNativeWatchStatus"' in HTML
    assert 'function operationalExplanation(row)' in JS
    assert '<small><b>WHY</b> ${safeText(op.why)}</small>' in JS
    assert '<small><b>BLOCKER</b> ${safeText(op.blocker)}</small>' in JS
    assert '<small><b>NEXT</b> ${safeText(op.next)}</small>' in JS
    for token in ('ready_mutation','paper_mutation','be_mutation','live_order_change'):
        assert token not in JS.split('const nativeStatus = $("reconciliationNativeWatchStatus")',1)[1].split('\n}',1)[0]
