"""P4-only root priority card Step evidence and in-page modal contract."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]/"spot_v4_web"/"static"
HTML=(ROOT/"index.html").read_text()
JS=(ROOT/"app.js").read_text()
CSS=(ROOT/"app.css").read_text()

def test_priority_card_layout_unchanged_add_only_evidence_badge():
    assert "function renderPrimary4(payload)" in JS
    assert "for (let slot = 1; slot <= 4; slot += 1)" in JS
    assert "primary-candidate-card" in JS
    # Sesi 8 localized the operator labels without changing semantics.
    for key in ["<dt>ALASAN</dt>","<dt>HAMBATAN</dt>","<dt>PEMICU</dt>"]:
        assert key in JS
    assert "primary-arm-alert" in JS
    assert "armBlockerAlert(row, alertButton)" in JS
    assert 'openPrimarySonarSummary(row)' in JS
    assert 'attachPrimarySonarBadge(row.symbol,sonarBadge)' in JS
    assert "primary-sonar-step" in CSS
    assert "primary4-grid" in CSS

def test_step_3_strict_event_contract_and_no_pending_promotion():
    assert 'row.event==="CANONICAL_READY_EMITTED"' in JS
    assert 'row?.source==="CANONICAL_PLAN"' in JS
    assert '["opportunity_id","generation_id","signal_id","plan_hash"]' in JS
    assert 'row.event==="ENTRY_DECISION_CHANGED"' in JS
    assert "PRIMARY_SONAR_SETUP.has" in JS
    assert "primarySonarClassification" in JS
    assert 'source,"ALL"' not in JS
    assert '"STEP BELUM TERVERIFIKASI"' in JS
    assert 'row.plan_status' not in JS.split("function primarySonarClassification(",1)[1].split("function collectPrimarySonarEvidence",1)[0]

def test_modal_navigation_and_existing_workspace_page():
    assert '<dialog id="primarySonarDialog"' in HTML
    assert 'id="primarySonarCloseBtn"' in HTML
    assert 'id="primarySonarDetailBtn"' in HTML
    assert 'id="primarySonarRefreshBtn"' in HTML
    assert "compactMilestones(evidence.summary)" in JS
    assert "compactConclusion(evidence.summary,entries)" in JS
    assert 'dialog.showModal()' in JS
    assert 'openCandidateWorkspace(primarySonarSelection.row,"PRIMARY4")' in JS
    assert 'closePrimarySonarDialog' in JS
    assert 'refreshPrimarySonarDialog' in JS
    assert "function candidateWorkspaceUrl(selection)" in JS
    assert '"/candidate?" + params.toString()' in JS
    assert '"READY"' not in JS.split("function refreshPrimarySonarDialog(",1)[1].split("function renderPrimary4(",1)[0]

def test_p4_existing_source_and_current_production_unchanged_by_ui_code():
    assert "function primarySonarEvidence(symbol,force=false)" in JS
    assert 'source:"PRIMARY4"' in JS
    assert 'p.read_only===true' in JS
    assert 'p.execution_effect==="NONE"' in JS
    assert 'p.current_ready_authority==="NONE"' in JS
    assert 'p.historical_price_status==="HISTORICAL_PRICE_UNAVAILABLE"' in JS
    assert 'page<6' in JS
    assert 'PRIMARY_SONAR_TTL_MS = 120000' in JS
