from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from screener_v33.config import VERSION
from screener_v33.engine import canonical_ready_payload, save_outputs
from screener_v33.gainer_persistence import update_gainer_persistence
from screener_v33.lifecycle_store import claim_ready_plan, update_outcome
from screener_v33.pre_pump_structure import evaluate_pre_pump_structure
from screener_v33.signals import _pre_pump_risk_geometry
from screener_v33.support_resistance import Zone
from screener_v33.telegram_notifier import notify_lifecycle_events
from screener_v33.trigger_contracts import main_trigger_contract
from scripts.shadow_acceptance_v3333 import classify_ordered_trades


def smc_payload(zone: str = "DISCOUNT") -> dict:
    event = {"direction": "BULLISH", "kind": "BOS", "level": 1.02, "event_at": "2026-07-29T00:00:00Z"}
    return {
        "production_confluence": True,
        "execution_readiness_score": 5,
        "warnings": ["PREMIUM_ZONE"] if zone == "PREMIUM" else [],
        "dealing_range": {"zone": zone},
        "setup_structure": {
            "fresh_bullish_choch_then_bos": True,
            "bias": "BULLISH",
            "bullish_bos_after_choch": event,
            "last_event": event,
        },
        "internal_execution": {"last_event": event},
        "ready_direction_gate": {"passed": True},
    }


def snr_payload(*, mature: bool = True, room: float = 6.0) -> dict:
    support = {
        "zone_id": "1h:SUPPORT:ROLE_REVERSAL:1:1",
        "direction": "SUPPORT",
        "top": 1.01,
        "bottom": 1.0,
        "timeframe": "1h",
        "method": "ROLE_REVERSAL",
        "maturity_pass": mature,
        "touch_episodes": 1 if mature else 0,
        "duration_bars": 1 if mature else 0,
    }
    return {
        "available": True,
        "nearest_support": support if mature else None,
        "nearest_support_candidate": support,
        "support_maturity_gate_pass": mature,
        "nearest_resistance": {"zone_id": "4h:R", "bottom": 1.08, "top": 1.1},
        "nearest_resistance_room_pct": room,
        "room_gate_pass": room >= 4.0,
        "by_timeframe": {"1h": {"atr": 0.01}},
    }


class Patch3333QualityRearmTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_role_reversal_zone_requires_age_and_touch(self):
        zone = Zone(
            direction="SUPPORT", top=1.01, bottom=1.0, base_price=1.0,
            timeframe="1h", method="ROLE_REVERSAL", origin_index=1,
            available_index=2, origin_at=None, available_at=None,
            duration_bars=0, touch_episodes=0,
        )
        self.assertFalse(zone.as_dict()["maturity_pass"])
        zone.duration_bars = 1
        zone.touch_episodes = 1
        self.assertTrue(zone.as_dict()["maturity_pass"])
        self.assertTrue(zone.as_dict()["accepted_retest"])

    def test_premium_zone_is_wait_retest_not_ready_eligible(self):
        result = evaluate_pre_pump_structure(
            current_price=1.02,
            features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}},
            smc=smc_payload("PREMIUM"),
            support_resistance=snr_payload(mature=True),
        )
        self.assertTrue(result["eligible"])
        self.assertEqual(result["status"], "ARMED")
        self.assertIn("PREMIUM_ZONE_TWO_STAGE_RETEST_REQUIRED", result["blockers"])

    def test_gainer_persistence_requires_two_consecutive_scans(self):
        ticker = {"symbol": "TESTUSDT", "lastPrice": "1", "priceChangePercent": "4.5"}
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "persistence.json"
            first = update_gainer_persistence([ticker], observed_at=pd.Timestamp("2026-07-29T00:00:00Z"), path=path)
            second = update_gainer_persistence([dict(ticker, lastPrice="1.01", priceChangePercent="5")], observed_at=pd.Timestamp("2026-07-29T00:15:00Z"), path=path)
        self.assertEqual(first["TESTUSDT"]["consecutive_scans"], 1)
        self.assertEqual(second["TESTUSDT"]["consecutive_scans"], 2)
        self.assertAlmostEqual(second["TESTUSDT"]["change_acceleration_pp"], 0.5)

    def test_pre_pump_trigger_requires_accepted_retest(self):
        count = 30
        close = [0.99 + index * 0.001 for index in range(count)]
        frame = pd.DataFrame({
            "open": [value - 0.0005 for value in close],
            "high": [value + 0.001 for value in close],
            "low": [value - 0.001 for value in close],
            "close": close,
            "quote_volume": [100.0] * (count - 1) + [500.0],
        })
        record = {
            "schema_version": "3.3.34",
            "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
            "trade_reference": {"entry_reference": 1.0},
            "pre_pump_structure": {
                "eligible": True,
                "trigger_reference": 1.0,
                "internal_event": {"direction": "BULLISH"},
                "retest_required": True,
                "retest_zone": {"bottom": 0.90, "top": 0.91},
            },
        }
        blocked = main_trigger_contract(record, frame)
        self.assertFalse(blocked["passed"])
        self.assertEqual(blocked["reason"], "PREMIUM_RETEST_TOUCH_MISSING")
        record["pre_pump_structure"]["retest_zone"] = {"bottom": 1.008, "top": 1.012}
        accepted = main_trigger_contract(record, frame)
        self.assertTrue(accepted["evidence"]["retest_touched"])
        self.assertFalse(accepted["evidence"]["retest_accepted"])
        self.assertFalse(accepted["passed"])

    def test_risk_geometry_moves_stop_below_mature_support(self):
        result = _pre_pump_risk_geometry(
            mode="PRE_PUMP_STRUCTURE_ARMED",
            entry=1.02,
            lower=1.01,
            original_invalid=1.0001,
            spread=0.0002,
            support_resistance=snr_payload(mature=True),
        )
        self.assertTrue(result["passed"], result)
        self.assertLess(result["recommended_invalid"], 1.0)
        self.assertGreaterEqual(result["stop_from_entry_low_pct"], 0.2)

    def test_lifecycle_blocks_terminal_resurrection_and_claims_generation_two(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "lifecycle.json"
            first = {"symbol": "FFUSDT", "plan_generation_id": "PG-1", "best_mode": "PRE_PUMP_STRUCTURE_ARMED"}
            self.assertTrue(claim_ready_plan(first, "2026-07-29T00:00:00Z", path=path)["claimed"])
            update_outcome("PG-1", "STOP_FIRST", "2026-07-29T00:05:00Z", path=path)
            resurrect = claim_ready_plan(dict(first), "2026-07-29T01:00:00Z", path=path)
            self.assertEqual(resurrect["reason"], "TERMINAL_PLAN_RESURRECTION_BLOCKED")
            second = {"symbol": "FFUSDT", "plan_generation_id": "PG-2", "best_mode": "PRE_PUMP_STRUCTURE_ARMED"}
            claim = claim_ready_plan(second, "2026-07-29T01:00:00Z", path=path)
            self.assertTrue(claim["claimed"], claim)
            self.assertEqual(claim["plan_generation_number"], 2)
            self.assertEqual(claim["parent_plan_generation_id"], "PG-1")


    def test_shadow_outcome_distinguishes_stop_then_new_rebound(self):
        ready = pd.Timestamp("2026-07-29T00:00:00Z")
        trades = pd.DataFrame([
            {"agg_id": 1, "price": 1.01, "time": ready + pd.to_timedelta(1, unit="min")},
            {"agg_id": 2, "price": 0.97, "time": ready + pd.to_timedelta(2, unit="min")},
            {"agg_id": 3, "price": 0.94, "time": ready + pd.to_timedelta(1, unit="h")},
            {"agg_id": 4, "price": 1.02, "time": ready + pd.to_timedelta(3, unit="h")},
        ])
        result = classify_ordered_trades(
            trades, entry=1.0, stop=0.98, target=1.05, ready_at=ready
        )
        self.assertEqual(result["outcome"], "STOP_FIRST")
        self.assertEqual(result["classification"], "STOP_THEN_REBOUND_ENTRY")
        self.assertTrue(result["recovered_entry_after_stop"])

    def test_canonical_ready_artifact_has_one_flat_identity(self):
        record = {
            "symbol": "FFUSDT", "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
            "status": "READY_SIGNAL", "score": 90.0, "plan_generation_id": "PG-2",
            "plan_generation_number": 2,
            "canonical_signal": {
                "signal_id": "FFUSDT:PRE_PUMP_STRUCTURE_ARMED:PG-2",
                "symbol": "FFUSDT", "best_mode": "PRE_PUMP_STRUCTURE_ARMED",
                "plan_generation_id": "PG-2", "signal_generation": 2,
                "state_key": "FFUSDT::PG-2", "entry_reference": 1.0,
                "entry_zone": [0.99, 1.01], "invalid_below": 0.98,
                "targets": [{"price": 1.05}, {"price": 1.08}, {"price": 1.1}],
                "tp1": 1.05, "tp2": 1.08, "tp3": 1.1, "rr": 2.5,
            },
        }
        payload = canonical_ready_payload(record)
        self.assertEqual(payload["status"], "READY_SIGNAL")
        self.assertNotIn("canonical_signal", payload)
        with tempfile.TemporaryDirectory() as temp:
            save_outputs(Path(temp), [record], [])
            rows = json.loads((Path(temp) / "hasil_ready_signal_v3_3.json").read_text())
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["signal_id"], payload["signal_id"])
        self.assertEqual(rows[0]["tp1"], 1.05)

    @patch("screener_v33.telegram_notifier.requests.post")
    def test_lifecycle_telegram_routes_outcome_and_deduplicates(self, post: Mock):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"ok": True}
        post.return_value = response
        event = {
            "event_type": "STOP_FIRST", "symbol": "FFUSDT",
            "signal_id": "signal-1", "position_id": "shadow:signal-1",
            "event_time": "2026-07-29T00:05:00Z", "event_price": 0.98,
        }
        with tempfile.TemporaryDirectory() as temp, patch.dict(os.environ, {
            "TELEGRAM_BOT_TOKEN": "123:abc", "TELEGRAM_CHAT_ID": "-1001",
            "TELEGRAM_THREAD_OUTCOME": "104", "SCREENER_TELEGRAM_ENABLED": "1",
            "SCREENER_TELEGRAM_DELIVERY_STORE": str(Path(temp) / "delivery.json"),
            "SCREENER_ENV_FILE": str(Path(temp) / "none.env"),
        }, clear=False):
            first = notify_lifecycle_events([event])
            second = notify_lifecycle_events([event])
            state = json.loads((Path(temp) / "delivery.json").read_text())
        self.assertEqual(first["delivered"], 1)
        self.assertEqual(second["deduplicated"], 1)
        self.assertEqual(post.call_args.kwargs["json"]["message_thread_id"], 104)
        delivery = next(iter(state["delivered"].values()))
        self.assertEqual(delivery["family"], "OUTCOME")


if __name__ == "__main__":
    unittest.main()
