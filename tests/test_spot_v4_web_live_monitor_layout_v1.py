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

    def test_html_nesting(self):
        self.assertEqual(self.parser.bad_closing_tags, [])
        self.assertEqual(self.parser.stack, [])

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
