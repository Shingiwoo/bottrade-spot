"""P4 S2 product contract: existing Workspace, compact read-only historical UI."""
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]/"spot_v4_web"/"static"
HTML=(ROOT/"candidate.html").read_text()
JS=(ROOT/"candidate-workspace.js").read_text()
CSS=(ROOT/"candidate-workspace.css").read_text()

def test_main_history_exact_product_contract_and_existing_page():
    assert HTML.count('id="candidateHistoryMilestones"')==1
    assert HTML.count('id="candidateHistoryConclusion"')==1
    assert HTML.count('id="candidateHistoryDetailBtn"')==1
    assert '>Perbarui Data &amp; Buka Detail</button>' in HTML
    assert 'id="candidateHistoryModal"' in HTML
    assert HTML.count('id="candidateHistoryRows"')==1
    assert HTML.count('id="candidateHistorySource"')==1
    assert HTML.count('id="candidateHistoryMoreBtn"')==1
    assert 'aria-modal="true"' in HTML
    assert '<th>Δ Rank</th>' not in HTML

def test_main_milestones_are_bounded_and_causality_fail_closed():
    assert 'return picked.sort((a,b)=>Date.parse(a.observed_at)-Date.parse(b.observed_at)).slice(0,3);' in JS
    assert 'Array.isArray(packet?.events)' in JS
    assert 'Date.parse(row.observed_at)' in JS
    assert 'EVENT historis' in JS or 'orderVisibleHistoricalEvents' in JS
    assert 'source === "SONAR_DECISION"' in JS
    assert 'row.from !== row.to' in JS
    assert 'kelayakan entry pada kondisi sekarang belum diverifikasi' in JS
    assert 'row.price_source==="VERIFIED_HISTORICAL_PRICE"' in JS
    assert '"Harga T0: DATA_UNAVAILABLE' in JS
    assert 'packet.execution_effect !== "NONE"' in JS
    assert 'packet.current_ready_authority !== "NONE"' in JS

def test_modal_keyboard_pagination_revalidation_and_copy_protected():
    assert 'historyModalReturnFocus' in JS
    assert 'if (event.key === "Tab" && !$("candidateHistoryModal").hidden)' in JS
    assert 'if (event.key === "Escape")' in JS
    assert 'closeWorkspaceModal("candidateHistoryModal")' in JS
    assert "document.querySelectorAll(\"[data-modal-close]\")" in JS
    assert 'new URLSearchParams({offset:String(offset), limit:String(spec.limit), source})' in JS
    assert 'source === "ALL") renderCompactHistory(packet)' in JS
    assert 'function renderHistoryEvent(row)' in JS
    assert 'technical.className="candidate-history-technical"' in JS
    assert 'const symbol = workspaceState.symbol;' in JS
    assert 'await loadWorkspaceSymbol(symbol, "MANUAL_REANALYSIS", {updateUrl:false});' in JS
    assert 'function workspaceSelectionIdentityMatches' in JS
    assert '.candidate-history-modal-body .candidate-discovery-row' in CSS
    assert '@media(max-width:650px)' in CSS
