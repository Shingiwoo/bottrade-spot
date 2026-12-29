"""R5/R8/R9/R10/R11/R12: module status labels for daily coin selection."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "spot_v4_web/static"


class ModuleStatusLabelsTest(unittest.TestCase):
    def test_r8_capital_rotation_stale_banner(self):
        html = (STATIC / "capital-rotation.html").read_text(encoding="utf-8")
        js = (STATIC / "capital-rotation.js").read_text(encoding="utf-8")
        self.assertIn('id="crStaleBanner"', html)
        self.assertIn("OBSERVASI — DATA BASI", js)
        self.assertIn("bukan dasar pilih koin hari ini", js)

    def test_r9_macro_inactive_banner(self):
        html = (STATIC / "macro.html").read_text(encoding="utf-8")
        js = (STATIC / "macro.js").read_text(encoding="utf-8")
        self.assertIn('id="macroInactiveBanner"', html)
        self.assertIn("NONAKTIF", js)
        self.assertIn("MACRO NONAKTIF", js)

    def test_r10_snr_research_note(self):
        html = (STATIC / "snr-alerts.html").read_text(encoding="utf-8")
        self.assertIn("Catatan riset", html)
        self.assertIn("1h/4h DOWN", html)
        self.assertIn("15m UP belum layak", html)
        self.assertIn("21 hari", html)

    def test_r11_multi_strategy_forward_test_label(self):
        html = (STATIC / "multi-strategy.html").read_text(encoding="utf-8")
        self.assertIn("FORWARD TEST — BUKAN REKOMENDASI", html)

    def test_r12_manual_positions_not_used_label(self):
        html = (STATIC / "index.html").read_text(encoding="utf-8")
        self.assertIn("Posisi Manual · BELUM DIPAKAI", html)
        self.assertIn("BELUM DIPAKAI — belum digunakan kembali", html)

    def test_r5_sonar_additional_feature_note(self):
        html = (STATIC / "sonar.html").read_text(encoding="utf-8")
        self.assertIn("Cek data yang ada", html)
        self.assertIn("139.474 pulse resolved 180m", html)
        self.assertIn("Sonar tetap konteks tambahan, bukan sinyal entry", html)


if __name__ == "__main__":
    unittest.main()
