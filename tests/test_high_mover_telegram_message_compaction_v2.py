from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from screener_v33.high_mover_telegram import load_state, process_cycle


def observation(**updates):
    row = {
        "observation_id": "ENSOUSDT:20260806T0800Z",
        "symbol": "ENSOUSDT",
        "checkpoint_at": "2026-08-06T08:00:00+00:00",
        "checkpoint_price": 0.902,
        "checkpoint_change_24h_pct": -0.99,
        "checkpoint_quote_volume_usdt": 1_200_000,
        "first_discovered_at": "2026-08-06T08:05:00+00:00",
        "first_4pct_at": None,
        "max_forward_return_pct": 1.2,
        "last_forward_return_pct": 1.2,
        "last_price": 0.913,
        "last_observed_at": "2026-08-06T09:00:00+00:00",
        "leader_rotation": {
            "primary_source": "EARLY_MOMENTUM",
            "sources": ["EARLY_MOMENTUM", "REVERSAL"],
            "leader_score": 65.0,
            "persistence": {
                "consecutive_scans": 3,
                "change_acceleration_pp": 1.1,
            },
        },
        "gainer_diagnostic_member": True,
    }
    row.update(updates)
    return row


def record(**updates):
    row = {
        "symbol": "ENSOUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
        "score": 68,
        "blockers": ["CHANGE_24H_BELOW_5"],
        "smc_confluence": {
            "production_confluence": True,
            "structure_score": 4,
            "execution_readiness_score": 3,
            "ready_direction_gate": {"passed": True},
        },
        "support_resistance": {
            "room_gate_pass": True,
            "nearest_resistance_room_pct": 5.2,
            "support_maturity_gate_pass": True,
        },
        "pre_pump_structure": {
            "trigger_reference": 0.92,
            "retest_required": False,
            "chase_distance_pct": 1.0,
            "max_chase_distance_pct": 2.5,
        },
    }
    row.update(updates)
    return row


class Fixture:
    def __init__(self, root: Path):
        self.root = root
        self.shadow = root / "shadow_acceptance_v3335"
        self.shadow.mkdir(parents=True)
        self.tracker = self.shadow / "forward_high_mover_v3335.json"
        self.delivery = root / "telegram_high_mover_delivery_v1.json"
        self.library = root / "pattern.jsonl"
        self.run_index = 0

    def add_run(self, rows: list[dict]) -> Path:
        self.run_index += 1
        run = self.shadow / f"run_{self.run_index}"
        run.mkdir()
        (run / "hasil_screener_v3_3.json").write_text(json.dumps(rows), encoding="utf-8")
        for name in (
            "hasil_screener_risk_v3_3.json",
            "hasil_screener_blocked_v3_3.json",
            "hasil_gainer_diagnostic_v3_3.json",
            "hasil_leader_rotation_v3335.json",
            "hasil_pump_watch_v3_3.json",
            "hasil_pump_watch_risk_v3_3.json",
        ):
            (run / name).write_text("[]", encoding="utf-8")
        with (self.shadow / "runs.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps({"exit_code": 0, "output_dir": str(run)}) + "\n")
        return run

    def set_observation(self, row: dict) -> None:
        self.tracker.write_text(
            json.dumps({"active": {row["observation_id"]: row}}),
            encoding="utf-8",
        )

    def cycle(self):
        # Archived V2 compaction regression only. The live Phase9E0 route is
        # HARD RETIRED; opt in to former route strictly while mocks intercept
        # send/edit APIs, without changing any production setting.
        with patch("screener_v33.high_mover_telegram.LEGACY_EARLY_WATCH_TOPIC_RETIRED", False):
            return process_cycle(
                shadow_root=self.shadow,
                tracker_path=self.tracker,
                delivery_path=self.delivery,
                library_path=self.library,
                dry_run=False,
            )


ENV = {
    "TELEGRAM_BOT_TOKEN": "token",
    "TELEGRAM_CHAT_ID": "-1001",
    "TELEGRAM_THREAD_HM_EARLY_WATCH": "282",
    "TELEGRAM_THREAD_HM_SMC_CONFIRMED": "283",
    "TELEGRAM_THREAD_HM_OUTCOME": "285",
    "TELEGRAM_THREAD_SYSTEM": "287",
    "SCREENER_HM_EDIT_MIN_INTERVAL_SECONDS": "0",
    "SCREENER_HM_CLOSE_AFTER_MISSED_RUNS": "2",
    "SCREENER_HM_EARLY_TOP_N": "5",
    "SCREENER_HM_SMC_TOP_N": "3",
}


class HighMoverMessageCompactionV2Tests(unittest.TestCase):
    def test_current_legacy_early_topic_is_hard_retired(self):
        from screener_v33 import high_mover_telegram as hm
        with patch.dict(os.environ, ENV, clear=False):
            self.assertTrue(hm.LEGACY_EARLY_WATCH_TOPIC_RETIRED)
            self.assertEqual(hm.route_for_family("HM_EARLY_WATCH"), ("", "", None))
            self.assertEqual(hm.route_for_family("HM_SMC_CONFIRMED")[2], 283)

    def test_retired_topic_never_sends_even_with_eligible_candidate(self):
        # The actual process_cycle (not Fixture.cycle's archival emulation)
        # remains hard-retired. Every transport call is mocked and forbidden.
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, ENV, clear=False):
            fx = Fixture(Path(temp))
            fx.add_run([record()])
            fx.set_observation(observation())
            with (
                patch("screener_v33.high_mover_telegram.send_message") as send_mock,
                patch("screener_v33.high_mover_telegram.edit_message_text") as edit_mock,
            ):
                result = process_cycle(
                    shadow_root=fx.shadow,
                    tracker_path=fx.tracker,
                    delivery_path=fx.delivery,
                    library_path=fx.library,
                    dry_run=False,
                )
            self.assertEqual(result["sent"], 0)
            self.assertEqual(result["edited"], 0)
            send_mock.assert_not_called()
            edit_mock.assert_not_called()
            saved = json.loads(fx.delivery.read_text(encoding="utf-8"))
            self.assertFalse(saved["active_messages"])

    def test_first_candidate_creates_canonical_message_id(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, ENV, clear=False):
            fx = Fixture(Path(temp))
            fx.add_run([record()])
            fx.set_observation(observation())
            with patch(
                "screener_v33.high_mover_telegram.send_message",
                return_value=(True, "DELIVERED", 101),
            ):
                result = fx.cycle()
            self.assertEqual(result["sent"], 1)
            self.assertEqual(result["edited"], 0)
            saved = json.loads(fx.delivery.read_text(encoding="utf-8"))
            active = list(saved["active_messages"].values())
            self.assertEqual(len(active), 1)
            self.assertEqual(active[0]["message_id"], 101)
            self.assertEqual(active[0]["revision"], 1)

    def test_unchanged_candidate_is_deduplicated_without_api_call(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, ENV, clear=False):
            fx = Fixture(Path(temp))
            fx.add_run([record()])
            fx.set_observation(observation())
            with patch(
                "screener_v33.high_mover_telegram.send_message",
                return_value=(True, "DELIVERED", 101),
            ):
                fx.cycle()
            with (
                patch("screener_v33.high_mover_telegram.send_message") as send_mock,
                patch("screener_v33.high_mover_telegram.edit_message_text") as edit_mock,
            ):
                result = fx.cycle()
            self.assertEqual(result["deduplicated"], 1)
            send_mock.assert_not_called()
            edit_mock.assert_not_called()

    def test_material_update_edits_same_message(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, ENV, clear=False):
            fx = Fixture(Path(temp))
            fx.add_run([record()])
            fx.set_observation(observation())
            with patch(
                "screener_v33.high_mover_telegram.send_message",
                return_value=(True, "DELIVERED", 101),
            ):
                fx.cycle()
            fx.set_observation(
                observation(
                    last_forward_return_pct=2.25,
                    max_forward_return_pct=2.25,
                    last_price=0.922,
                    last_observed_at="2026-08-06T09:20:00+00:00",
                )
            )
            with (
                patch("screener_v33.high_mover_telegram.send_message") as send_mock,
                patch(
                    "screener_v33.high_mover_telegram.edit_message_text",
                    return_value=(True, "EDITED"),
                ) as edit_mock,
            ):
                result = fx.cycle()
            self.assertEqual(result["edited"], 1)
            self.assertEqual(result["sent"], 0)
            send_mock.assert_not_called()
            self.assertEqual(edit_mock.call_args.args[2], 101)
            saved = json.loads(fx.delivery.read_text(encoding="utf-8"))
            active = list(saved["active_messages"].values())[0]
            self.assertEqual(active["message_id"], 101)
            self.assertEqual(active["revision"], 2)

    def test_new_episode_creates_new_message(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, ENV, clear=False):
            fx = Fixture(Path(temp))
            fx.add_run([record()])
            fx.set_observation(observation())
            with patch(
                "screener_v33.high_mover_telegram.send_message",
                return_value=(True, "DELIVERED", 101),
            ):
                fx.cycle()
            fx.set_observation(
                observation(
                    observation_id="ENSOUSDT:20260806T1200Z",
                    checkpoint_at="2026-08-06T12:00:00+00:00",
                    first_discovered_at="2026-08-06T12:05:00+00:00",
                    last_observed_at="2026-08-06T12:10:00+00:00",
                )
            )
            with patch(
                "screener_v33.high_mover_telegram.send_message",
                return_value=(True, "DELIVERED", 202),
            ):
                result = fx.cycle()
            self.assertEqual(result["sent"], 1)
            saved = json.loads(fx.delivery.read_text(encoding="utf-8"))
            ids = sorted(item["message_id"] for item in saved["active_messages"].values())
            self.assertEqual(ids, [101, 202])

    def test_outcome_milestones_are_internal_only(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, ENV, clear=False):
            fx = Fixture(Path(temp))
            # Keep the record out of EARLY delivery so this test isolates outcome bookkeeping.
            fx.add_run([record(status="AVOID_CHASE", blockers=["SEVERE_CHASE"])])
            row20 = observation(
                first_4pct_at="2026-08-06T09:00:00+00:00",
                first_20pct_at="2026-08-06T10:00:00+00:00",
                max_forward_return_pct=20.0,
                last_forward_return_pct=20.0,
            )
            fx.set_observation(row20)
            fx.delivery.write_text(
                json.dumps({
                    "episodes": {
                        "ENSOUSDT": {
                            "episode_id": "ENSO-EP",
                            "symbol": "ENSOUSDT",
                            "observation_id": row20["observation_id"],
                            "early_sent": True,
                            "smc_sent": False,
                            "outcomes_sent": [],
                        }
                    },
                    "delivered": {},
                    "active_messages": {},
                }),
                encoding="utf-8",
            )
            with patch("screener_v33.high_mover_telegram.send_message") as send_mock:
                first = fx.cycle()
            self.assertEqual(first["outcome_candidates"], 1)
            self.assertEqual(first["sent"], 0)
            send_mock.assert_not_called()
            saved = json.loads(fx.delivery.read_text(encoding="utf-8"))
            self.assertEqual(saved["episodes"]["ENSOUSDT"]["outcomes_sent"], [20])
            self.assertFalse(any(
                item.get("family") == "HM_OUTCOME"
                for item in saved.get("active_messages", {}).values()
            ))

            row50 = dict(row20)
            row50.update({
                "first_50pct_at": "2026-08-06T11:00:00+00:00",
                "max_forward_return_pct": 55.0,
                "last_forward_return_pct": 52.0,
                "last_price": 1.37,
                "last_observed_at": "2026-08-06T11:00:00+00:00",
            })
            fx.set_observation(row50)
            with (
                patch("screener_v33.high_mover_telegram.send_message") as send_mock,
                patch("screener_v33.high_mover_telegram.edit_message_text") as edit_mock,
            ):
                second = fx.cycle()
            self.assertEqual(second["outcome_candidates"], 1)
            self.assertEqual(second["sent"], 0)
            self.assertEqual(second["edited"], 0)
            send_mock.assert_not_called()
            edit_mock.assert_not_called()
            saved = json.loads(fx.delivery.read_text(encoding="utf-8"))
            self.assertEqual(saved["episodes"]["ENSOUSDT"]["outcomes_sent"], [20, 50])

    def test_candidate_is_closed_after_two_new_run_misses(self):
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, ENV, clear=False):
            fx = Fixture(Path(temp))
            fx.add_run([record()])
            fx.set_observation(observation())
            with patch(
                "screener_v33.high_mover_telegram.send_message",
                return_value=(True, "DELIVERED", 404),
            ):
                fx.cycle()

            blocked = record(status="AVOID_CHASE", blockers=["SEVERE_CHASE"])
            fx.add_run([blocked])
            with patch("screener_v33.high_mover_telegram.edit_message_text") as edit_mock:
                first_miss = fx.cycle()
            self.assertEqual(first_miss["closed"], 0)
            edit_mock.assert_not_called()

            fx.add_run([blocked])
            with patch(
                "screener_v33.high_mover_telegram.edit_message_text",
                return_value=(True, "EDITED"),
            ) as edit_mock:
                second_miss = fx.cycle()
            self.assertEqual(second_miss["closed"], 1)
            self.assertEqual(edit_mock.call_args.args[2], 404)
            saved = json.loads(fx.delivery.read_text(encoding="utf-8"))
            active = list(saved["active_messages"].values())[0]
            self.assertTrue(active["closed"])

    def test_v1_state_is_preserved_and_migrated_in_place(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "state.json"
            path.write_text(
                json.dumps({
                    "schema_version": "1.0.0",
                    "delivered": {"legacy": {"family": "HM_EARLY_WATCH"}},
                    "episodes": {},
                }),
                encoding="utf-8",
            )
            state = load_state(path)
            self.assertIn("legacy", state["delivered"])
            self.assertEqual(state["active_messages"], {})
            self.assertTrue(state["migrated_from_v1"])


if __name__ == "__main__":
    unittest.main()
