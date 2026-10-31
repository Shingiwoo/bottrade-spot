from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_performance_evidence_route_is_read_only_and_cohort_separated():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert '@app.get("/api/v2/performance/evidence")' in text
    assert "SPOT_V4_WEB_PERFORMANCE_EVIDENCE_V1" in text
    assert "POST_ACTIVATION_CANONICAL_SIGNAL_DEV" in text
    assert "A2_CANONICAL_READY_RESEARCH_OUTCOME_INDEPENDENT_OF_EXIT" in text
    assert '"decision_authority": "NONE"' in text
    assert '"market_fetch": False' in text
    assert '"automatic_promotion": False' in text
    assert '"cohort_mixing": False' in text


def test_lane_metric_contract_keeps_pre_tp1_separate_from_decisive():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    # Economic terminal truth takes precedence over presentation status,
    # with historical position_state as an explicit backwards-compatible fallback.
    assert '(row.get("economic_position_state") or row.get("position_state")) == "CLOSED_INVALID"' in text
    assert 'row.get("position_state") == "CLOSED_PRE_TP1_FAILURE"' in text
    assert "decisive = tp1_plus + invalid_before_tp1" in text
    assert '"pre_tp1_failure": pre_tp1_failure' in text


def test_macro_regime_breakdown_uses_persisted_signal_dev_field():
    text = (ROOT / "spot_v4_web/app.py").read_text(encoding="utf-8")
    assert 'row.get("macro_regime")' in text
    assert '"macro_regime": regime' in text


def test_performance_page_has_lane_regime_horizon_and_registry_sections():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    for value in (
        "Hasil per Gaya — Data Rinci",
        "Kondisi BTC dan USDT.D",
        "Riset Potensi Pergerakan (MFE/MAE)",
        "Kesiapan Bukti Analisis",
        'id="lanePerformanceRows"',
        'id="regimePerformanceRows"',
        'id="horizonPerformanceRows"',
        'id="performanceEvidenceCards"',
    ):
        assert value in html


def test_performance_ui_consumes_server_evidence_without_threshold_decisions():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    assert "/api/v2/performance/evidence" in js
    assert "/api/v2/research/evidence" in js
    assert "Promise.allSettled" in js
    assert '"A2_MULTI_HORIZON_OUTCOME"' in js
    assert '"R4_FORWARD_OUTCOME"' in js
    assert '"R4_1_TARGET_PROFILE"' in js
    assert '"R5_FORWARD_PROMOTION_COHORT"' in js
    assert "sample_count) >=" not in js
    assert "decisive_count) >=" not in js
    assert "automatic_promotion" not in js
    assert "setInterval" not in js


def test_performance_assets_are_versioned_for_e6():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    assert "/static/app.css?v=performance-r3-calendar-20261031-r1" in html
    assert "/static/performance.js?v=performance-r3-events-20261031-r1" in html


def test_performance_p2_chart_is_accessible_source_scoped_and_keeps_existing_tables():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert html.count('id="performanceLaneChart"') == 1
    assert 'aria-labelledby="performanceLaneChartHeading"' in html
    assert 'role="group" aria-label="Grafik TP1 dari hasil decisive untuk tiga gaya trading"' in html
    assert 'Proporsi hasil decisive yang mencapai TP1, bukan win rate real atau keuntungan' in html
    assert "Evidence hanya mengikuti filter Periode, bukan Status/Gaya Trading" in html
    assert "Kegagalan PRE-TP1 dihitung terpisah" in html
    assert html.index('id="performanceLaneChart"') < html.index('id="lanePerformanceRows"')
    for preserved in ("lanePerformanceRows", "regimePerformanceRows", "horizonPerformanceRows", "performanceEvidenceCards", "history"):
        assert 'id="' + preserved + '"' in html
    assert 'function renderLaneComparison()' in js
    assert 'renderLaneComparison();' in js
    assert 'performanceEvidence?.signal_dev?.lane_metrics' in js
    assert 'row?.decisive_tp1_rate_pct' in js
    assert 'document.createElement("meter")' in js
    assert "Number.isInteger(decisive)" in js
    assert 'if (sourceStatus !== "FRESH")' in js
    assert "fetch(\"/api/v2/performance/evidence?period=\"" in js
    assert '.performance-page .performance-lane-chart' in css
    assert '@media (max-width: 760px)' in css
    assert "/* Performance P2" in css
    assert "performance-r3-events-20261031-r1" in html


def test_performance_p2_chart_node_fixtures_no_zeros_or_false_win_rates():
    """Pure DOM stub: true zeros, missing, stale, invalid, 3 lanes; no API needed."""
    import shutil
    import subprocess
    if not shutil.which("node"):
        return
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    start = js.index("// A read-only comparison of the server-owned decisive cohort.")
    end = js.index("\nfunction renderPerformanceEvidence() {", start)
    fragment = js[start:end]
    harness = r"""
const vm=require("node:vm"),fs=require("node:fs");
const source=fs.readFileSync(0,"utf8");
function node(tag){
 return {tagName:tag.toUpperCase(),children:[],attributes:{},textContent:"",
  append(...items){this.children.push(...items);},
  replaceChildren(...items){this.children=items;},
  setAttribute(k,v){this.attributes[k]=v;}
 }
}
const host=node("div");
const context={document:{createElement:node},$:id=>id==="performanceLaneChart"?host:null};
const api=vm.runInNewContext("let performanceEvidence=null;\n"+source+
 "\n({set(value){performanceEvidence=value},render:renderLaneComparison})",context);
function all(tag,container=host){
 let results=[];for(const el of container.children){
  if(el.tagName===tag.toUpperCase())results.push(el);
  results=results.concat(all(tag,el));
 }return results;
}
function setup(value){api.set(value);api.render();return all("article");}
let articles=setup(null);
if(articles.length!==0||host.children[0].textContent!=="Belum ada data evidence per gaya untuk periode ini.")
 throw Error("missing evidence manufactured bars");
articles=setup({ui:{status:"FRESH"},signal_dev:{lane_metrics:[]}});
if(articles.length!==0)throw Error("empty cohort manufactured bars");
articles=setup({ui:{status:"FRESH"},signal_dev:{lane_metrics:[
 {lane:"FAST",decisive:4,tp1_plus:1,decisive_tp1_rate_pct:25},
 {lane:"MEDIUM",decisive:3,tp1_plus:0,decisive_tp1_rate_pct:0},
 {lane:"SWING",decisive:0,tp1_plus:0,decisive_tp1_rate_pct:0}
]}});
if(articles.length!==3)throw Error("must show exactly 3 lanes");
let meters=all("meter");
if(meters.length!==2||meters[0].value!==25||meters[1].value!==0)throw Error("meter not producer-owned metric");
if(meters[1].max!==100||meters[0].attributes["aria-label"].indexOf("Scalping")<0)throw Error("meter semantics absent");
if(!articles[1].children[2].textContent.includes("0 dari 3"))throw Error("observed zero is missing");
if(articles[2].children.some(x=>x.tagName==="METER"))throw Error("zero denominator faked as zero-percent");
if(!articles[2].children.some(x=>x.textContent.includes("Belum ada hasil decisive")))throw Error("undefined denominator missing");
articles=setup({ui:{status:"STALE"},signal_dev:{lane_metrics:[
 {lane:"FAST",decisive:2,tp1_plus:2,decisive_tp1_rate_pct:100},
 {lane:"MEDIUM",decisive:1,tp1_plus:3,decisive_tp1_rate_pct:300},
 {lane:"SWING",decisive:1,tp1_plus:1,decisive_tp1_rate_pct:null}
]}});
meters=all("meter");
if(meters.length!==1||meters[0].value!==100)throw Error("invalid rates must not be displayed");
if(!host.children.some(x=>x.className==="performance-lane-chart-warning"))throw Error("stale source warning missing");
if(!all("p").some(x=>x.textContent.includes("tidak valid")))throw Error("bad data not marked invalid");
console.log("PASS_P2_CHART_3_LANES_REAL_ZERO_NULL_STALE_INVALID");
"""
    proc = subprocess.run(
        ["node", "-e", harness], input=fragment, text=True,
        capture_output=True, timeout=14, check=True
    )
    assert "PASS_P2_CHART_3_LANES" in proc.stdout


def test_performance_r1_hierarchy_orders_primary_before_native_four_disclosures():
    """R1 is a source-layout-only change: API/JS/table IDs stay authoritative."""
    from html.parser import HTMLParser

    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    order = [
        'id="period"', 'id="total"', 'id="performanceLaneChart"',
        'id="history"', 'id="detail"',
        'id="performanceAdvancedHeading"', 'id="lanePerformanceRows"',
        'id="regimePerformanceRows"', 'id="horizonPerformanceRows"',
        'id="performanceEvidenceCards"',
    ]
    indexes = [html.index(key) for key in order]
    assert indexes == sorted(indexes) and len(set(indexes)) == len(indexes)
    assert html.count('<details class="panel performance-evidence-panel performance-advanced-item">') == 4
    assert html.count('<summary class="performance-advanced-summary">') == 4
    assert html.count('</summary>') == 4
    assert html.count('</details>') == 4
    assert '<details class="panel performance-evidence-panel performance-advanced-item" open' not in html
    for label in (
        "Hasil per Gaya — Data Rinci",
        "Kondisi BTC dan USDT.D",
        "Riset Potensi Pergerakan (MFE/MAE)",
        "Kesiapan Bukti Analisis",
    ):
        assert label in html
    for preserved_id in (
        "performanceLaneChart", "lanePerformanceRows", "regimePerformanceRows",
        "horizonPerformanceRows", "performanceEvidenceCards", "history",
        "performanceMobileHistory", "detail", "perfPrev", "perfNext",
        "perfEvidenceStatus", "a2CohortBadge", "total", "filled",
        "terminal", "tp1", "period", "filter", "laneFilter",
    ):
        assert html.count('id="' + preserved_id + '"') == 1, preserved_id
    assert html.count('<th>') == 14 + 8 + 8 + 5 + 6  # Original tables + R3 daily events.
    assert 'aria-labelledby="performanceLaneChartHeading"' in html
    assert 'aria-labelledby="performanceAdvancedHeading"' in html
    assert '/static/app.css?v=performance-r3-calendar-20261031-r1' in html
    assert '/static/performance.js?v=performance-r3-events-20261031-r1' in html
    assert 'function renderLaneComparison()' in js
    assert 'renderMobileHistory(visible);' in js
    assert 'function performanceQuery()' in js
    assert 'performance-page .performance-advanced-summary:focus-visible' in css
    assert '.performance-page .performance-advanced-item[open]' in css
    assert '.performance-page .performance-overview' in css

    class DisclosureStructure(HTMLParser):
        VOID = {"meta", "link", "br", "hr", "input", "img", "source", "area"}
        def __init__(self):
            super().__init__()
            self.stack = []
            self.direct = []
            self.closed = 0
        def handle_starttag(self, tag, attrs):
            if tag in self.VOID:
                return
            if tag == "summary":
                assert self.stack and self.stack[-1] == "details", self.stack
                self.direct.append(True)
            if tag == "details":
                assert not dict(attrs).get("open"), attrs
            self.stack.append(tag)
        def handle_endtag(self, tag):
            assert self.stack and self.stack[-1] == tag, (
                "Unexpected close tag", tag, self.stack[-5:]
            )
            self.stack.pop()
            if tag == "details":
                self.closed += 1

    parser = DisclosureStructure()
    parser.feed(html)
    assert not parser.stack
    assert len(parser.direct) == parser.closed == 4


def test_performance_r1_no_new_date_filter_or_trading_authority():
    """Selected-date reports are R2/R3 scope, not a pretend R1 capability."""
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    assert 'id="performanceDailyDate"' in html
    assert 'type="date"' in html
    assert 'id="performanceMobileHistory"' in html
    assert 'class="table-wrap performance-history-desktop"' in html
    assert 'page_size: "25"' in js
    assert 'fetch("/api/v2/performance?" + performanceQuery().toString()' in js
    assert 'fetch("/api/v2/performance/evidence?period="' in js
    assert 'String(summary.tp1_count || 0) + "/" + summary.filled' in js
    assert 'renderDetail(s, {scroll:true});' in js
