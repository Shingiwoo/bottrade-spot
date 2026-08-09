from __future__ import annotations

import unittest

import screener_v33.high_mover_telegram as hm

from screener_v33.high_mover_telegram import (
    CandidateDecision,
    _hm_v5_is_legacy_early_text,
    _hm_v5_normalize_legacy_early_text,
    format_early_watch,
    format_smc_confirmed,
)


def observation():
    return {
        "symbol": "TESTUSDT",
        "checkpoint_price": 0.22515,
        "last_price": 0.231605,
        "last_forward_return_pct": 1.16,
    }


def record(status="WAIT_TRIGGER"):
    return {
        "symbol": "TESTUSDT",
        "status": status,
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
        "smc_confluence": {
            "structure_score": 4,
            "execution_readiness_score": 4,
        },
        "support_resistance": {
            "nearest_resistance_room_pct": 4.73,
            "support_maturity_gate_pass": True,
        },
    }


class StrictSimpleV5Tests(unittest.TestCase):
    def test_early_template_has_only_simple_user_fields(self):
        text = format_early_watch(observation(), record(), CandidateDecision(True, 58.0, "PRE_PUMP", ()))
        self.assertTrue(text.startswith("🚀 PEMANTAUAN AWAL\n\n$TEST/USDT"))
        self.assertIn("Status: 🔵 MENUNGGU TRIGGER", text)
        self.assertIn("Harga deteksi :", text)
        self.assertIn("Harga sekarang:", text)
        self.assertIn("Move saat ini :", text)
        self.assertIn("HM score awal : 58.0/100", text)
        self.assertIn("Struktur      :", text)
        self.assertIn("Room          :", text)
        self.assertIn("Support       : VALID", text)
        self.assertIn("Signal entry: BELUM", text)
        for forbidden in ("UPDATE #", "Class:", "Stage:", "Blocker", "Continuation score", "TRACK / WATCH ONLY", "Catatan:"):
            self.assertNotIn(forbidden, text)

    def test_legacy_continuation_is_detected(self):
        legacy = "📌 HM CONTINUATION — UPDATE #1\nSymbol: TESTUSDT\nStage: CONTINUATION_ARMED"
        self.assertTrue(_hm_v5_is_legacy_early_text(legacy))
        self.assertFalse(_hm_v5_is_legacy_early_text("🚀 PEMANTAUAN AWAL\n\n$TEST/USDT"))

    def test_legacy_continuation_normalizes_to_simple_template(self):
        legacy = "\n".join([
            "📌 HM CONTINUATION — UPDATE #1",
            "Symbol: TESTUSDT",
            "Class: EARLY_CONTINUATION",
            "Stage: CONTINUATION_ARMED",
            "Harga deteksi: 0.22515",
            "Move sekarang dari deteksi: +1.16%",
            "Harga terakhir: 0.231605",
            "Current room: 4.73%",
            "Continuation score: 58.0/100",
            "Status TRACK / WATCH ONLY — continuation dipertahankan",
        ])
        text = _hm_v5_normalize_legacy_early_text(legacy)
        self.assertTrue(text.startswith("🚀 PEMANTAUAN AWAL"))
        self.assertIn("$TEST/USDT", text)
        self.assertIn("Status: 🟠 MENUNGGU KONFIRMASI", text)
        self.assertIn("Harga deteksi : 0.22515", text)
        self.assertIn("Harga sekarang: 0.231605", text)
        self.assertIn("Move saat ini : +1.16%", text)
        self.assertIn("HM score awal : 58.0/100", text)
        self.assertIn("Room          : 4.73%", text)
        self.assertNotIn("HM CONTINUATION", text)
        self.assertNotIn("UPDATE #", text)
        self.assertNotIn("TRACK / WATCH ONLY", text)

    def test_armed_preserves_v4_confirmation_semantics(self):
        text = format_early_watch(observation(), record("ARMED"), CandidateDecision(True, 58.0, "PRE_PUMP", ()))
        self.assertIn("Status: 🟠 MENUNGGU KONFIRMASI", text)
        self.assertNotIn("Status: 🔵 MENUNGGU TRIGGER", text)

    def test_v5_firewall_does_not_replace_v4_material_presentation_version(self):
        material = hm._material_payload(
            "HM_EARLY_WATCH", observation(), record(), 58.0, episode_id="TESTUSDT:EP"
        )
        self.assertEqual(hm.HM_TELEGRAM_PRESENTATION_VERSION, "HM_TELEGRAM_INDONESIAN_SIMPLE_V4")
        self.assertEqual(material["presentation_version"], "HM_TELEGRAM_INDONESIAN_SIMPLE_V4")
        self.assertEqual(hm.HM_TELEGRAM_STRICT_FIREWALL_VERSION, "HM_TELEGRAM_STRICT_SIMPLE_V5_R1")

    def test_system_text_is_not_normalized(self):
        value = "⚙️ SISTEM\nscanner healthy"
        self.assertEqual(_hm_v5_normalize_legacy_early_text(value), value)

    def test_ready_template_remains_ready_only_shape(self):
        ready = record("READY_SIGNAL")
        ready["canonical_signal"] = {
            "signal_id": 5102,
            "entry_zone": [1.0, 1.01],
            "invalid_below": 0.97,
            "targets": [
                {"price": 1.05}, {"price": 1.10}, {"price": 1.15},
                {"price": 1.20}, {"price": 1.25}, {"price": 1.30},
            ],
            "rr": 1.8,
            "risk_pct": 3.0,
            "trigger_timeframe": "15m",
            "trigger_source": "PRE_PUMP_FRESH_INTERNAL_BOS",
            "trigger_closed_at": "2026-08-08T12:00:00+00:00",
        }
        text = format_smc_confirmed(observation(), ready, CandidateDecision(True, 70.0, "READY", ()))
        self.assertTrue(text.startswith("🔥 SIAP ENTRY #5102"))
        self.assertIn("Status: ✅ READY", text)
        self.assertIn("Mode: PAPER TRADE", text)
        self.assertIn("Extended targets: TP6 tersedia", text)
        self.assertNotIn("UPDATE #", text)
        self.assertNotIn("HM CONTINUATION", text)


if __name__ == "__main__":
    unittest.main()
