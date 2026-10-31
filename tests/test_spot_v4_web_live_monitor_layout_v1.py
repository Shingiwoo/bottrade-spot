"""Static acceptance for Live Monitor presentation-only rearrangement (stdlib only)."""
from html.parser import HTMLParser
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1] / "spot_v4_web" / "static"


class Elements(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.nodes = {}
        self.bad_closing_tags = []

    def handle_starttag(self, tag, attrs):
        data = dict(attrs)
        if data.get("id"):
            if data["id"] in self.nodes:
                raise AssertionError(f"Duplicate ID: {data['id']}")
            self.nodes[data["id"]] = {
                "tag": tag, "attrs": data, "ancestors": tuple(self.stack)
            }
        if tag not in {"input", "meta", "link", "img", "br", "hr", "source", "area", "col", "embed", "wbr"}:
            self.stack.append((tag, data.get("id"), data.get("class", "")))

    def handle_endtag(self, tag):
        if tag in {"input", "meta", "link", "img", "br", "hr", "source", "area", "col", "embed", "wbr"}:
            return
        if not self.stack:
            self.bad_closing_tags.append(tag)
            return
        if self.stack[-1][0] != tag:
            self.bad_closing_tags.append(f"expected {self.stack[-1][0]}, got {tag}")
            return
        self.stack.pop()


class LiveMonitorRearrangement(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (ROOT / "index.html").read_text(encoding="utf-8")
        cls.parser = Elements()
        cls.parser.feed(cls.html)

    def test_main_navigation_language_is_clear_without_changing_actions(self):
        """Navigation/CTA microcopy only; keep the existing controls and destinations."""
        html = self.html
        expected = {
            'href="/">Pantauan Utama</a>': 'home',
            'href="/observation">Pengamatan</a>': 'observation',
            'href="/performance">Kinerja Sinyal</a>': 'performance',
            'href="/capital-rotation">Rotasi Modal</a>': 'capital rotation',
            'href="/research">Riset Analisis</a>': 'research',
            'id="liveAlertOverviewBtn"': 'live alerts trigger',
            'id="focusedPositionsOverviewBtn"': 'manual positions trigger',
            'id="refreshBtn" class="btn secondary">Perbarui Data</button>': 'refresh',
            'id="copyTopBtn" class="btn primary">Salin 10 Koin</button>': 'copy'
        }
        for needle, purpose in expected.items():
            self.assertIn(needle, html, purpose)
        self.assertIn('aria-controls="liveAlertOverviewDialog">Notifikasi Sinyal</button>', html)
        self.assertIn('aria-controls="focusedPositionsOverviewDialog">Posisi Manual</button>', html)
        self.assertIn('PANTAUAN SINYAL · SIMULASI (PAPER)', html)
        self.assertEqual(html.count('id="navMenu"'), 1)
        self.assertEqual(html.count('id="copyTopBtn"'), 1)
        self.assertEqual(html.count('id="refreshBtn"'), 1)

    def test_html_nesting(self):
        self.assertEqual(self.parser.bad_closing_tags, [])
        self.assertEqual(self.parser.stack, [])

    def test_primary4_beginner_guide_mobile_readability_and_locked_top(self):
        """Existing top context/Macro/Movers layout stays in place."""
        html = self.html
        css = (ROOT / "app.css").read_text(encoding="utf-8")
        self.assertEqual(html.count('class="primary-status-guide"'), 1)
        for phrase in (
            "Cara membaca status",
            "Masih diamati, belum siap entry",
            "Rencana BS terverifikasi, bukan order otomatis",
            "Simulasi, bukan transaksi uang nyata",
        ):
            self.assertIn(phrase, html)
        self.assertIn('role="note" aria-label="Panduan memahami status kandidat"', html)
        self.assertLess(html.index('class="live-compact-summary"'), html.index('class="alert-focused-grid ops-trio"'))
        self.assertLess(html.index('id="macroSummaryDialog"'), html.index('class="panel mover-panel"'))
        self.assertLess(html.index('class="panel mover-panel"'), html.index('class="primary-status-guide"'))
        self.assertLess(html.index('class="primary-status-guide"'), html.index('id="primary4Grid"'))
        self.assertIn('/static/app.css?v=primary4-readable-20261031-r1', html)
        section = css.split('/* Primary-4 beginner guidance.', 1)[1].split('/* Four native section collapses', 1)[0]
        self.assertIn('@media (max-width: 680px)', section)
        self.assertIn('.live-funnel-panel .primary4-grid .primary-facts dd', section)
        self.assertIn('font-size: 11px', section)
        self.assertIn('min-height: 40px', section)
        self.assertIn('grid-template-columns: minmax(72px, 30%) minmax(0, 1fr)', section)
        self.assertNotIn('.alert-focused-grid', section)
        self.assertNotIn('.macro-inline-panel', section)
        self.assertNotIn('.mover-panel', section)

    def test_macro_inline_in_left_panel_and_movers_right(self):
        nodes = self.parser.nodes
        macro = nodes["macroSummaryDialog"]
        self.assertEqual(macro["tag"], "section")
        self.assertIn("macro-inline-panel", macro["attrs"]["class"])
        self.assertIn("ops-trio", " ".join(x[2] for x in macro["ancestors"]))
        movers = next(n for n in self.parser.stack if "mover-panel" in n[2]) if self.parser.stack else None
        self.assertIsNone(movers)
        self.assertIn('class="panel mover-panel"', self.html)
        self.assertLess(self.html.index('id="macroSummaryDialog"'), self.html.index('class="panel mover-panel"'))
        self.assertEqual(nodes["macroSummaryDetailLink"]["attrs"].get("href"), "/macro")
        self.assertEqual(nodes["macroSummaryBtn"]["attrs"].get("href"), "/macro")
        self.assertNotIn("macroSummaryCloseBtn", nodes)

    def test_alert_and_focused_are_separate_native_modals(self):
        nodes = self.parser.nodes
        for dialog_id, row_id in [
            ("liveAlertOverviewDialog", "customSignalRows"),
            ("focusedPositionsOverviewDialog", "focusedPositionRows"),
        ]:
            self.assertEqual(nodes[dialog_id]["tag"], "dialog")
            ancestors = nodes[row_id]["ancestors"]
            self.assertIn(dialog_id, [item[1] for item in ancestors])
        self.assertEqual(nodes["liveAlertOverviewBtn"]["attrs"].get("aria-controls"), "liveAlertOverviewDialog")
        self.assertEqual(nodes["focusedPositionsOverviewBtn"]["attrs"].get("aria-controls"), "focusedPositionsOverviewDialog")

    def test_collapsed_secondary_workflow_excludes_primary(self):
        nodes = self.parser.nodes
        self.assertEqual(nodes["secondaryWorkflowDetails"]["tag"], "details")
        self.assertNotIn("open", nodes["secondaryWorkflowDetails"]["attrs"])
        self.assertNotIn("secondaryWorkflowDetails", [x[1] for x in nodes["primary4Grid"]["ancestors"]])
        for child in ("reconciliationGroupRows", "decisionBoardRows", "rows", "activeCount"):
            if child == "activeCount":
                self.assertNotIn("secondaryWorkflowDetails", [x[1] for x in nodes[child]["ancestors"]])
            else:
                self.assertIn("secondaryWorkflowDetails", [x[1] for x in nodes[child]["ancestors"]])

    def test_advanced_analysis_has_four_independent_section_collapses(self):
        """Exactly four default-closed inner details, not a nested candidate accordion."""
        nodes = self.parser.nodes
        ids = (
            ("secondaryWatchDetails", "reconciliationGroupRows"),
            ("secondaryDecisionDetails", "decisionBoardRows"),
            ("secondaryRotationDetails", "rows"),
            ("secondaryPaperDetails", "activeRows"),
        )
        outer = nodes["secondaryWorkflowDetails"]
        self.assertEqual(outer["tag"], "details")
        self.assertNotIn("open", outer["attrs"])
        summary_count = self.html.count('class="bs-secondary-section-toggle"')
        self.assertEqual(summary_count, 4)
        for section_id, child_id in ids:
            detail = nodes[section_id]
            self.assertEqual(detail["tag"], "details")
            self.assertNotIn("open", detail["attrs"])
            self.assertIn("secondaryWorkflowDetails", [x[1] for x in detail["ancestors"]])
            self.assertIn(section_id, [x[1] for x in nodes[child_id]["ancestors"]])
            self.assertEqual(sum(x[0] == "details" for x in nodes[child_id]["ancestors"]), 2)
        self.assertLess(self.html.index('id="secondaryWatchDetails"'), self.html.index('id="secondaryDecisionDetails"'))
        self.assertLess(self.html.index('id="secondaryDecisionDetails"'), self.html.index('id="secondaryRotationDetails"'))
        self.assertLess(self.html.index('id="secondaryRotationDetails"'), self.html.index('id="secondaryPaperDetails"'))
        self.assertNotIn('class="reconciliation-row-group"', self.html)
        css = (ROOT / "app.css").read_text(encoding="utf-8")
        self.assertIn(".bs-secondary-section-toggle", css)
        self.assertIn(".reconciliation-group-rows", css)
        self.assertNotIn(".reconciliation-mini-group-grid", css)

    def test_watch_vertical_scroll_is_inside_existing_collapse(self):
        nodes=self.parser.nodes
        self.assertIn("secondaryWatchDetails", [x[1] for x in nodes["reconciliationGroupRows"]["ancestors"]])
        self.assertNotIn("open", nodes["secondaryWatchDetails"]["attrs"])
        self.assertEqual(nodes["watchListScrollHint"]["tag"], "p")
        self.assertIn("secondaryWatchDetails", [x[1] for x in nodes["watchListScrollHint"]["ancestors"]])
        self.assertIn("hidden", nodes["watchListScrollHint"]["attrs"])
        self.assertEqual(nodes["reconciliationGroupRows"]["attrs"].get("tabindex"), "0")
        self.assertEqual(nodes["reconciliationGroupRows"]["attrs"].get("role"), "region")
        html=self.html
        for key in ("secondaryDecisionDetails","secondaryRotationDetails","secondaryPaperDetails"):
            self.assertIn(f'id="{key}" class="bs-secondary-section"', html)
        css=(ROOT/"app.css").read_text(encoding="utf-8")
        self.assertIn(".reconciliation-group-rows.watch-four-card-scroll", css)

    def test_macro_density_and_responsive_mover_height_sync(self):
        css = (ROOT / "live-monitor-layout.css").read_text(encoding="utf-8")
        js = (ROOT / "live-monitor-layout.js").read_text(encoding="utf-8")
        self.assertIn("--bs-mover-panel-height", css)
        self.assertIn("height: var(--bs-mover-panel-height, 360px)", css)
        self.assertIn(".macro-mini-body", css)
        self.assertIn("overflow-y: auto", css)
        self.assertIn("font-size: 10px", css)
        self.assertIn('document.querySelector(".alert-focused-grid.ops-trio > .mover-panel")', js)
        self.assertIn("ResizeObserver", js)
        self.assertIn("getBoundingClientRect().height", js)
        self.assertIn('window.matchMedia("(min-width: 1160px)")', js)
        self.assertIn("live-monitor-layout.css?v=20261021-v2", self.html)
        self.assertIn("live-monitor-layout.js?v=20261021-v2", self.html)

    def test_trade_decision_board_mobile_six_column_scroll_is_isolated(self):
        """Sesi 4: six columns, keyboard/touch navigation and desktop untouched."""
        html = self.html
        css = (ROOT / "app.css").read_text(encoding="utf-8")
        self.assertIn('id="secondaryWorkflowDetails"', html)
        self.assertIn('id="decisionBoardRows"', html)
        self.assertIn('role="region" aria-label="Trade Decision Board enam kolom, geser horizontal', html)
        self.assertIn('class="trade-decision-swipe-hint" role="note"', html)
        self.assertIn('/static/app.css?v=primary4-readable-20261031-r1', html)
        board_html = html.split('<table class="trade-decision-table">', 1)[1].split('</table>', 1)[0]
        self.assertEqual(board_html.count('<col class="decision-col-'), 6)
        self.assertIn('<tbody id="decisionBoardRows">', board_html)
        mobile = css.split('/* Sesi 4: preserve six decision columns', 1)[1].split('/* P4/P8 S6:', 1)[0]
        self.assertIn('@media (max-width: 680px)', mobile)
        self.assertIn('.trade-decision-panel .comparison-table-wrap', mobile)
        self.assertIn('overflow-x: auto', mobile)
        self.assertIn('overflow-y: hidden', mobile)
        self.assertIn('overscroll-behavior-x: contain', mobile)
        self.assertIn('width: 980px !important', mobile)
        self.assertIn('position: sticky', mobile)
        self.assertIn('left: 0', mobile)
        self.assertIn('min-height: 36px', mobile)
        self.assertIn('.trade-decision-swipe-hint', mobile)
        self.assertIn('font-size: 11px', mobile)
        self.assertIn('font-size: 10px', mobile)
        self.assertIn('.trade-decision-panel .trade-decision-table th:first-child', mobile)
        # Desktop base remains the six-column table with its current density.
        self.assertIn('min-width:980px!important', css)
        self.assertIn('font-size:10.5px', css)
        self.assertIn('grid-template-columns: repeat(4, minmax(0, 1fr))', css)

    def test_operator_indonesian_labels_keep_canonical_filters_and_plan_guards(self):
        """Sesi 5: language only; BS codes, filter data attributes and authority intact."""
        html = self.html
        js = (ROOT / "app.js").read_text(encoding="utf-8")
        for heading in ("4 Kandidat Prioritas", "Papan Keputusan Trading", "Kandidat Rotasi",
                        "Posisi Simulasi (PAPER) Aktif"):
            self.assertIn(heading, html)
        for column in ("Koin / Gaya", "Tindakan Saat Ini", "Alasan", "Pemicu Berikutnya",
                       "Bukti Terkini", "Entry / SL / TP"):
            self.assertIn(f'<th scope="col">{column}</th>', html)
        for code in ("ALL", "ENTRY", "NEAR", "WATCH", "WAIT", "SKIP"):
            self.assertIn(f'data-decision-action="{code}"', html)
        for code in ("BEST_NOW", "NEAR_ENTRY", "ONE_BLOCKER", "MULTI_SOURCE",
                     "NON_CHASE", "EXTERNAL_LEAD"):
            self.assertIn(f'data-quick-lens="{code}"', html)
        self.assertIn('id="decisionBoardRows"', html)
        self.assertIn('id="primary4Grid"', html)
        self.assertIn('id="reconciliationGroupRows"', html)
        self.assertIn('row.action?.status==="DETECTED" ? "WATCH"', js)
        self.assertIn('row.action?.filter==="SKIP" ? "SKIP"', js)
        self.assertIn('badge.title = "NO CANONICAL PLAN"', js)
        self.assertIn('badge.title = "CURRENT CANONICAL PLAN"', js)
        self.assertIn('openCandidateWorkspace(row, "RECONCILIATION_"', js)
        self.assertIn('primaryRowForSlot(payload, slot)', js)
        self.assertIn('fetch("/api/v3/live-root"', js)

    def test_original_bindings_and_read_only_macro_preserved(self):
        for original_id in (
            "macroSummaryStatus", "macroSummaryBase", "macroSummaryDailyBull",
            "macroSummaryEtfTotal", "macroSummaryRefreshBtn", "focusedPositionAddBtn",
            "liveAlertPrevBtn", "liveAlertNextBtn",
        ):
            self.assertIn(original_id, self.parser.nodes)
        script = (ROOT / "macro-summary-modal.js").read_text(encoding="utf-8")
        self.assertIn('fetch("/api/v3/macro-roadmap"', script)
        self.assertIn("void load();", script)
        self.assertNotIn("dialog.showModal()", script)
        self.assertIn("read-only", script.lower())
        self.assertIn("/static/live-monitor-layout.js?v=", self.html)
        self.assertIn("/static/live-monitor-layout.css?v=", self.html)


if __name__ == "__main__":
    unittest.main()
