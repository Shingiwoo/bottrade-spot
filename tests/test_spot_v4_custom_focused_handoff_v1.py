from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import tempfile
import unittest

from spot_v4_web.custom_focused_handoff_v1 import (
    ManualHandoffError,
    current_btc_watch_gate,
    handoff_candidates,
    link_manual_position,
    macro_at_trigger,
    read_manual_links,
)


class ManualCustomHandoffTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.alert_root = self.root / "custom"
        (self.alert_root / "signals").mkdir(parents=True)
        self.focused_root = self.root / "focused"
        self.trigger = datetime(2026, 10, 8, 5, 7, 10, tzinfo=timezone.utc)
        self.alert_id = "nom-trigger-a1"
        self.holder = {
            "focused_position_id": "FP-20261008-NOMUSDT-AABBCCDDEE",
            "symbol": "NOMUSDT",
            "status": "ACTIVE",
            "position_type": "ACTIVE_MANUAL_POSITION",
            "actual_entry": 0.002347,
            "entry_at": (self.trigger + timedelta(minutes=1)).isoformat(),
            "execution_effect": "NONE",
        }
        self.signal = {
            "custom_signal_id": self.alert_id,
            "symbol": "NOMUSDT",
            "alert_type": "CUSTOM_PLAN",
            "state": "OPEN",
            "trigger_count": 1,
            "triggered_at": self.trigger.isoformat(),
            # Tracker fill fields are not actual exchange fill evidence.
            "entry_filled_at": self.trigger.isoformat(),
            "fill_price": 0.00232,
            "execution_effect": "NONE",
            "be_mutation": False,
            "custom_plan": {
                "schema": "SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1",
                "symbol": "NOMUSDT",
                "entry": {"type": "ZONE", "low": 0.00229, "high": 0.002325},
                "execution_effect": "NONE",
                "canonical_ready": False,
            },
            "macro_context_at_trigger": {
                "status": "AVAILABLE",
                "btc_path_state": "PULLBACK_NEAR_REBASE",
                "event_risk": "HIGH",
                "macro_context_as_of": (self.trigger - timedelta(seconds=60)).isoformat(),
            },
        }
        self.save_signal()

    def save_signal(self):
        (self.alert_root / "signals" / (self.alert_id + ".json")).write_text(
            json.dumps(self.signal), encoding="utf-8"
        )

    def test_btc_at_trigger_waits_and_does_not_authorize_entry(self):
        gate = macro_at_trigger(self.signal)
        self.assertEqual(gate["btc_gate_at_trigger"], "WAIT_BTC")
        self.assertFalse(gate["entry_authorized"])
        self.assertFalse(gate["market_snapshot_is_current"])

    def test_missing_macro_fails_closed(self):
        signal = deepcopy(self.signal)
        signal["macro_context_at_trigger"] = None
        self.assertEqual(macro_at_trigger(signal)["btc_gate_at_trigger"], "DATA_STALE")

    def test_current_btc_watch_only_gate_never_authorizes_entry(self):
        fresh = {
            "snapshot_fresh": True,
            "rows": [{
                "symbol": "BTCUSDT",
                "position_type": "WATCH_ONLY",
                "execution_effect": "NONE",
                "current_price": 83045,
                "price_status": "FRESH",
                "data_quality": "FRESH",
                "observed_at": "2026-10-08T09:00:00Z",
                "internal_state": "SETUP_DEGRADED",
            }],
        }
        stressed = current_btc_watch_gate(fresh)
        self.assertEqual(stressed["status"], "WAIT_BTC")
        self.assertFalse(stressed["entry_authorized"])
        fresh["rows"][0]["internal_state"] = "WATCHING"
        self.assertEqual(current_btc_watch_gate(fresh)["status"], "MANUAL_REVIEW")
        fresh["snapshot_fresh"] = False
        self.assertEqual(current_btc_watch_gate(fresh)["status"], "DATA_STALE")
        fresh["snapshot_fresh"] = True
        fresh["rows"][0]["position_type"] = "ACTIVE_MANUAL_POSITION"
        self.assertEqual(current_btc_watch_gate(fresh)["status"], "DATA_STALE")

    def test_candidates_show_actual_trigger_but_no_synthetic_fill(self):
        candidates = handoff_candidates(self.alert_root, self.holder)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0]["alert_id"], self.alert_id)
        self.assertEqual(candidates[0]["btc_gate_at_trigger"], "WAIT_BTC")
        self.assertNotIn("fill_price", candidates[0])

    def test_manual_confirmation_required_and_watch_only_blocked(self):
        with self.assertRaisesRegex(ManualHandoffError, "EXPLICIT_MANUAL_ENTRY"):
            link_manual_position(self.alert_root, self.focused_root, self.holder, self.alert_id, confirmed_manual_entry=False)
        watch = {**self.holder, "position_type": "WATCH_ONLY", "actual_entry": None}
        with self.assertRaisesRegex(ManualHandoffError, "WATCH_ONLY_CANNOT"):
            link_manual_position(self.alert_root, self.focused_root, watch, self.alert_id, confirmed_manual_entry=True)
        self.assertEqual(read_manual_links(self.focused_root), [])

    def test_link_is_durable_idempotent_and_non_executable(self):
        one, reused = link_manual_position(self.alert_root, self.focused_root, self.holder, self.alert_id, confirmed_manual_entry=True)
        two, reused2 = link_manual_position(self.alert_root, self.focused_root, self.holder, self.alert_id, confirmed_manual_entry=True)
        self.assertFalse(reused)
        self.assertTrue(reused2)
        self.assertEqual(one, two)
        self.assertEqual(len(read_manual_links(self.focused_root)), 1)
        self.assertEqual(one["actual_entry_from_focused_registry"], 0.002347)
        self.assertNotEqual(one["actual_entry_from_focused_registry"], self.signal["fill_price"])
        self.assertFalse(one["order_submission_allowed"])
        self.assertFalse(one["broker_fill_verified"])
        self.assertFalse(one["be_mutation"])
        self.assertEqual(one["execution_effect"], "NONE")

    def test_conflicting_position_or_alert_rejected(self):
        link_manual_position(self.alert_root, self.focused_root, self.holder, self.alert_id, confirmed_manual_entry=True)
        other = {**self.holder, "focused_position_id": "FP-20261008-NOMUSDT-FFEEDDCCBB"}
        with self.assertRaisesRegex(ManualHandoffError, "ALREADY_LINKED"):
            link_manual_position(self.alert_root, self.focused_root, other, self.alert_id, confirmed_manual_entry=True)

    def test_stale_or_cancelled_signal_cannot_be_newly_linked(self):
        self.signal["state"] = "CANCELLED"
        self.save_signal()
        self.assertEqual(handoff_candidates(self.alert_root, self.holder), [])
        with self.assertRaisesRegex(ManualHandoffError, "ALERT_NOT_TRIGGERED"):
            link_manual_position(self.alert_root, self.focused_root, self.holder, self.alert_id, confirmed_manual_entry=True)

    def test_mismatched_symbol_rejected(self):
        other = {**self.holder, "symbol": "BTCUSDT"}
        with self.assertRaisesRegex(ManualHandoffError, "SYMBOL_MISMATCH"):
            link_manual_position(self.alert_root, self.focused_root, other, self.alert_id, confirmed_manual_entry=True)


if __name__ == "__main__":
    unittest.main()
