"""R6: SonarV2 shows event age in seconds and positions itself as context/confirmation."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "spot_v4_web/static"


class SonarV2EventAgeTest(unittest.TestCase):
    def test_event_table_has_age_seconds_column(self):
        html = (STATIC / "live-v2.html").read_text(encoding="utf-8")
        self.assertIn("<th>Umur (detik)</th>", html)
        self.assertIn('colspan="11"', html)
        self.assertIn("konteks &amp; konfirmasi, bukan pemicu", html)
        self.assertIn("live-v2.js?v=r6-age-seconds-20261229", html)

    def test_js_renders_age_seconds_and_fetch_delay(self):
        js = (STATIC / "live-v2.js").read_text(encoding="utf-8")
        self.assertIn("function ageSeconds(value)", js)
        self.assertIn("function ageSecondsLabel(value)", js)
        self.assertIn("function fetchDelayLabel(row)", js)
        self.assertIn("ageSecondsLabel(row.observed_at)", js)
        self.assertIn("fetchDelayLabel(row)", js)
        self.assertIn("jeda ", js)
        self.assertIn("dtk", js)
        self.assertIn("setInterval(refresh, 30000)", js)
        self.assertIn("konteks & konfirmasi, bukan pemicu", js)


if __name__ == "__main__":
    unittest.main()
