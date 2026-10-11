from __future__ import annotations

import os
import unittest
from unittest.mock import patch

import screener_v33.high_mover_telegram as hm
from screener_v33.high_mover_telegram import (
    EVENT_FAMILIES,
    CandidateDecision,
    format_early_watch,
    format_smc_confirmed,
    rename_topics,
)


def observation(**updates):
    row = {
        "symbol": "DODOUSDT",
        "checkpoint_price": 0.01827,
        "last_price": 0.01849,
        "last_forward_return_pct": 1.2,
        "last_observed_at": "2026-08-08T12:00:00+00:00",
    }
    row.update(updates)
    return row


def pre_ready(**updates):
    row = {
        "symbol": "DODOUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
        "smc_confluence": {
            "structure_score": 3,
            "execution_readiness_score": 3,
        },
        "support_resistance": {
            "nearest_resistance_room_pct": 5.2,
            "support_maturity_gate_pass": True,
        },
    }
    row.update(updates)
    return row


def ready(**updates):
    row = pre_ready(
        status="READY_SIGNAL",
        signal_id=5102,
        canonical_signal={
            "signal_id": 5102,
            "entry_zone": [0.01842, 0.01858],
            "invalid_below": 0.01791,
            "targets": [
                {"price": 0.01946},
                {"price": 0.02051},
                {"price": 0.02185},
                {"price": 0.02310},
                {"price": 0.02440},
                {"price": 0.02600},
                {"price": 0.02750},
            ],
            "risk_pct": 3.11,
            "planned_rr": 1.61,
            "trigger_timeframe": "15m",
            "trigger_source": "PRE_PUMP_FRESH_INTERNAL_BOS",
            "trigger_closed_at": "2026-08-08T11:59:59+00:00",
        },
    )
    row.update(updates)
    return row


class HMIndonesianSimplePresentationV4Tests(unittest.TestCase):
    def setUp(self):
        self.decision = CandidateDecision(True, 72.0, "PRE_PUMP_HIGH_MOVER", ("TEST",))

    def test_internal_family_contract_stays_exactly_three(self):
        self.assertEqual(EVENT_FAMILIES, {"HM_EARLY_WATCH", "HM_SMC_CONFIRMED", "SYSTEM"})

    def test_early_wait_trigger_exact_simple_contract(self):
        text = format_early_watch(observation(), pre_ready(), self.decision)
        self.assertTrue(text.startswith("🚀 PEMANTAUAN AWAL\n\n$DODO/USDT\nStatus: 🔵 MENUNGGU TRIGGER"))
        for required in (
            "Harga deteksi : 0.01827",
            "Harga sekarang: 0.01849",
            "Move saat ini : +1.20%",
            "HM score awal : 72.0/100",
            "Struktur      : MENGUAT",
            "Room          : +5.20%",
            "Support       : VALID",
            "Signal entry: BELUM",
        ):
            self.assertIn(required, text)
        for forbidden in (
            "HM EARLY WATCH", "HM SMC CONFIRMED", "UPDATE #", "Class:",
            "Discovery:", "Status scanner:", "Blocker utama:", "Catatan:",
            "Diperbarui:", "Setup:",
        ):
            self.assertNotIn(forbidden, text)

    def test_armed_is_simple_confirmation_label(self):
        text = format_early_watch(observation(), pre_ready(status="ARMED"), self.decision)
        self.assertIn("Status: 🟠 MENUNGGU KONFIRMASI", text)
        self.assertIn("Signal entry: BELUM", text)

    def test_ready_message_exact_simple_contract_and_canonical_trigger_timeframe(self):
        text = format_smc_confirmed(observation(), ready(), self.decision)
        self.assertTrue(text.startswith("🔥 SIAP ENTRY #5102\n\n$DODO/USDT\nLONG — SPOT"))
        for required in (
            "Entry: 0.01842 – 0.01858",
            "Invalid / SL: 0.01791",
            "TP1: 0.01946",
            "TP2: 0.02051",
            "TP3: 0.02185",
            "TP4: 0.0231",
            "TP5: 0.0244",
            "Extended targets: TP6–TP7 tersedia",
            "Risk: 3.11%",
            "R:R TP1: 1:1.61",
            "Trigger TF: 15m",
            "Trigger: PRE_PUMP_FRESH_INTERNAL_BOS",
            "Trigger closed: 2026-08-08T11:59:59+00:00",
            "Status: ✅ READY",
            "Mode: PAPER TRADE",
        ):
            self.assertIn(required, text)
        for forbidden in (
            "HM SMC CONFIRMED", "UPDATE #", "Setup:", "Diperbarui:",
            "Status scanner:", "Blocker utama:", "Catatan:",
        ):
            self.assertNotIn(forbidden, text)

    def test_presentation_version_forces_material_hash_refresh(self):
        material = hm._material_payload(
            "HM_EARLY_WATCH",
            observation(symbol="DODOUSDT"),
            pre_ready(),
            72.0,
            episode_id="DODOUSDT:EP",
        )
        self.assertEqual(material["presentation_version"], "HM_TELEGRAM_INDONESIAN_SIMPLE_V4")
        self.assertEqual(hm.HM_TELEGRAM_PRESENTATION_VERSION, "HM_TELEGRAM_INDONESIAN_SIMPLE_V4")

    def test_topic_rename_uses_indonesian_labels_but_same_internal_routes(self):
        env = {
            "TELEGRAM_BOT_TOKEN": "token",
            "TELEGRAM_CHAT_ID": "-1001",
            "TELEGRAM_THREAD_HM_EARLY_WATCH": "282",
            "TELEGRAM_THREAD_HM_SMC_CONFIRMED": "283",
            "TELEGRAM_THREAD_SYSTEM": "287",
            "SCREENER_ENV_FILE": "/tmp/definitely-missing-hm-v4.env",
        }
        calls = []
        with patch.dict(os.environ, env, clear=False), patch.object(
            hm, "edit_forum_topic", side_effect=lambda token, chat, thread, name: (calls.append((thread, name)) or (True, "RENAMED"))
        ):
            result = rename_topics()
        # Phase9E0 retired the legacy early-watch route; topic rename must
        # not silently revive it. READY and SYSTEM remain usable.
        self.assertEqual(result["renamed"], 2)
        self.assertEqual(result["attempted"], 2)
        self.assertIn({"family": "HM_EARLY_WATCH", "error": "ROUTE_NOT_CONFIGURED"}, result["errors"])
        self.assertEqual(calls, [
            (283, "🔥 SIAP ENTRY"),
            (287, "⚙️ SISTEM"),
        ])


if __name__ == "__main__":
    unittest.main()
