from __future__ import annotations

"""P0 provenance and safety for exact user HHLL v6 Pine instrumentation.

No TradingView compiler or independent CSV is available to this test:
contract tests do NOT assert Pine/BS behavioral parity.
"""

from hashlib import sha256
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "research/pine/bs_p0_original_hhll_user_source_20261019.pine"
EXPORT = ROOT / "research/pine/bs_p0_hhll_tv5x5_export_20261019.pine"
SOURCE_SHA = "d7e57c52b42cd1a308170702312810a2a4c89f703dbc0ba52ac12ecf4f9359b3"
EXPORT_SHA = "f486233eb6c77df40a9f2290e1d5770d9977fb2ab74635d3864dddf76ff915d4"
BLOCK_START = "// =====================================================================\n// P0 forensic capture"
BLOCK_END = "//===========================\n// Plot label (dengan toggles)"

PLOTS = ("BS_P0_EXPORT_HH","BS_P0_EXPORT_HL","BS_P0_EXPORT_LH",
         "BS_P0_EXPORT_LL","BS_P0_EXPORT_PIVOT_MS","BS_P0_EXPORT_AVAILABLE_MS")

class OriginalPineSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = SOURCE.read_text(encoding="utf-8")
        cls.instrumented = EXPORT.read_text(encoding="utf-8")
        start=cls.instrumented.index(BLOCK_START)
        end=cls.instrumented.index(BLOCK_END,start)
        cls.block=cls.instrumented[start:end]
        cls.stripped=cls.instrumented[:start]+cls.instrumented[end:]

    def test_original_is_exact_user_library_source_sha(self):
        self.assertEqual(sha256(self.original.encode()).hexdigest(), SOURCE_SHA)
        self.assertEqual(len(self.original.encode()),6376)

    def test_exact_original_preserved_after_removing_single_p0_addition(self):
        self.assertEqual(self.stripped,self.original)
        self.assertEqual(self.instrumented.count(BLOCK_START),1)

    def test_instrumented_capture_has_stable_provenance_sha(self):
        self.assertEqual(sha256(self.instrumented.encode()).hexdigest(), EXPORT_SHA)

    def test_no_original_pine_formulas_modified(self):
        for anchor in (
            "float ph = na", "ph := ta.pivothigh(high, lb, rb)",
            "pl := ta.pivotlow (low,  lb, rb)", "findprevious() =>",
            "float a = na", "float e = na",
            "bool _hh = not na(zz)", "bool _ll = not na(zz)",
            "bool _hl = not na(zz)", "bool _lh = not na(zz)",
            "max_lookback = input.int(300",
            'plotshape(showLabels and showHL and _hl',
        ):
            with self.subTest(anchor=anchor):
                self.assertIn(anchor,self.original)

    def test_five_left_and_five_right_are_original_defaults(self):
        self.assertIn('lb  = input.int(5,  "Left Bars"',self.original)
        self.assertIn('rb  = input.int(5,  "Right Bars"',self.original)

    def test_capture_inserted_after_hhll_and_before_original_label_plot(self):
        self.assertLess(self.instrumented.index("bool _lh ="),
                        self.instrumented.index(BLOCK_START))
        self.assertLess(self.instrumented.index(BLOCK_START),
                        self.instrumented.index(BLOCK_END))

    def test_six_export_titles_no_duplicate(self):
        titles = re.findall(r'title="(BS_P0_EXPORT_[A-Z_]+)"', self.block)
        self.assertEqual(tuple(titles), PLOTS)
        self.assertEqual(len(titles),len(set(titles)))

    def test_export_has_no_offsets_that_rewrite_confirmation_time(self):
        self.assertEqual(self.block.count("plot("),6)
        self.assertNotIn("offset=",self.block)
        self.assertIn("barstate.isconfirmed",self.block)
        self.assertIn('float(time[rb])',self.block)
        self.assertIn('float(time_close)',self.block)

    def test_each_plot_visible_in_csv_and_not_chart_pane(self):
        plot_lines=[x.strip() for x in self.block.splitlines() if x.strip().startswith("plot(")]
        self.assertEqual(len(plot_lines),6)
        self.assertTrue(all("display=display.data_window)" in x for x in plot_lines))

    def test_capture_classification_uses_only_original_four_booleans(self):
        self.assertIn("(_hh or _hl or _ll or _lh)",self.block)
        self.assertEqual(self.block.count("barstate.isconfirmed and _hh ? zz : na"),1)
        self.assertEqual(self.block.count("barstate.isconfirmed and _hl ? zz : na"),1)
        self.assertEqual(self.block.count("barstate.isconfirmed and _lh ? zz : na"),1)
        self.assertEqual(self.block.count("barstate.isconfirmed and _ll ? zz : na"),1)
        self.assertNotIn("ta.pivothigh",self.block)
        self.assertNotIn("ta.pivotlow",self.block)

    def test_no_entry_ready_sl_tp_authority(self):
        self.assertNotIn("request.security",self.block)
        self.assertNotIn("strategy.entry",self.block)
        self.assertNotIn("strategy.exit",self.block)
        self.assertNotIn("alertcondition",self.block)

    def test_provenance_manifest_denies_uncaptured_tv_execution(self):
        import json
        p=ROOT/"research/fixtures/bs_p0_user_hhll_pine_provenance_20261019.json"
        record=json.loads(p.read_text(encoding="utf-8"))
        self.assertEqual(record["source_sha256"],SOURCE_SHA)
        self.assertEqual(record["instrumented_sha256"],EXPORT_SHA)
        self.assertEqual(record["original_library_names"],
                         ["hh-script(1).md","hh-script.md"])
        self.assertEqual(len(record["plot_export_columns"]),6)
        self.assertFalse(record["independently_executed_on_tradingview"])
        self.assertFalse(record["real_tradingview_csv_available"])
        self.assertFalse(record["ready_or_stop_mutation"])


if __name__=="__main__":
    unittest.main()
