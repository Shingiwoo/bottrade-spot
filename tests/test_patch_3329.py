from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

from screener_v33.config import VERSION
from screener_v33.indicators import detect_continuation_reclaim
from screener_v33.lifecycle_store import (
    register_ready,
    suppress_new_plan,
    update_outcome,
)
from screener_v33.plan_lifecycle import attach_plan_generation, plan_generation_id
from screener_v33.trigger_contracts import main_trigger_contract
from scripts.replay_episode_controls_v3329 import classify_ordered_trades


def frame(rows: int = 80) -> pd.DataFrame:
    close = np.linspace(1.0, 1.08, rows)
    return pd.DataFrame({
        "open_time": pd.date_range("2026-07-20", periods=rows, freq="15min", tz="UTC"),
        "open": close - 0.001,
        "high": close + 0.003,
        "low": close - 0.003,
        "close": close,
        "quote_volume": np.full(rows, 100_000.0),
        "volume": np.full(rows, 10_000.0),
        "close_time": pd.date_range("2026-07-20T00:14:59.999Z", periods=rows, freq="15min"),
    })


def record(snapshot: str = "2026-07-25T01:00:00Z") -> dict:
    return {
        "schema_version": "3.3.32",
        "symbol": "TESTUSDT",
        "best_mode": "CONTINUATION_RECLAIM",
        "status": "WAIT_TRIGGER",
        "snapshot_as_of": snapshot,
        "recent_impulse_phase": {
            "available": False,
            "episode_active": False,
            "phase": "NO_RECENT_IMPULSE",
        },
        "continuation_reclaim": {
            "detected": True,
            "blockers": [],
            "micro_lh": 1.0,
            "recent_low": 0.98,
            "prior_low": 0.97,
        },
        "trade_reference": {
            "entry_reference": 1.0,
            "entry_zone": [0.997, 1.003],
            "invalid_below": 0.97,
            "targets": [{"price": 1.05}],
            "trigger_source": "MICRO_LH_RECLAIM",
            "micro_lh": 1.0,
            "complete": True,
        },
    }


class Patch3329Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_plan_identity_does_not_change_with_scan_timestamp(self):
        first = record("2026-07-25T01:00:00Z")
        second = record("2026-07-25T01:15:00Z")
        self.assertEqual(plan_generation_id(first), plan_generation_id(second))
        self.assertEqual(
            attach_plan_generation(first)["episode_id"],
            attach_plan_generation(second)["episode_id"],
        )

    def test_no_recent_impulse_cannot_be_continuation(self):
        df15 = frame()
        df1h = frame()
        result = detect_continuation_reclaim(
            df15, df1h, "ACCUMULATION", "FULL_BULL",
            phase={
                "available": True,
                "episode_active": False,
                "phase": "NO_RECENT_IMPULSE",
            },
        )
        self.assertFalse(result["detected"])
        self.assertIn("CONTINUATION_IMPULSE_EPISODE_REQUIRED", result["blockers"])

    def test_stale_continuation_is_rejected(self):
        result = detect_continuation_reclaim(
            frame(), frame(), "ACCUMULATION", "FULL_BULL",
            phase={
                "available": True,
                "episode_active": True,
                "phase": "ACTIVE_CONTINUATION",
                "recent_peak": 1.2,
                "bars_since_peak": 40,
                "drawdown_from_peak_pct": 6.0,
            },
        )
        self.assertFalse(result["detected"])
        self.assertIn("STALE_CONTINUATION_EPISODE", result["blockers"])

    def test_micro_lh_equality_and_thin_break_are_rejected(self):
        rec = record()
        rec["recent_impulse_phase"] = {
            "available": True, "episode_active": True,
            "phase": "ACTIVE_CONTINUATION",
        }
        equal_frame = pd.DataFrame([{
            "close": 1.0,
            "close_time": pd.Timestamp("2026-07-25T01:04:59.999Z"),
        }])
        thin_frame = equal_frame.copy()
        thin_frame.loc[0, "close"] = 1.001
        accepted_frame = equal_frame.copy()
        accepted_frame.loc[0, "close"] = 1.002
        self.assertFalse(main_trigger_contract(rec, equal_frame)["passed"])
        self.assertFalse(main_trigger_contract(rec, thin_frame)["passed"])
        self.assertTrue(main_trigger_contract(rec, accepted_frame)["passed"])

    def test_lifecycle_suppresses_overlapping_symbol_plan(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "lifecycle.json"
            ready = attach_plan_generation(record())
            ready_at = pd.Timestamp.now(tz="UTC").floor("s").isoformat()
            ready["canonical_signal"] = {"ready_at": ready_at}
            register_ready(ready, path=path)
            same = suppress_new_plan("TESTUSDT", ready["plan_generation_id"], path=path)
            other = suppress_new_plan("TESTUSDT", "PG-other", path=path)
            self.assertFalse(same["suppressed"])
            self.assertTrue(other["suppressed"])
            update_outcome(ready["plan_generation_id"], "STOP_FIRST", path=path)
            after = suppress_new_plan("TESTUSDT", "PG-other", path=path)
            self.assertFalse(after["suppressed"])

    def test_episode_control_registry_is_episode_level(self):
        registry = json.loads(
            (Path(__file__).resolve().parents[1] / "EPISODE_CONTROLS_V3329.json").read_text()
        )
        ids = {item["control_id"] for item in registry["controls"]}
        self.assertIn("PUMP_POS_EDU_20260724T030459Z", ids)
        self.assertIn("PUMP_NEG_EDU_20260723T010342Z", ids)
        self.assertIn("PUMP_POS_BEAMX_20260724T041959Z", ids)
        self.assertIn("CONT_NEG_OPN_20260724T030459Z", ids)

    def test_ordered_trade_replay_distinguishes_target_first(self):
        trades = pd.DataFrame([
            {"agg_id": 1, "time": pd.Timestamp("2026-07-24T03:05:00Z"), "price": 0.0301},
            {"agg_id": 2, "time": pd.Timestamp("2026-07-24T09:20:01Z"), "price": 0.0314},
        ])
        control = {
            "entry_zone": [0.0300097, 0.0301903],
            "invalid_below": 0.0295425,
            "tp1": 0.031304,
        }
        result = classify_ordered_trades(trades, control)
        self.assertEqual(result["outcome"], "TARGET_FIRST")


if __name__ == "__main__":
    unittest.main()
