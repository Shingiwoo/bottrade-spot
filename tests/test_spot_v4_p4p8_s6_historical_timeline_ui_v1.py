"""P4/P8 S6 historical event chronology; no fabricated current READY/T0."""
from pathlib import Path

R=Path(__file__).resolve().parents[1]/"spot_v4_web"/"static"
HOME=(R/"index.html").read_text()
WORKSPACE=(R/"candidate.html").read_text()
JS=(R/"app.js").read_text()
CW=(R/"candidate-workspace.js").read_text()
CSS=(R/"candidate-workspace.css").read_text()

def test_event_ordinals_are_not_step_trading_authority():
    assert "id=\"primarySonarCurrentStatus\"" in HOME
    assert "EVENT 1–3 = urutan waktu" in HOME
    assert 'id="primarySonarMilestones"' in HOME
    assert "EVENT 1–3 menunjukkan urutan waktu" in WORKSPACE
    assert 'id="candidateHistoryMilestones"' in WORKSPACE
    assert "STEP 3 · RENCANA TERCATAT" in JS
    assert "EVENT historis (bukan STEP trading)" in JS
    assert 'source:"CANONICAL_PLAN"' in JS
    assert "canonical READY/PAPER belum diverifikasi dalam modal histori" in JS

def test_event_timestamps_sources_provenance_and_wait_reason():
    for j in (JS,CW):
        assert 'timeZone:"Asia/Jakarta"' in j
        assert 'hour:"2-digit", minute:"2-digit"' in j
        assert 'row.price_source==="VERIFIED_HISTORICAL_PRICE"' in j
        assert 'source_identity' in j
        assert 'ranked.filter(x=>x.row.source==="SONAR_DECISION")' in j
        assert 'Number.isFinite(Date.parse(row.observed_at))' in j
        assert 'return picked.sort((a,b)=>Date.parse(a.observed_at)-Date.parse(b.observed_at)).slice(0,3);' in j
    for marker in ("orderVisibleHistoricalEvents();", "DATA_UNAVAILABLE", "UNLINKED ACROSS SOURCES",
                   "alasan/blocker", 'row.source==="CANONICAL_PLAN"', "EVENT "+'"+(i+1)'):
        assert marker in CW

def test_bounded_pagination_source_filters_and_api_authority_unchanged():
    assert 'new URLSearchParams({offset:String(offset), limit:String(spec.limit), source})' in CW
    assert 'packet.execution_effect !== "NONE"' in CW
    assert 'packet.current_ready_authority !== "NONE"' in CW
    assert 'packet.historical_price_status !== "HISTORICAL_PRICE_UNAVAILABLE"' in CW
    assert "workspaceSelectionIdentityMatches" in CW
    assert "orderVisibleHistoricalEvents()" in CW
    assert "loadPrimarySonarCurrentStatus" in JS
    assert 'packet.ui?.decision_authority!=="NONE"' in JS
    assert 'at>Date.now()+60000 || Date.now()-at>300000' in JS

def test_only_existing_ui_and_four_candidate_cards():
    assert 'id="primary4Grid"' in HOME
    assert 'id="decisionBoardRows"' in HOME
    assert 'id="focusedPositionRows"' in HOME
    assert 'id="liveAlertPager"' in HOME
    assert 'id="candidateHistoryModal"' in WORKSPACE
    assert 'id="candidateHistoryMoreBtn"' in WORKSPACE
    assert 'id="reviewCandidateManualBtn"' in WORKSPACE
    assert "candidate-history-sequence" in CSS
    version="spot-p4p8-m1-sonar-scroll-loader-20261011"
    assert f'/static/app.js?v={version}' in HOME
    assert f'/static/app.css?v={version}' in HOME
    assert '/static/candidate-workspace.js?v=spot-p4p8-current-manual-review-m1-20261011' in WORKSPACE
    assert '/static/candidate-workspace.css?v=spot-p4p8-current-manual-review-m1-20261011' in WORKSPACE
