from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from screener_v33.high_mover_telegram import (
    EVENT_FAMILIES,
    assess_early_watch,
    assess_smc_confirmed,
    format_early_watch,
    format_smc_confirmed,
    route_for_family,
)


def observation(**updates):
    row = {
        "observation_id": "DODOUSDT:20260808T0800Z",
        "symbol": "DODOUSDT",
        "checkpoint_at": "2026-08-08T08:00:00+00:00",
        "checkpoint_price": 0.01827,
        "checkpoint_change_24h_pct": -2.4,
        "checkpoint_quote_volume_usdt": 1_650_000,
        "first_discovered_at": "2026-08-08T08:05:00+00:00",
        "first_4pct_at": None,
        "max_forward_return_pct": 1.2,
        "last_forward_return_pct": 1.2,
        "last_price": 0.01849,
        "last_observed_at": "2026-08-08T09:00:00+00:00",
        "leader_rotation": {
            "primary_source": "SCAN_ACCELERATION",
            "sources": ["SCAN_ACCELERATION", "TOP_GAINER"],
            "leader_score": 74.0,
            "persistence": {"consecutive_scans": 3, "change_acceleration_pp": 1.7},
        },
        "gainer_diagnostic_member": True,
    }
    row.update(updates)
    return row


def pre_ready(**updates):
    row = {
        "symbol": "DODOUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
        "score": 68,
        "blockers": [],
        "smc_confluence": {
            "production_confluence": True,
            "structure_score": 4,
            "execution_readiness_score": 4,
            "ready_direction_gate": {"passed": True},
        },
        "support_resistance": {
            "room_gate_pass": True,
            "nearest_resistance_room_pct": 5.2,
            "support_maturity_gate_pass": True,
        },
        "pre_pump_structure": {"trigger_reference": 0.0185},
    }
    row.update(updates)
    return row


def ready(**updates):
    row = pre_ready(
        status="READY_SIGNAL",
        plan_generation_id="PG-DODO-1",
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
            ],
            "rr": 1.61,
            "trigger_tf": "15m",
            "trigger_source": "CLOSED_RECLAIM_BOS_EMA13_HOLD",
            "trigger_closed_at": "2026-08-08T08:59:59+00:00",
        },
    )
    row.update(updates)
    return row


class HighMoverTelegramSimpleV3Tests(unittest.TestCase):
    def test_exactly_three_telegram_families(self):
        self.assertEqual(EVENT_FAMILIES, {"HM_EARLY_WATCH", "HM_SMC_CONFIRMED", "SYSTEM"})
        env = {
            "TELEGRAM_BOT_TOKEN": "token",
            "TELEGRAM_CHAT_ID": "-1001",
            "TELEGRAM_THREAD_HM_EARLY_WATCH": "282",
            "TELEGRAM_THREAD_HM_SMC_CONFIRMED": "283",
            "TELEGRAM_THREAD_SYSTEM": "287",
        }
        with patch.dict(os.environ, env, clear=False):
            # Phase9E0 never routes the retired HM early-watch topic, even
            # with a formerly configured thread ID.
            self.assertEqual(route_for_family("HM_EARLY_WATCH"), ("", "", None))
            self.assertEqual(route_for_family("HM_SMC_CONFIRMED")[2], 283)
            self.assertEqual(route_for_family("SYSTEM")[2], 287)
            self.assertEqual(route_for_family("HM_OUTCOME")[2], 287)

    def test_wait_trigger_stays_early_watch_and_is_simple(self):
        decision = assess_early_watch(observation(), pre_ready())
        self.assertTrue(decision.eligible)
        text = format_early_watch(observation(), pre_ready(), decision)
        self.assertIn("PEMANTAUAN AWAL", text)
        self.assertIn("MENUNGGU TRIGGER", text)
        self.assertIn("Signal entry: BELUM", text)
        self.assertNotIn("SIAP ENTRY", text)

    def test_early_profile_score_does_not_zero_after_4pct(self):
        before = assess_early_watch(observation(), pre_ready())
        after = assess_early_watch(
            observation(first_4pct_at="2026-08-08T09:15:00+00:00", max_forward_return_pct=8.4, last_forward_return_pct=7.2),
            pre_ready(),
        )
        self.assertTrue(before.eligible)
        self.assertTrue(after.eligible)
        self.assertEqual(before.score, after.score)
        self.assertGreater(after.score, 0)
        self.assertIn("MOVE_EXPANDED_PROFILE_PRESERVED", after.reasons)

    def test_armed_is_never_smc_confirmed(self):
        early = assess_early_watch(observation(), pre_ready())
        decision = assess_smc_confirmed(observation(), pre_ready(status="ARMED"), early_profile_score=early.score)
        self.assertFalse(decision.eligible)
        self.assertIn("CORE_READY_SIGNAL_REQUIRED", decision.reasons)

    def test_ready_with_full_execution_contract_is_confirmed(self):
        early = assess_early_watch(observation(), ready())
        decision = assess_smc_confirmed(observation(), ready(), early_profile_score=early.score)
        self.assertTrue(decision.eligible)
        text = format_smc_confirmed(observation(), ready(), decision)
        self.assertIn("SIAP ENTRY #5102", text)
        self.assertIn("Entry:", text)
        self.assertIn("Invalid / SL:", text)
        self.assertIn("TP1:", text)
        self.assertIn("Extended targets: TP6", text)
        self.assertIn("Status: ✅ READY", text)
        self.assertIn("Mode: PAPER TRADE", text)

    def test_ready_without_geometry_is_rejected(self):
        early = assess_early_watch(observation(), pre_ready())
        broken = ready(canonical_signal={"entry_zone": [0.01842, 0.01858]})
        decision = assess_smc_confirmed(observation(), broken, early_profile_score=early.score)
        self.assertFalse(decision.eligible)
        self.assertIn("INVALIDATION_MISSING", decision.reasons)
        self.assertIn("TARGETS_MISSING", decision.reasons)
        self.assertIn("CLOSED_TRIGGER_MISSING", decision.reasons)


if __name__ == "__main__":
    unittest.main()
