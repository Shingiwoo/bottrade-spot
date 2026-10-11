from pathlib import Path
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]


def _assets():
    html = (ROOT / "spot_v4_web/static/candidate.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/candidate-workspace.css").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/candidate-workspace.js").read_text(encoding="utf-8")
    return html, css, js


def test_ui1_compacts_search_and_moves_helper_to_tooltip():
    html, _, _ = _assets()
    search = html.split('id="candidateSearchForm"', 1)[1].split("</form>", 1)[0]
    assert "Open Candidate" not in search
    assert 'class="sr-only" type="submit"' in search
    assert 'id="candidateSearchHelpBtn"' in search
    assert 'data-tooltip="Binance Spot USDT · Unicode symbol supported' in search
    assert 'id="candidateSearchHint" class="sr-only"' in search


def test_ui1_keeps_five_market_context_metrics_and_compacts_selected_symbol():
    html, _, _ = _assets()
    context = html.split('aria-label="Candidate market context"', 1)[1].split("</div>\\n\\n    <section", 1)[0]
    assert context.count('class="compact-context-item"') == 5
    assert 'class="candidate-inline-status"' in html
    assert 'id="cwBsCandidate"' in html
    assert 'id="cwCurrentPlan"' in html
    assert 'id="cwProvenance" class="sr-only"' in html
    assert "<span>Charts</span>" not in html
    assert "<span>Alerts</span>" not in html


def test_ui1_alert_and_candidate_detail_are_modal_only():
    html, _, js = _assets()
    assert 'id="alertModal"' in html
    assert 'id="candidateDetailModal"' in html
    assert 'id="openAlertModalBtn"' in html
    assert 'id="openCandidateDetailBtn"' in html
    assert "candidate-alert-panel" not in html
    assert "candidateDetailDisclosure" not in html
    assert 'openWorkspaceModal("alertModal"' in js
    assert 'openWorkspaceModal("candidateDetailModal"' in js
    assert 'event.key === "Escape"' in js


def test_ui1_custom_select_replaces_native_dropdown_presentation():
    html, css, js = _assets()
    for select_id in ("alertType", "alertCondition", "alertExpiry"):
        assert f'id="{select_id}" data-ui-select="alert"' in html
    assert ".native-select-source" in css
    assert ".ui-select-menu" in css
    assert "function enhanceUiSelect(select)" in js
    assert "function syncUiSelect(select)" in js
    assert 'select.classList.add("native-select-source")' in js
    assert 'select.dispatchEvent(new Event("change", {bubbles:true}))' in js


def test_ui1_chart_timeframe_is_button_menu_not_native_select():
    html, css, js = _assets()
    assert "data-chart-interval=" not in html
    assert html.count("data-chart-tf-trigger=") == 3
    assert html.count("data-chart-tf-menu=") == 3
    assert html.count("data-chart-interval-option=") == 18
    assert ".chart-tf-trigger" in css
    assert ".chart-tf-menu" in css
    assert "function setChartInterval(slot, interval)" in js
    assert 'document.querySelectorAll("[data-chart-interval-option]")' in js


def test_ui1_chart_is_visually_taller():
    _, css, _ = _assets()
    refined = css.split("/* UI refinement v1", 1)[1]
    assert "min-height:390px;" in refined
    assert "height:min(48vh,520px);" in refined
    assert "min-height:430px;" in refined


def test_ui1_saved_alert_terminal_rows_can_delete_but_armed_cannot():
    _, _, js = _assets()
    start = js.index("async function deleteAlert(id) {")
    end = js.index("\n}", start) + 2
    block = js[start:end]
    script = r'''
const workspaceState={alerts:{rows:[
  {id:"armed",status:"ARMED"},
  {id:"done",status:"TRIGGERED"},
  {id:"expired",status:"EXPIRED"}
]}};
function persistAlertRows(){}
function renderAlertRows(){}
let allowServerDelete = true;
async function syncManualAlertServer(row, action) {
  if (action !== "DELETE" || row.status === "ARMED") throw Error("invalid sync request");
  return allowServerDelete;
}
''' + block + r'''
(async () => {
  await deleteAlert("armed");
  const afterArmed=workspaceState.alerts.rows.map(x=>x.id);
  allowServerDelete=false;
  await deleteAlert("done");
  const afterFailedSync=workspaceState.alerts.rows.map(x=>x.id);
  allowServerDelete=true;
  await deleteAlert("done");
  const afterDone=workspaceState.alerts.rows.map(x=>x.id);
  console.log(JSON.stringify({afterArmed,afterFailedSync,afterDone}));
})().catch(e => { console.error(e);process.exitCode=1; });
'''
    result = subprocess.run(["node", "-e", script], cwd=ROOT, capture_output=True, text=True, check=True)
    data = json.loads(result.stdout)
    assert data["afterArmed"] == ["armed", "done", "expired"]
    assert data["afterFailedSync"] == ["armed", "done", "expired"]
    assert data["afterDone"] == ["armed", "expired"]
    assert 'data-alert-delete="' in js
    assert 'row.status === "ARMED"' in block
    assert '/static/icons/trash3.svg' in js


def test_ui1_bell_badge_tracks_saved_alert_count():
    html, _, js = _assets()
    assert 'id="alertBadge"' in html
    assert 'badge.textContent = String(rows.length);' in js
    assert 'badge.hidden = rows.length === 0;' in js
    assert 'workspaceState.alerts.rows.length ? "saved" : "create"' in js


def test_ui1_uses_local_bootstrap_icon_assets():
    html, _, _ = _assets()
    for icon in ("bell.svg", "chevron-down.svg", "x-lg.svg", "trash3.svg", "info-circle.svg"):
        path = ROOT / "spot_v4_web/static/icons" / icon
        assert path.exists(), icon
        assert "<svg" in path.read_text(encoding="utf-8")
    assert '/static/icons/bell.svg' in html
    assert '/static/icons/info-circle.svg' in html


def test_ui1_no_browser_binance_or_authority_change():
    _, _, js = _assets()
    lower = js.lower()
    assert "api.binance.com" not in lower
    assert "binance.vision" not in lower
    assert "wss://stream.binance" not in lower
    assert "function buildAlertDraft()" in js
    assert "async function armValidatedCustomPlan()" in js
