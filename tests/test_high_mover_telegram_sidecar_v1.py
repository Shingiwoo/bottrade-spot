from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from screener_v33.high_mover_telegram import (
    assess_early_watch,
    assess_smc_confirmed,
    canonical_observations,
    process_cycle,
    route_for_family,
)
from screener_v33.telegram_notifier import notify_lifecycle_events, notify_scan


def observation(**updates):
    row = {
        "observation_id": "DODOUSDT:20260805T1000Z",
        "symbol": "DODOUSDT",
        "checkpoint_at": "2026-08-05T10:00:00+00:00",
        "checkpoint_price": 0.01827,
        "checkpoint_change_24h_pct": -2.4,
        "checkpoint_quote_volume_usdt": 1_650_000,
        "first_discovered_at": "2026-08-05T10:05:00+00:00",
        "first_4pct_at": None,
        "max_forward_return_pct": 1.2,
        "last_forward_return_pct": 1.2,
        "last_price": 0.01849,
        "leader_rotation": {
            "primary_source": "SCAN_ACCELERATION",
            "sources": ["SCAN_ACCELERATION", "TOP_GAINER"],
            "leader_score": 74.0,
            "persistence": {
                "consecutive_scans": 3,
                "change_acceleration_pp": 1.7,
            },
        },
        "gainer_diagnostic_member": True,
    }
    row.update(updates)
    return row


def record(**updates):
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
        "pre_pump_structure": {
            "trigger_reference": 0.0185,
            "retest_required": False,
            "chase_distance_pct": 1.0,
            "max_chase_distance_pct": 2.5,
        },
    }
    row.update(updates)
    return row


class HighMoverTelegramSidecarTests(unittest.TestCase):
    def test_early_watch_accepts_pre_pump_rotation(self):
        decision = assess_early_watch(observation(), record())
        self.assertTrue(decision.eligible)
        self.assertGreaterEqual(decision.score, 55)
        self.assertEqual(decision.classification, "PRE_PUMP_HIGH_MOVER")

    def test_early_watch_blocks_severe_chase(self):
        decision = assess_early_watch(
            observation(),
            record(status="AVOID_CHASE", blockers=["SEVERE_CHASE"]),
        )
        self.assertFalse(decision.eligible)
        self.assertIn("SEVERE_CHASE", decision.reasons)

    def test_smc_requires_core_ready_and_execution_contract(self):
        early = assess_early_watch(observation(), record())
        armed = assess_smc_confirmed(
            observation(), record(status="ARMED"), early_profile_score=early.score
        )
        self.assertFalse(armed.eligible)
        self.assertIn("CORE_READY_SIGNAL_REQUIRED", armed.reasons)

        ready = record(
            status="READY_SIGNAL",
            canonical_signal={
                "entry_zone": [0.0184, 0.0185],
                "invalid_below": 0.0179,
                "targets": [{"price": 0.0195}, {"price": 0.0205}],
                "rr": 1.8,
                "trigger_closed_at": "2026-08-05T10:09:59+00:00",
            },
        )
        confirmed = assess_smc_confirmed(
            observation(), ready, early_profile_score=early.score
        )
        self.assertTrue(confirmed.eligible)

        incomplete = record(status="READY_SIGNAL", canonical_signal={"entry_zone": [0.0184, 0.0185]})
        blocked = assess_smc_confirmed(
            observation(), incomplete, early_profile_score=early.score
        )
        self.assertFalse(blocked.eligible)
        self.assertIn("INVALIDATION_MISSING", blocked.reasons)

    def test_canonicalizes_checkpoint_rows_by_symbol(self):
        rows = [
            observation(observation_id="DODO:1", checkpoint_at="2026-08-05T10:00:00+00:00"),
            observation(
                observation_id="DODO:2",
                checkpoint_at="2026-08-05T12:00:00+00:00",
                max_forward_return_pct=22,
                first_20pct_at="2026-08-05T14:00:00+00:00",
            ),
        ]
        result = canonical_observations(rows)["DODOUSDT"]
        self.assertEqual(result["observation_id"], "DODO:1")
        self.assertEqual(result["max_forward_return_pct"], 22)
        self.assertEqual(result["_checkpoint_observation_count"], 2)

    def test_topic_routes_are_only_three_families(self):
        env = {
            "TELEGRAM_BOT_TOKEN": "token",
            "TELEGRAM_CHAT_ID": "-1001",
            "TELEGRAM_THREAD_HM_EARLY_WATCH": "282",
            "TELEGRAM_THREAD_HM_SMC_CONFIRMED": "283",
            "TELEGRAM_THREAD_HM_OUTCOME": "285",
            "TELEGRAM_THREAD_SYSTEM": "287",
        }
        with patch.dict(os.environ, env, clear=False):
            # Phase9E0 never routes the retired HM early-watch topic, even
            # with a formerly configured thread ID.
            self.assertEqual(route_for_family("HM_EARLY_WATCH"), ("", "", None))
            self.assertEqual(route_for_family("HM_SMC_CONFIRMED")[2], 283)
            self.assertEqual(route_for_family("SYSTEM")[2], 287)
            # HM_OUTCOME is no longer a Telegram family; unknown families route to SYSTEM.
            self.assertEqual(route_for_family("HM_OUTCOME")[2], 287)

    def test_cutover_flag_disables_legacy_scan_and_lifecycle_topics(self):
        with tempfile.TemporaryDirectory() as temp:
            flag = Path(temp) / "cutover.enabled"
            flag.write_text("enabled\n", encoding="utf-8")
            env = {
                "SCREENER_TELEGRAM_ENABLED": "1",
                "TELEGRAM_BOT_TOKEN": "token",
                "TELEGRAM_CHAT_ID": "-1001",
                "SCREENER_HM_TOPIC_CUTOVER_FLAG": str(flag),
            }
            with patch.dict(os.environ, env, clear=False):
                scan = notify_scan([record(status="READY_SIGNAL", canonical_signal={"signal_id": 1})], [], historical=False, shadow_mode=True)
                lifecycle = notify_lifecycle_events([{"event_type": "TP1_HIT", "symbol": "DODOUSDT"}])
            self.assertEqual(scan["reason"], "HM_TOPIC_CUTOVER_BROAD_SCAN_DISABLED")
            self.assertEqual(lifecycle["reason"], "HM_TOPIC_CUTOVER_LEGACY_LIFECYCLE_DISABLED")

    def test_process_cycle_exact_20_is_inclusive_and_store_is_separate(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            shadow = root / "shadow_acceptance_v3335"
            run = shadow / "run_1"
            run.mkdir(parents=True)
            (shadow / "runs.jsonl").write_text(
                json.dumps({"exit_code": 0, "output_dir": str(run)}) + "\n",
                encoding="utf-8",
            )
            (run / "hasil_screener_v3_3.json").write_text(
                json.dumps([record(status="ARMED")]), encoding="utf-8"
            )
            for name in (
                "hasil_screener_risk_v3_3.json",
                "hasil_screener_blocked_v3_3.json",
                "hasil_gainer_diagnostic_v3_3.json",
                "hasil_leader_rotation_v3335.json",
                "hasil_pump_watch_v3_3.json",
                "hasil_pump_watch_risk_v3_3.json",
            ):
                (run / name).write_text("[]", encoding="utf-8")
            tracker = shadow / "forward_high_mover_v3335.json"
            row = observation(max_forward_return_pct=20.0, first_4pct_at="2026-08-05T11:00:00+00:00")
            tracker.write_text(json.dumps({"active": {row["observation_id"]: row}}), encoding="utf-8")
            delivery = root / "telegram_high_mover_delivery_v1.json"
            library = root / "pattern.jsonl"
            delivery.write_text(
                json.dumps({
                    "episodes": {
                        "DODOUSDT": {
                            "episode_id": "ep",
                            "symbol": "DODOUSDT",
                            "observation_id": "DODOUSDT:20260805T1000Z",
                            "early_sent": True,
                            "smc_sent": False,
                            "outcomes_sent": [],
                        }
                    },
                    "delivered": {},
                }),
                encoding="utf-8",
            )
            env = {
                "TELEGRAM_BOT_TOKEN": "token",
                "TELEGRAM_CHAT_ID": "-1001",
                "TELEGRAM_THREAD_HM_OUTCOME": "285",
            }
            with (
                patch.dict(os.environ, env, clear=False),
                patch("screener_v33.high_mover_telegram.send_message", return_value=(True, "DELIVERED", 9001)),
            ):
                result = process_cycle(
                    shadow_root=shadow,
                    tracker_path=tracker,
                    delivery_path=delivery,
                    library_path=library,
                    dry_run=False,
                )
            self.assertEqual(result["outcome_candidates"], 1)
            saved = json.loads(delivery.read_text(encoding="utf-8"))
            self.assertIn(20, saved["episodes"]["DODOUSDT"]["outcomes_sent"])
            self.assertTrue(library.exists())


if __name__ == "__main__":
    unittest.main()
