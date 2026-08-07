from __future__ import annotations

import unittest

import pandas as pd

from screener_v33.config import VERSION
from screener_v33.plan_lifecycle import (
    attach_plan_generation,
    continuation_rearm_decision,
    plan_generation_id,
)
from scripts.replay_missed_movers_v3328 import (
    infer_screenshot_timestamp,
    ranking_parity_evidence,
)
from scripts.shadow_acceptance_v3328 import summarize


def continuation_record(
    *,
    snapshot: str,
    entry: float,
    invalid: float,
    episode: str = "episode-1",
    status: str = "WAIT_TRIGGER",
) -> dict:
    return {
        "schema_version": "3.3.32",
        "symbol": "ZAMAUSDT",
        "best_mode": "CONTINUATION_RECLAIM",
        "status": status,
        "snapshot_as_of": snapshot,
        "recent_impulse_phase": {
            "available": True,
            "episode_active": True,
            "episode_id": episode,
            "phase": "ACTIVE_CONTINUATION",
            "post_pump_retrace": False,
        },
        "continuation_reclaim": {
            "hold_count": 6,
            "ema13_rising": True,
            "higher_low": True,
            "micro_lh": entry,
        },
        "trade_reference": {
            "entry_reference": entry,
            "entry_zone": [entry * 0.997, entry * 1.003],
            "invalid_below": invalid,
            "targets": [{"price": entry * 1.05}],
            "trigger_source": "MICRO_LH_RECLAIM",
            "micro_lh": entry,
            "complete": True,
        },
    }


def minute_frame(
    *,
    start: pd.Timestamp,
    minutes: int,
    reference_price: float,
    ramp_start: int,
    ramp_step: float,
) -> pd.DataFrame:
    rows = []
    for index in range(minutes):
        open_time = start + pd.to_timedelta(index, unit="min")
        price = reference_price
        if index >= ramp_start:
            price += (index - ramp_start) * ramp_step
        rows.append({
            "open_time": open_time,
            "open": price,
            "high": price,
            "low": price,
            "close": price,
            "volume": 1.0,
            "close_time": open_time + pd.to_timedelta(1, unit="min") - pd.to_timedelta(1, unit="ms"),
            "quote_volume": price,
            "trades": 1,
            "taker_buy_base": 1.0,
            "taker_buy_quote": price,
            "ignore": 0,
        })
    return pd.DataFrame(rows)


class Patch3328Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_plan_generation_is_deterministic_and_immutable(self):
        record = continuation_record(
            snapshot="2026-07-23T07:14:59.999Z",
            entry=0.0509,
            invalid=0.04958,
        )
        first = plan_generation_id(record)
        second = plan_generation_id(record)
        self.assertEqual(first, second)
        changed = dict(record)
        changed["snapshot_as_of"] = "2026-07-23T07:29:59.999Z"
        self.assertEqual(first, plan_generation_id(changed))

    def test_continuation_rearm_creates_new_generation_after_invalid_before_fill(self):
        previous = attach_plan_generation(continuation_record(
            snapshot="2026-07-23T07:14:59.999Z",
            entry=0.0509,
            invalid=0.04958,
        ))
        previous["historical_replay"] = {
            "status": "INVALID_BEFORE_READY",
            "invalidated_at": "2026-07-23T07:19:59.999Z",
            "ready_signal_produced": False,
        }
        current = continuation_record(
            snapshot="2026-07-23T07:44:59.999Z",
            entry=0.0513,
            invalid=0.0501,
        )
        decision = continuation_rearm_decision(previous, current)
        self.assertTrue(decision["passed"], decision)
        rearmed = attach_plan_generation(
            current,
            generation_number=2,
            parent_generation_id=previous["plan_generation_id"],
            rearmed_after_invalid_before_fill=True,
            rearm_evidence=decision,
        )
        self.assertEqual(rearmed["plan_generation_number"], 2)
        self.assertEqual(
            rearmed["parent_plan_generation_id"],
            previous["plan_generation_id"],
        )
        self.assertNotEqual(
            rearmed["plan_generation_id"],
            previous["plan_generation_id"],
        )

    def test_continuation_rearm_never_resurrects_filled_or_stop_first_plan(self):
        previous = attach_plan_generation(continuation_record(
            snapshot="2026-07-23T07:14:59.999Z",
            entry=0.0509,
            invalid=0.04958,
        ))
        previous["historical_replay"] = {
            "status": "STOP_FIRST",
            "invalidated_at": "2026-07-23T07:19:59.999Z",
            "ready_signal_produced": True,
        }
        current = continuation_record(
            snapshot="2026-07-23T07:44:59.999Z",
            entry=0.0513,
            invalid=0.0501,
        )
        decision = continuation_rearm_decision(previous, current)
        self.assertFalse(decision["passed"])
        self.assertIn("PREVIOUS_PLAN_NOT_INVALID_BEFORE_READY", decision["reasons"])
        self.assertIn("PREVIOUS_PLAN_ALREADY_READY_OR_FILLED", decision["reasons"])

    def test_ranking_reconstruction_uses_minute_aligned_rolling_open(self):
        screenshot_at = pd.Timestamp("2026-07-24T03:34:59.999Z")
        start = screenshot_at.floor("1min") - pd.to_timedelta(24, unit="h")
        frame = minute_frame(
            start=start,
            minutes=24 * 60 + 1,
            reference_price=100.0,
            ramp_start=24 * 60 - 1,
            ramp_step=10.0,
        )
        parity = ranking_parity_evidence(
            frame,
            screenshot_at=screenshot_at,
            screenshot_change_pct=10.0,
        )
        self.assertTrue(parity["passed"], parity)
        self.assertEqual(
            parity["reference_open_at"],
            screenshot_at.floor("1min").__sub__(pd.to_timedelta(24, unit="h")).isoformat(),
        )

    def test_common_timestamp_inference_uses_cross_sectional_minimum_error(self):
        stated = pd.Timestamp("2026-07-24T03:03:00Z")
        start = stated.floor("1min") - pd.to_timedelta(24, unit="h")
        # At +30 minutes the closes are 110 and 220, exactly +10%.
        frames = {
            "AUSDT": minute_frame(
                start=start,
                minutes=24 * 60 + 181,
                reference_price=100.0,
                ramp_start=24 * 60,
                ramp_step=10.0 / 30.0,
            ),
            "BUSDT": minute_frame(
                start=start,
                minutes=24 * 60 + 181,
                reference_price=200.0,
                ramp_start=24 * 60,
                ramp_step=20.0 / 30.0,
            ),
        }
        inferred = infer_screenshot_timestamp(
            frames,
            stated_at=stated,
            screenshot_changes={"AUSDT": 10.0, "BUSDT": 10.0},
        )
        self.assertTrue(inferred["available"])
        self.assertLessEqual(abs(inferred["selected_offset_minutes"] - 30), 1)

    def test_shadow_summary_exposes_mode_conversion_and_positive_controls(self):
        runs = [{
            "started_at": "2026-07-24T00:00:00Z",
            "completed_at": "2026-07-24T00:03:00Z",
            "main_sendable": [{"best_mode": "CONTINUATION_RECLAIM"}],
            "main_risk": [],
            "main_blocked": [],
            "pump_sendable": [],
            "pump_risk": [],
            "ready": [{"best_mode": "CONTINUATION_RECLAIM"}],
            "candidate_funnel": {
                "by_mode": {"CONTINUATION_RECLAIM": 1},
                "by_status": {"WAIT_TRIGGER": 1},
            },
        }]
        states = {
            "ZAMA::PG-1": {
                "symbol": "ZAMAUSDT",
                "mode": "CONTINUATION_RECLAIM",
                "plan_generation_id": "PG-1",
                "plan": {"ready_at": "2026-07-24T00:01:00Z"},
                "outcome": {
                    "outcome": "TARGET_FIRST",
                    "event_time": "2026-07-24T01:00:00Z",
                },
            }
        }
        summary = summarize(runs, states)
        self.assertEqual(
            summary["candidate_to_ready_conversion"]["CONTINUATION_RECLAIM"]["conversion_pct"],
            100.0,
        )
        self.assertEqual(
            summary["positive_mode_controls"]["CONTINUATION_RECLAIM"][0]["symbol"],
            "ZAMAUSDT",
        )


if __name__ == "__main__":
    unittest.main()
