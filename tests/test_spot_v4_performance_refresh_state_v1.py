from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_performance_auto_refresh_preserves_selected_detail_state():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "let selectedSignalKey = null;" in js
    assert "function signalKey(s)" in js
    assert "function selectedSignal()" in js
    assert "const keep = selectedSignal();" in js
    assert "renderDetail(keep);" in js
    assert 'resetDetail("Sinyal yang dipilih tidak ada di halaman ini.")' in js


def test_performance_auto_refresh_preserves_scroll_position():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "const scrollX = window.scrollX;" in js
    assert "const scrollY = window.scrollY;" in js
    assert "window.scrollTo(scrollX, scrollY)" in js


def test_performance_table_refresh_is_atomic_not_progressive_clear():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "const fragment = document.createDocumentFragment();" in js
    assert "fragment.append(tr);" in js
    assert "history.replaceChildren(fragment);" in js


def test_auto_refresh_does_not_scroll_detail_into_view():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "function renderDetail(s, {scroll=false}={})" in js
    assert 'renderDetail(s, {scroll:true});' in js
    assert "renderDetail(keep);" in js


def test_refresh_guard_prevents_overlapping_fetches():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert "let refreshInFlight = false;" in js
    assert "if (refreshInFlight || document.hidden) return;" in js
    assert "finally {" in js
    assert "refreshInFlight = false;" in js


def test_filter_and_period_are_not_reset_by_auto_refresh():
    js = (ROOT / "spot_v4_web/static/performance.js").read_text()
    assert 'period: $("period").value || "all"' in js
    assert 'status: $("filter").value || "all"' in js
    assert '.value = "all"' not in js


def test_performance_cache_key_is_bumped():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text()
    assert "/static/performance.js?v=performance-p4-focus-20261031-r1" in html


def test_performance_p3_mobile_history_matches_filtered_page_and_preserves_desktop():
    from html.parser import HTMLParser
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    class IDs(HTMLParser):
        def __init__(self):
            super().__init__()
            self.ids = {}
            self.cols = 0
            self.in_history = False
            self.events = []
        def handle_starttag(self, tag, attrs):
            d = dict(attrs)
            if "id" in d:
                assert d["id"] not in self.ids, d["id"]
                self.ids[d["id"]] = tag
            if d.get("id") == "history":
                self.in_history = True
            if tag == "th" and not self.in_history:
                self.events.append("th")
            if tag == "table" and "performance-table" in d.get("class", ""):
                self.events.append("table")
    parsed = IDs()
    parsed.feed(html)
    assert parsed.ids["performanceMobileHistory"] == "div"
    assert parsed.ids["history"] == "tbody"
    assert parsed.ids["detail"] == "div"
    assert "performance-history-desktop" in html
    assert "Riwayat Sinyal (Canonical)" in html
    assert "Sebelumnya" in html and "Berikutnya" in html
    assert "/static/performance.js?v=performance-p4-focus-20261031-r1" in html
    assert "/static/app.css?v=performance-r1-hierarchy-20261031-r1" in html
    assert "function renderMobileHistory(rows)" in js
    assert 'renderMobileHistory(visible);' in js
    assert 'renderMobileHistory([]);' in js
    assert 'host.replaceChildren(list);' in js
    assert 'for (const s of rows)' in js
    assert 'payload.rows || []' in js
    assert 'page_size: "25"' in js
    assert 'renderDetail(s, {scroll:true});' in js
    assert 'document.createElement("button")' in js
    assert "s.fill_price != null" in js
    assert '.performance-history-card.is-selected' in css
    assert '.performance-page .performance-mobile-history { display: none; }' in css
    mobile = css.split("/* Performance P3:",1)[1]
    assert "@media (max-width: 720px)" in mobile
    assert ".performance-page .performance-history-desktop { display: none; }" in mobile
    assert "min-height: 44px" in mobile
    assert "grid-template-columns: repeat(2, minmax(0, 1fr))" in mobile


def test_performance_p3_mobile_cards_dom_fixture_same_rows_empty_selection():
    import shutil
    import subprocess
    if not shutil.which("node"):
        return
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    start = js.index("// Mobile and desktop read the same server-filtered page")
    end = js.index("function render({preserveScroll=true}",start)
    source = js[start:end]
    runner = r"""
const vm = require("node:vm"), fs = require("node:fs");
const source = fs.readFileSync(0, "utf8");
class Node {
 constructor(name) {
  this.tagName=name.toUpperCase(); this.children=[]; this.className=""; this.textContent="";
  this.attributes={}; this.listeners={}; this.classes=new Set();
  this.classList={add:x=>this.classes.add(x),remove:x=>this.classes.delete(x),contains:x=>this.classes.has(x)};
 }
 append(...children) { for(const c of children) this.children.push(...(c.tagName==="FRAGMENT"?c.children:[c])); }
 replaceChildren(...children) { this.children=[];this.append(...children); }
 setAttribute(name,value){this.attributes[name]=value;}
 addEventListener(name,callback){this.listeners[name]=callback;}
}
const host = new Node("div");
let chosen=null, others=0;
const context={
 document:{
  createElement:name=>new Node(name),
  createDocumentFragment:()=>new Node("fragment"),
  querySelectorAll:()=>[]
 },
 $:name=>name==="performanceMobileHistory"?host:null,
 signalKey:s=>s.signal_id||s.public_signal_id,
 canonicalLane:s=>s.lane||"—",
 value:x=>x==null?"—":String(x),
 time:x=>x||"—",
 fmtPrice:x=>x==null?"—":String(x),
 lifecycleDuration:s=>s.duration||"—",
 renderDetail:(s,o)=>{chosen={s,o};}
};
const api=vm.runInNewContext(
 'let payload=null,selectedSignalKey=null;\n'+source+
 '\n({setPayload(x){payload=x},setSelected(x){selectedSignalKey=x},render:renderMobileHistory})',context);
function walk(root,tag){
 let out=[];for(const child of root.children) {
  if(child.tagName===tag.toUpperCase())out.push(child);
  out.push(...walk(child,tag));
 }return out;
}
const a={signal_id:"ID-A",public_signal_id:"AA01",symbol:"AAAUSDT",lane:"FAST",lifecycle_state:"OPEN",
 decision_at:"31 Okt WIB",fill_price:0.5,entry_reference:0.48,highest_tp_hit:1,target_count:2,duration:"12m"};
const b={signal_id:"ID-B",public_signal_id:"BB02",symbol:"BBBUSDT",lane:"SWING",lifecycle_state:"WAIT",
 decision_at:"30 Okt WIB",fill_price:null,entry_reference:2.5,highest_tp_hit:0,target_count:2,duration:"—"};
api.setPayload({rows:[a,b]});api.render([a,b]);
let cards=walk(host,"article");if(cards.length!==2)throw Error("card count mismatch");
if(walk(host,"button").length!==2)throw Error("buttons not matching rows");
if(cards[0].children[1].children[1].children[1].textContent!=="0.5")throw Error("fill price mismatch");
if(cards[1].children[1].children[1].children[0].textContent!=="Harga rencana")throw Error("planned price mislabeled");
if(cards[1].children[1].children[1].children[1].textContent!=="2.5")throw Error("planned price missing");
let btn=walk(cards[0],"button")[0];
if(btn.attributes["aria-label"].indexOf("AAAUSDT")<0)throw Error("accessible label missing");
btn.listeners.click();
if(!chosen||chosen.s!==a||chosen.o.scroll!==true)throw Error("mobile detail selection not wired");
if(!cards[0].classList.contains("is-selected"))throw Error("selected card style missing");
api.setSelected("ID-A");api.render([a,b]);
cards=walk(host,"article");
if(cards.length!==2||!cards[0].classList.contains("is-selected"))throw Error("selection lost on refresh");
api.render([b]);
if(walk(host,"article").length!==1)throw Error("pagination/filter source mismatch");
api.render([]);
if(walk(host,"article").length!==0||!walk(host,"p")[0].textContent.includes("Belum ada sinyal"))throw Error("empty filter state");
api.setPayload(null);api.render([]);
if(!walk(host,"p")[0].textContent.includes("Data canonical"))throw Error("source failure empty state");
console.log("PASS_P3_MOBILE_SAME_ROWS_PAGE_SELECTION_REFRESH_EMPTY");
"""
    result = subprocess.run(["node","-e",runner],input=source,text=True,
                            capture_output=True,timeout=15,check=True)
    assert "PASS_P3_MOBILE_SAME_ROWS_PAGE_SELECTION_REFRESH_EMPTY" in result.stdout


def test_performance_p4_detail_focus_reduced_motion_and_a11y_source_contract():
    html = (ROOT / "spot_v4_web/static/performance.html").read_text(encoding="utf-8")
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    css = (ROOT / "spot_v4_web/static/app.css").read_text(encoding="utf-8")
    assert html.count('id="performanceDetailHeading"') == 1
    assert html.count('id="detail"') == 1
    assert 'role="region" aria-labelledby="performanceDetailHeading" tabindex="-1"' in html
    assert "/static/performance.js?v=performance-p4-focus-20261031-r1" in html
    assert "/static/app.css?v=performance-r1-hierarchy-20261031-r1" in html
    assert 'detail.focus({preventScroll:true});' in js
    assert 'window.matchMedia("(prefers-reduced-motion: reduce)")' in js
    assert 'detail.scrollIntoView({behavior:reducedMotion ? "auto" : "smooth", block:"start"});' in js
    assert 'if (scroll) {' in js
    assert 'renderDetail(keep);' in js
    assert 'renderDetail(s, {scroll:true});' in js
    scoped = css.split("/* Performance P4:", 1)[1]
    assert '.performance-page #detail:focus' in scoped
    assert 'outline: 2px solid var(--accent)' in scoped
    assert 'min-height: 44px' in scoped
    assert '@media (max-width: 720px)' in scoped
    assert 'performance-history-desktop { display: none; }' in css
    assert 'id="performanceMobileHistory"' in html
    assert 'id="history"' in html


def test_performance_p4_user_action_focus_only_and_respects_reduce_motion():
    """Run production JS detail navigation tail in isolated Node with focus spies."""
    import shutil
    import subprocess
    if not shutil.which("node"):
        return
    js = (ROOT / "spot_v4_web/static/performance.js").read_text(encoding="utf-8")
    start = js.index("  if (scroll) {\n    // Move focus only for a user-initiated detail action")
    end = js.index("\n}\n\n// Mobile and desktop", start)
    fragment = js[start:end]
    runner = r"""
const vm=require("node:vm"),fs=require("node:fs");
const part=fs.readFileSync(0,"utf8");
function simulate(scroll,reduced){
 const events=[],detail={
  focus:x=>events.push(["focus",x]),
  scrollIntoView:x=>events.push(["scroll",x])
 };
 const context={detail,scroll,window:{matchMedia:()=>({matches:reduced})}};
 vm.runInNewContext(part,context);
 return events;
}
const noScroll=simulate(false,false);
if(noScroll.length!==0)throw Error("refresh stole focus");
const normal=simulate(true,false);
if(normal.length!==2||normal[0][0]!=="focus"||normal[1][1].behavior!=="smooth"||
 !normal[0][1].preventScroll||normal[1][1].block!=="start")throw Error("user detail focus wrong");
const reduced=simulate(true,true);
if(reduced.length!==2||reduced[1][1].behavior!=="auto")throw Error("reduced motion ignored");
console.log("PASS_P4_FOCUS_USER_ONLY_REDUCED_MOTION");
"""
    result=subprocess.run(["node","-e",runner],input=fragment,text=True,
                          capture_output=True,timeout=12,check=True)
    assert "PASS_P4_FOCUS_USER_ONLY_REDUCED_MOTION" in result.stdout
