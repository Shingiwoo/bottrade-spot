import sys
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33.config import VERSION
from screener_v33.indicators import (
    detect_initial_impulse_15m,
    recent_impulse_phase,
)
from screener_v33.signals import revalidate_candidate
from screener_v33.trigger_contracts import (
    main_trigger_contract,
)


def frame(
    closes,
    *,
    start="2026-07-23T00:00:00Z",
    interval_minutes=15,
    volumes=None,
):
    rows = []
    base = pd.Timestamp(start)
    volumes = volumes or [100.0] * len(closes)
    for index, close in enumerate(closes):
        open_time = base + pd.to_timedelta(
            index * interval_minutes,
            unit="min",
        )
        open_price = close * 0.995
        rows.append({
            "open_time": open_time,
            "close_time": (
                open_time
                + pd.to_timedelta(interval_minutes, unit="min")
                - pd.to_timedelta(1, unit="ms")
            ),
            "open": open_price,
            "high": close * 1.003,
            "low": close * 0.997,
            "close": close,
            "volume": volumes[index],
            "quote_volume": volumes[index],
            "trades": 100,
            "taker_buy_base": volumes[index] * 0.6,
            "taker_buy_quote": volumes[index] * 0.6,
            "ignore": 0,
        })
    return pd.DataFrame(rows)


def pullback_record(confirmed=False):
    return {
        "schema_version": "3.3.21",
        "symbol": "ZKCUSDT",
        "status": "WAIT_TRIGGER",
        "best_mode": "PULLBACK",
        "change_24h": 4.0,
        "pullback_trigger": {
            "confirmed": confirmed,
            "curl_up": confirmed,
            "close_above_ema13": confirmed,
        },
        "trade_reference": {
            "entry_reference": 0.0439,
            "entry_zone": [0.0437683, 0.0440317],
            "invalid_below": 0.0424855,
            "targets": [
                {"price": 0.0472, "source": "STRUCTURE"},
                {"price": 0.0519, "source": "STRUCTURE"},
                {"price": 0.0558, "source": "STRUCTURE"},
            ],
        },
    }


class Patch3321Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_zkc_pullback_cannot_ready_without_trigger_owner(self):
        short_frame = frame([0.0438, 0.0439])
        result = revalidate_candidate(
            pullback_record(confirmed=False),
            {
                "lastPrice": "0.0439",
                "bidPrice": "0.0438",
                "askPrice": "0.0439",
            },
            short_frame,
            pd.Timestamp("2026-07-23T14:42:31Z"),
            "MAIN",
            trigger_interval="5m",
            phase_frame=short_frame,
        )
        self.assertEqual(result["status"], "WAIT_TRIGGER")
        self.assertFalse(
            result["revalidation"]["checks"][
                "strategy_trigger_contract"
            ]
        )

    def test_zkc_post_pump_retrace_is_hard_blocked(self):
        closes = (
            [0.0430] * 20
            + [0.0440, 0.0475, 0.0558]
            + [0.0500, 0.0470, 0.0440, 0.0439]
        )
        phase_frame = frame(closes)
        result = revalidate_candidate(
            pullback_record(confirmed=True),
            {
                "lastPrice": "0.0439",
                "bidPrice": "0.0438",
                "askPrice": "0.0439",
            },
            frame([0.0438, 0.0439]),
            pd.Timestamp("2026-07-23T14:42:31Z"),
            "MAIN",
            trigger_interval="5m",
            phase_frame=phase_frame,
        )
        self.assertEqual(result["status"], "POST_PUMP_RETRACE")
        phase = result["revalidation"]["recent_impulse_phase"]
        self.assertGreater(
            phase["drawdown_from_peak_pct"],
            12.0,
        )

    def test_live_before_pump_is_unproven(self):
        record = pullback_record(confirmed=True)
        # Legacy-short phase frame avoids post-pump classification.
        result = revalidate_candidate(
            record,
            {
                "lastPrice": "0.0439",
                "bidPrice": "0.0438",
                "askPrice": "0.0439",
            },
            frame([0.0438, 0.0439]),
            pd.Timestamp("2026-07-23T14:42:31Z"),
            "MAIN",
            trigger_interval="5m",
            phase_frame=frame([0.0438, 0.0439]),
        )
        self.assertEqual(result["status"], "READY_SIGNAL")
        signal = result["canonical_signal"]
        self.assertIsNone(signal["before_pump_complete"])
        self.assertEqual(
            signal["before_pump_proof_status"],
            "UNPROVEN_LIVE",
        )

    def test_zama_active_continuation_is_not_post_pump(self):
        closes = (
            [0.0485, 0.0490, 0.0495, 0.0500, 0.0505, 0.0510]
            + [0.0515, 0.0520, 0.0530, 0.0540, 0.0548]
            + [0.0540, 0.0536, 0.0532, 0.0528]
        )
        phase = recent_impulse_phase(frame(closes))
        self.assertEqual(phase["phase"], "ACTIVE_CONTINUATION")
        self.assertLess(
            phase["drawdown_from_peak_pct"],
            12.0,
        )

    def test_zama_continuation_contract_requires_micro_lh(self):
        record = {
            "schema_version": "3.3.21",
            "best_mode": "CONTINUATION_RECLAIM",
            "continuation_reclaim": {
                "detected": True,
                "blockers": [],
                "micro_lh": 0.0532,
            },
        }
        failed = main_trigger_contract(
            record,
            frame([0.0528], interval_minutes=5),
        )
        passed = main_trigger_contract(
            record,
            frame([0.0533], interval_minutes=5),
        )
        self.assertFalse(failed["passed"])
        self.assertTrue(passed["passed"])

    def test_initial_impulse_lane_detects_closed_breakout(self):
        closes = [1.0] * 30 + [1.01, 1.015, 1.02, 1.025, 1.07]
        volumes = [100.0] * 34 + [300.0]
        result = detect_initial_impulse_15m(
            frame(closes, volumes=volumes),
            htf_structure="ACCUMULATION",
            htf_alignment="BULL_PARTIAL",
        )
        self.assertTrue(result["detected"])
        self.assertIn(result["status"], {"WAIT_TRIGGER", "WAIT_RETEST"})
        self.assertGreaterEqual(result["impulse_pct"], 6.0)

    def test_initial_impulse_rejects_post_pump_retrace(self):
        closes = [1.0] * 24 + [1.08, 1.12, 1.15, 1.0, 0.98]
        volumes = [100.0] * 24 + [300.0, 300.0, 300.0, 100.0, 100.0]
        result = detect_initial_impulse_15m(
            frame(closes, volumes=volumes),
            htf_structure="ACCUMULATION",
            htf_alignment="BULL_PARTIAL",
        )
        self.assertFalse(result["detected"])
        self.assertIn(
            "INITIAL_POST_PUMP_RETRACE",
            result["blockers"],
        )


if __name__ == "__main__":
    unittest.main()
