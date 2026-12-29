"""R4: Quick Radar auto-analysis of Top-10 rotation + stored history."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "spot_v4_web/static"


class QuickRadarTop10Test(unittest.TestCase):
    def test_top10_button_and_history_section_exist(self):
        html = (STATIC / "index.html").read_text(encoding="utf-8")
        self.assertIn('id="quickRadarTop10"', html)
        self.assertIn("Analisa Top-10 Rotasi", html)
        self.assertIn('id="quickRadarHistory"', html)
        self.assertIn('quick-radar-v2.js?v=top10-history-20261229', html)
        self.assertIn('quick-radar-v2.css?v=top10-history-20261229', html)

    def test_top10_reads_existing_rotation_list_and_limits_to_8(self):
        js = (STATIC / "quick-radar-v2.js").read_text(encoding="utf-8")
        self.assertIn("async function analyzeTop10()", js)
        self.assertIn("/api/v3/live-root", js)
        self.assertIn("rotation_candidates", js)
        self.assertIn("rotation_rank", js)
        self.assertIn(".slice(0,8)", js)
        self.assertIn("quickRadarTop10", js)

    def test_history_saved_in_browser_and_compared_across_days(self):
        js = (STATIC / "quick-radar-v2.js").read_text(encoding="utf-8")
        css = (STATIC / "quick-radar-v2.css").read_text(encoding="utf-8")
        self.assertIn("spot_v4_quick_radar_history_v1", js)
        self.assertIn("localStorage.setItem", js)
        self.assertIn("localStorage.getItem", js)
        self.assertIn("function recordHistory(entry)", js)
        self.assertIn("function renderHistory()", js)
        self.assertIn("Perubahan vs sebelumnya", js)
        self.assertIn("Asia/Jakarta", js)
        self.assertIn(".quick-radar-v2-history-row", css)
        # Interval auto-refresh must not save history entries.
        self.assertIn("void refresh();", js)
        self.assertIn("void refresh(true)", js)


if __name__ == "__main__":
    unittest.main()
