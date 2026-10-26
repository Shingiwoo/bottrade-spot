from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INDEX = ROOT / "spot_v4_web/static/index.html"
JS = ROOT / "spot_v4_web/static/app.js"
CSS = ROOT / "spot_v4_web/static/app.css"


def test_k3_live_funnel_shell_is_present_and_primary4_is_focal():
    html = INDEX.read_text(encoding="utf-8")
    assert 'id="primary4Grid"' in html
    assert 'id="windowContextDetail"' in html
    assert 'id="reconciliationGroupRows"' in html
    assert 'data-quick-lens="BEST_NOW"' in html
    assert 'data-quick-lens="NEAR_ENTRY"' in html
    assert 'data-quick-lens="ONE_BLOCKER"' in html
    assert 'data-quick-lens="MULTI_SOURCE"' in html
    assert 'data-quick-lens="NON_CHASE"' in html
    assert 'data-quick-lens="EXTERNAL_LEAD"' in html
    # FPI-6 operator layout intentionally moves Live Alert + Focused Positions
    # above the Primary-4 funnel so the newest alarms/manual positions are visible
    # without scrolling.
    assert html.index('id="customSignalRows"') < html.index('id="focusedPositionRows"')
    assert html.index('id="focusedPositionRows"') < html.index('id="primary4Grid"')
    assert "/static/app.css?v=" in html
    assert "/static/app.js?v=" in html


def test_k3_uses_frozen_wib_priors_without_hard_gate_semantics():
    js = JS.read_text(encoding="utf-8")
    for value in (
        'code: "A", start: 6, end: 9',
        'code: "B", start: 12, end: 15',
        'code: "C", start: 18, end: 21',
        'code: "D", start: 21, end: 24',
    ):
        assert value in js
    assert "historical operator context only" in js
    assert "outside A–D is not NO-TRADE" in js
    assert "A–D >=10% continuation 33.4% vs 27.9% other hours" in js


def test_k3_consumes_existing_live_root_only_and_does_not_add_market_fetcher():
    js = JS.read_text(encoding="utf-8")
    assert "function renderLiveFunnel(payload)" in js
    assert "payload?.candidate_reconciliation?.rows" in js
    assert "payload?.market_reference || {}" in js
    assert "payload?.rotation_candidates" in js
    # K3 rendering is invoked from the existing /api/v3/live-root load path.
    assert 'fetch("/api/v3/live-root"' in js
    k3_start = js.index("function renderWindowContext(payload)")
    k3_end = js.index("function primaryRowForSlot")
    window_context = js[k3_start:k3_end]
    assert "fetch(" not in window_context


def test_k3_quick_lens_is_presentation_only_and_does_not_hide_primary_slots():
    js = JS.read_text(encoding="utf-8")
    assert "function quickLensMatches(row, payload)" in js
    assert 'verifiedNearForPresentation(row, payload)' in js
    assert 'if (lens === "NEAR_ENTRY" && !verifiedNearForPresentation(row, payload)) return false;' in js
    assert "Primary-4 dimmed, not removed." in js
    assert 'card.classList.add("lens-dim")' in js
    assert "renderLiveFunnel(state.payload || {})" in js
    assert "decision_authority" not in js[js.index("function quickLensMatches"):js.index("function renderWindowContext")]


def test_k3_preserves_exact_opportunity_handoff_to_candidate_workspace():
    js = JS.read_text(encoding="utf-8")
    # P3 passes the exact tuple only when complete; discovery rows must
    # never produce synthetic READY identity from a partial opportunity ID.
    assert 'const params = new URLSearchParams({ symbol, source });' in js
    assert 'opportunity_id: selection?.opportunity_id || selection?.opportunityId || identity.opportunity_id || identity.opportunityId' in js
    assert 'const tupleComplete = Object.values(values).every(value => String(value || "").trim());' in js
    assert 'if (tupleComplete && (exactPlanSource || decisionSource)) {' in js
    assert 'if (exactPlanSource) params.set("require_exact_identity", "1");' in js
    assert 'openCandidateWorkspace(row, "PRIMARY4")' in js
    assert 'openCandidateWorkspace(row, "RECONCILIATION_"' in js


def test_k3_mobile_cards_and_grouping_css_exist():
    css = CSS.read_text(encoding="utf-8")
    assert ".primary4-grid" in css
    assert ".primary-candidate-card" in css
    assert ".reconciliation-group-rows" in css
    assert "@media (max-width: 680px)" in css


def test_k3_primary4_renders_only_populated_slots_node_smoke():
    """Five count states plus sparse slots; retain authoritative slot positions."""
    import shutil
    import subprocess

    if not shutil.which("node"):
        # The source contract still gets a static check when Node is unavailable.
        js = JS.read_text(encoding="utf-8")
        assert "for (const { slot, row } of filledSlots)" in js
        assert 'if (!filledSlots.length)' in js
        return

    js = JS.read_text(encoding="utf-8")
    start = js.index("function renderPrimary4(payload) {")
    end = js.index("\nfunction reconciliationGroup(", start)
    render_function = js[start:end]
    harness = r"""
const vm = require("node:vm");
const fs = require("node:fs");
const renderSource = fs.readFileSync(0, "utf8");
const patterns = [[], [1], [1,2], [1,2,3], [1,2,3,4], [2,4]];
for (const slots of patterns) {
  const container = { children: [], replaceChildren(){this.children=[];},
    appendChild(child){this.children.push(child);} };
  const context = {
    $: id => id === "primary4Grid" ? container : null,
    document: { createElement(tag) { return {
      tagName: tag.toUpperCase(), className: "", classList: {add(){}},
      dataset: {}, innerHTML: "", textContent: "",
      querySelector(){return {insertAdjacentElement(){},addEventListener(){},disabled:false};}
    }; } },
    primaryRowForSlot: (_, slot) => slots.includes(slot) ? {symbol:"TEST"+slot+"USDT"} : null,
    macroPresentationContext: () => ({tone:"neutral",label:"Research only"}),
    quickLensMatches: () => true,
    primaryTradeabilityPresentation: () => ({label:"WATCH",className:"watch",verified:false}),
    operationalExplanation: () => ({why:"WAIT",blocker:"M19",next:"WAIT",blockerCode:"M19",nextCondition:"WAIT"}),
    safeText: value => String(value),
    reconciliationSources: () => "BS",
    localTime: value => value,
    primaryMtfFacts: () => "",
    blockerAlertSpec: () => null,
    attachPrimarySonarBadge: () => {},
    openPrimarySonarSummary: () => {}
  };
  const render = vm.runInNewContext(renderSource+"\nrenderPrimary4", context);
  render({candidate_reconciliation:{selection:{selected_count:slots.length}}});
  const actual = container.children.filter(c=>c.tagName==="ARTICLE");
  const ranks = actual.map(c=>Number((c.innerHTML.match(/class="primary-slot">#(\d+)/)||[])[1]));
  if (JSON.stringify(ranks)!==JSON.stringify(slots)) throw Error("Unexpected slots: "+JSON.stringify({slots,ranks}));
  if (actual.some(c=>c.className.includes("empty") || c.innerHTML.includes("No qualified current candidate"))) throw Error("Empty card shown");
  if (!slots.length) {
    if (container.children.length!==1 || container.children[0].tagName!=="DIV" ||
        !container.children[0].textContent.includes("Belum ada kandidat")) throw Error("Single empty state missing");
  } else if (container.children.length!==slots.length) throw Error("Extra placeholders rendered");
}
console.log("PASS primary4 0-4 plus sparse [2,4]");
"""
    result = subprocess.run(
        ["node", "-e", harness], input=render_function,
        capture_output=True, text=True, timeout=15, check=True
    )
    assert "PASS primary4" in result.stdout


def test_k3_primary4_mobile_scroll_snap_only_without_desktop_change():
    """Scoped UI-only contract; no JS slider, new API, or font changes on desktop."""
    html = INDEX.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    assert 'id="primary4Grid" class="primary4-grid" role="region"' in html
    assert 'tabindex="0" aria-live="polite"' in html
    assert "/static/app.css?v=p3-reconciliation-nested-20261026-r1" in html
    assert "grid-template-columns: repeat(4, minmax(0, 1fr))" in css
    assert "grid-template-columns: repeat(2, minmax(0, 1fr))" in css
    mobile = css.split("@media (max-width: 680px) {", 1)[1].split("/* K4 WHY / BLOCKER / NEXT */", 1)[0]
    assert "grid-auto-flow: column" in mobile
    assert "grid-auto-columns: calc(100% - 34px)" in mobile
    assert "scroll-snap-type: x mandatory" in mobile
    assert "overflow-x: auto" in mobile
    assert "scroll-snap-align: start" in mobile
    assert ":has(> :only-child)" in mobile
    assert "scroll-snap-type: none" in mobile
    assert "overscroll-behavior-x: contain" in mobile
    assert "min-height: 36px" in mobile
    assert "font-size: 10px" in mobile


def test_k3_reconciliation_nested_groups_preserve_rows_buttons_and_open_state():
    """Native details group existing <=16 visible rows into <=4 groups of <=4."""
    import shutil
    import subprocess

    js = JS.read_text(encoding="utf-8")
    css = CSS.read_text(encoding="utf-8")
    html = INDEX.read_text(encoding="utf-8")
    assert 'id="secondaryWorkflowDetails"' in html
    assert 'id="reconciliationGroupRows"' in html
    assert "/static/app.js?v=p3-reconciliation-nested-20261026-r1" in html
    assert "/static/app.css?v=p3-reconciliation-nested-20261026-r1" in html
    assert ".reconciliation-row-group" in css
    assert ".reconciliation-mini-group-grid" in css
    assert "grid-template-columns: repeat(4, minmax(0, 1fr))" in css
    assert "grid-template-columns: repeat(2, minmax(0, 1fr))" in css
    assert "grid-template-columns: 1fr" in css
    assert 'group.open = expandedGroups.has(String(groupIndex));' in js
    assert 'rows.slice(offset, offset + 4).forEach(row => {' in js
    assert 'openCandidateWorkspace(row, "RECONCILIATION_"' in js
    if not shutil.which("node"):
        return

    start = js.index("function reconciliationGroup(row) {")
    end = js.index("\nfunction renderLiveFunnel(payload) {", start)
    harness = r"""
const vm = require("node:vm"), fs = require("node:fs");
const source = fs.readFileSync(0, "utf8");
const opened = [];
function element(tag) {
  return {
    tagName: tag.toUpperCase(), className:"", dataset:{}, open:false, textContent:"",
    innerHTML:"", children:[], listeners:{},
    appendChild(el){this.children.push(el);return el;},
    append(...els){this.children.push(...els);},
    replaceChildren(){this.children=[];},
    querySelectorAll(selector){
      if(selector!==".reconciliation-row-group[open]")throw Error("Unexpected selector");
      return this.children.filter(e=>e.className==="reconciliation-row-group" && e.open);
    },
    addEventListener(event, cb){this.listeners[event]=cb;}
  };
}
const target=element("div");
const quick={size:0};
const ctx={
  $:id=>id==="reconciliationGroupRows"?target:null,
  document:{createElement:element},
  reconciliationRows:p=>p.rows,
  quickLensMatches:r=>r.keep!==false,
  operationalExplanation:()=>({why:"why",blocker:"blocker",next:"next"}),
  operatorReconciliationDisposition:()=>({label:"WATCH"}),
  safeText:v=>String(v),
  openCandidateWorkspace:(row,source)=>opened.push({symbol:row.symbol,source}),
  state:{quickLenses:quick}
};
const render=vm.runInNewContext(source+"\nrenderReconciliationGroups",ctx);
for(const n of [0,1,4,5,8,12,16,18]){
  const inputs=Array.from({length:n},(_,i)=>({
    symbol:"COIN"+String(i).padStart(2,"0"),
    current_disposition:i%3===0?"REENTRY_WATCH":(i%3===1?"CAPTURED_BUT_EXTENDED":"CURRENTLY_INVALID"),
    included_in_primary_4:false
  }));
  render({rows:inputs});
  const groups=target.children.filter(e=>e.tagName==="DETAILS");
  const expected=Math.ceil(Math.min(n,16)/4);
  if(groups.length!==expected)throw Error("Group count "+n+" "+groups.length+" vs "+expected);
  const cards=groups.flatMap(g=>g.children[1].children);
  if(cards.length!==Math.min(n,16))throw Error("Card count mismatch");
  if(groups.some(g=>g.open || g.children[0].tagName!=="SUMMARY" || g.children[1].className!=="reconciliation-mini-group-grid" || g.children[1].children.length>4))throw Error("Malformed nested group");
  if(cards.some(c=>c.tagName!=="BUTTON" || !c.listeners.click))throw Error("Missing clickable candidate");
  if(n){
    const firstCard=cards[0];
    firstCard.listeners.click();
    if(opened.at(-1).symbol !== firstCard.innerHTML.match(/<strong>([^<]+)<\/strong>/)[1])throw Error("Wrong workspace identity");
    groups[0].open=true;
    render({rows:inputs});
    if(!target.children[0].open)throw Error("Open group lost on existing refresh");
    // Reset to closed before the next input scenario.
    target.children[0].open=false;
  } else if(target.children.length!==1 || !target.children[0].textContent.includes("Tidak ada secondary")){
    throw Error("Empty state changed");
  }
}
console.log("PASS_NESTED_GROUP_COUNTS_0_1_4_5_8_12_16_18_OPEN_STATE_AND_CLICK");
"""
    result = subprocess.run(
        ["node", "-e", harness], input=js[start:end],
        capture_output=True, text=True, timeout=15, check=True
    )
    assert "PASS_NESTED_GROUP_COUNTS" in result.stdout
