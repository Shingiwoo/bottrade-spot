from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import pandas as pd

from screener_v33.config import VERSION, EvaluationContext
from screener_v33.engine import analyze_coin, apply_gainer_diagnostic_membership
from screener_v33.pre_pump_structure import (
    PRE_PUMP_MODE,
    PRE_PUMP_WATCH,
    evaluate_pre_pump_structure,
)
from screener_v33.telegram_notifier import notify_scan
from screener_v33.trigger_contracts import main_trigger_contract


def market_frame(periods: int = 260, minutes: int = 15, start: float = 0.0074) -> pd.DataFrame:
    times = pd.date_range("2026-07-20", periods=periods, freq=f"{minutes}min", tz="UTC")
    closes = [start * (1.0 + i * 0.00015) for i in range(periods)]
    rows = []
    previous = closes[0] * 0.999
    for i, close in enumerate(closes):
        open_ = previous
        rows.append({
            "open_time": times[i],
            "close_time": times[i] + pd.to_timedelta(minutes, unit="min") - pd.to_timedelta(1, unit="ms"),
            "open": open_,
            "high": max(open_, close) * 1.001,
            "low": min(open_, close) * 0.999,
            "close": close,
            "volume": 1_000_000.0 + i,
            "quote_volume": 500_000.0 + i * 100.0,
        })
        previous = close
    return pd.DataFrame(rows)


def smc_payload(*, internal_direction: str = "BULLISH", execution_score: int = 5) -> dict:
    setup_bos = {
        "direction": "BULLISH",
        "kind": "BOS",
        "level": 0.00782,
        "event_at": "2026-07-27T17:29:59.999000+00:00",
        "close": 0.008,
    }
    internal_bos = {
        "direction": internal_direction,
        "kind": "BOS" if internal_direction == "BULLISH" else "CHOCH",
        "level": 0.00788,
        "event_at": "2026-07-27T18:29:59.999000+00:00",
        "close": 0.00793,
    }
    return {
        "production_confluence": internal_direction == "BULLISH",
        "structure_score": 3,
        "execution_readiness_score": execution_score,
        "ready_direction_gate": {
            "passed": internal_direction == "BULLISH",
            "conflicts": [] if internal_direction == "BULLISH" else ["LATEST_INTERNAL_BREAK_BEARISH"],
        },
        "setup_structure": {
            "bias": "BULLISH",
            "fresh_bullish_choch_then_bos": True,
            "bullish_bos_after_choch": setup_bos,
            "last_event": setup_bos,
        },
        "internal_execution": {
            "bias": internal_direction,
            "last_event": internal_bos,
        },
        "positives": ["FRESH_SETUP_BULLISH_CHOCH_BOS"],
        "warnings": [],
    }


def snr_payload(*, room_pass: bool = True) -> dict:
    return {
        "available": True,
        "nearest_support": {
            "zone_id": "5m:SUPPORT:ROLE_REVERSAL:1:0.00782",
            "base_price": 0.00782,
            "bottom": 0.00778,
            "top": 0.00784,
            "timeframe": "5m",
        },
        "nearest_resistance": {
            "zone_id": "4h:RESISTANCE:PIVOT:1:0.0082925",
            "bottom": 0.00820993,
            "top": 0.00834718,
            "timeframe": "4h",
        },
        "nearest_resistance_room_pct": 4.055 if room_pass else 1.2,
        "room_gate_pass": room_pass,
        "structural_invalid": 0.00776,
        "by_timeframe": {"5m": {"atr": 0.00005}},
    }


class Patch3332PrePumpTests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_promoted_gainer_membership_does_not_restore_diagnostic_only(self):
        promoted = apply_gainer_diagnostic_membership({
            "diagnostic_promoted": True,
            "diagnostic_only": True,
        })
        self.assertFalse(promoted["diagnostic_only"])
        self.assertTrue(promoted["gainer_diagnostic"])
        self.assertEqual(
            promoted["diagnostic_reason"],
            "GAINER_DIAGNOSTIC_PROMOTED_TO_PRE_PUMP",
        )
        rejected = apply_gainer_diagnostic_membership({
            "diagnostic_promoted": False,
        })
        self.assertTrue(rejected["diagnostic_only"])

    def test_coti_like_structure_promotes_to_wait_trigger(self):
        decision = evaluate_pre_pump_structure(
            current_price=0.00789,
            features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}},
            smc=smc_payload(),
            support_resistance=snr_payload(room_pass=True),
        )
        self.assertTrue(decision["eligible"])
        self.assertEqual(decision["mode"], PRE_PUMP_MODE)
        self.assertEqual(decision["status"], "WAIT_TRIGGER")
        self.assertEqual(decision["trigger_reference"], 0.00788)

    def test_valid_structure_with_tight_room_stays_watch(self):
        decision = evaluate_pre_pump_structure(
            current_price=0.00789,
            features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}},
            smc=smc_payload(),
            support_resistance=snr_payload(room_pass=False),
        )
        self.assertTrue(decision["eligible"])
        self.assertEqual(decision["status"], PRE_PUMP_WATCH)
        self.assertIn("WAIT_RESISTANCE_BREAK_RETEST", decision["blockers"])

    def test_bearish_internal_break_rejects_promotion(self):
        decision = evaluate_pre_pump_structure(
            current_price=0.00789,
            features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}},
            smc=smc_payload(internal_direction="BEARISH"),
            support_resistance=snr_payload(),
        )
        self.assertFalse(decision["eligible"])
        self.assertIn("LATEST_INTERNAL_BREAK_BEARISH", decision["blockers"])

    def test_post_pump_retrace_rejects_promotion(self):
        decision = evaluate_pre_pump_structure(
            current_price=0.01132,
            features={"recent_impulse_phase": {"phase": "POST_PUMP_RETRACE"}},
            smc=smc_payload(),
            support_resistance=snr_payload(),
        )
        self.assertFalse(decision["eligible"])
        self.assertIn("POST_PUMP_RETRACE_REQUIRES_REARM", decision["blockers"])

    def test_main_trigger_contract_requires_closed_reclaim_and_volume(self):
        frame = market_frame(periods=40, minutes=5, start=0.00770)
        frame.loc[frame.index[-1], "open"] = 0.00786
        frame.loc[frame.index[-1], "close"] = 0.00794
        frame.loc[frame.index[-1], "high"] = 0.00795
        frame.loc[frame.index[-1], "low"] = 0.00785
        frame.loc[frame.index[-1], "quote_volume"] = 2_000_000.0
        record = {
            "schema_version": VERSION,
            "best_mode": PRE_PUMP_MODE,
            "pre_pump_structure": {
                "eligible": True,
                "trigger_reference": 0.00788,
                "internal_event": {"direction": "BULLISH", "kind": "BOS"},
            },
            "trade_reference": {"entry_reference": 0.00789},
        }
        result = main_trigger_contract(record, frame)
        self.assertTrue(result["passed"], result)
        self.assertEqual(result["reason"], "PRE_PUMP_CLOSED_TRIGGER_CONFIRMED")

    @patch("screener_v33.engine.calc_stochrsi")
    @patch("screener_v33.engine.evaluate_pre_pump_structure")
    @patch("screener_v33.engine.structural_trade_reference")
    @patch("screener_v33.engine.extract_support_resistance")
    @patch("screener_v33.engine.extract_smc_confluence")
    @patch("screener_v33.engine.check_initial_impulse")
    @patch("screener_v33.engine.check_continuation_reclaim")
    @patch("screener_v33.engine.check_vol_anomaly")
    @patch("screener_v33.engine.check_breakout")
    @patch("screener_v33.engine.check_pullback")
    def test_analyze_coin_promotes_diagnostic_into_main_candidate(
        self,
        pullback: Mock,
        breakout: Mock,
        vol: Mock,
        continuation: Mock,
        initial: Mock,
        smc: Mock,
        snr: Mock,
        plan: Mock,
        pre_pump_decision: Mock,
        stoch: Mock,
    ):
        def fake_stoch(close):
            values = pd.Series([20.0] * len(close), index=close.index)
            return values, values

        stoch.side_effect = fake_stoch
        rejected = {"eligible": False, "score": 0.0, "status": "REJECT", "blockers": ["LEGACY_BLOCK"]}
        for mocked in (pullback, breakout, vol, continuation, initial):
            mocked.return_value = rejected
        smc.return_value = smc_payload()
        snr.return_value = snr_payload()
        pre_pump_decision.return_value = {
            "eligible": True,
            "mode": PRE_PUMP_MODE,
            "status": "WAIT_TRIGGER",
            "trigger_reference": 0.00788,
            "execution_readiness_score": 5,
            "blockers": [],
        }
        plan.return_value = {
            "entry_reference": 0.00789,
            "entry_zone": [0.00785, 0.00794],
            "invalid_below": 0.00740,
            "targets": [
                {"price": 0.00820993, "source": "SNR_NEAREST_RESISTANCE"},
                {"price": 0.00855, "source": "STRUCTURAL"},
                {"price": 0.00890, "source": "STRUCTURAL"},
            ],
            "risk_pct": 1.65,
            "risk_cap_pct": 4.0,
            "tp1_pct": 4.055,
            "tp1_cap_pct": 15.0,
            "rr": 2.45,
            "complete": True,
            "plan_blockers": [],
        }
        frames = {
            "1d": market_frame(260, 1440),
            "4h": market_frame(260, 240),
            "1h": market_frame(260, 60),
            "15m": market_frame(160, 15),
            "5m": market_frame(160, 5),
        }
        client = Mock()
        client.get_klines.side_effect = lambda symbol, interval, limit, as_of: frames[interval].tail(limit).copy()
        context = EvaluationContext(as_of=pd.Timestamp("2026-07-27T18:54:59Z"), historical=False)
        result = analyze_coin(
            client,
            "COTIUSDT",
            {
                "symbol": "COTIUSDT",
                "lastPrice": "0.00789",
                "quoteVolume": "12000000",
                "priceChangePercent": "4.8",
            },
            context,
            admission={
                "source": "GAINER_DIAGNOSTIC_ADMISSION",
                "diagnostic_requested": True,
                "volume_threshold_usdt": 250000.0,
            },
            diagnostic=True,
        )
        self.assertIsNotNone(result)
        assert result is not None
        self.assertFalse(result["diagnostic_only"], result)
        self.assertTrue(result["diagnostic_promoted"])
        self.assertEqual(result["best_mode"], PRE_PUMP_MODE)
        self.assertEqual(result["status"], "WAIT_TRIGGER", result)
        self.assertTrue(result["sendable"])

    @patch("screener_v33.telegram_notifier.requests.post")
    def test_shadow_dedup_ignores_plan_generation_and_store_is_auditable(self, post: Mock):
        response = Mock()
        response.raise_for_status.return_value = None
        response.json.return_value = {"ok": True}
        post.return_value = response
        base = {
            "symbol": "COTIUSDT",
            "best_mode": PRE_PUMP_MODE,
            "status": "WAIT_TRIGGER",
            "score": 90,
            "recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"},
            "pre_pump_structure": {"status": "WAIT_TRIGGER", "trigger_reference": 0.00788},
            "support_resistance": {
                "nearest_resistance": {"zone_id": "4h:R"},
                "nearest_resistance_room_pct": 4.05,
                "room_gate_pass": True,
            },
            "smc_confluence": {
                "production_confluence": True,
                "structure_score": 3,
                "execution_readiness_score": 5,
                "positives": ["FRESH_SETUP_BULLISH_CHOCH_BOS"],
                "warnings": [],
                "internal_execution": {"last_event": {"direction": "BULLISH", "kind": "BOS", "level": 0.00788}},
                "setup_structure": {"last_event": {"direction": "BULLISH", "kind": "BOS", "level": 0.00782}},
                "dealing_range": {"zone": "DISCOUNT"},
                "liquidity": {"sweep": None},
            },
        }
        with tempfile.TemporaryDirectory() as tmp, patch.dict(
            os.environ,
            {
                "TELEGRAM_BOT_TOKEN": "123:abc",
                "TELEGRAM_CHAT_ID": "-1001",
                "SCREENER_TELEGRAM_ENABLED": "1",
                "SCREENER_TELEGRAM_NOTIFY_READY": "0",
                "SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW": "1",
                "SCREENER_TELEGRAM_NOTIFY_DURING_SHADOW": "1",
                "SCREENER_TELEGRAM_DELIVERY_STORE": str(Path(tmp) / "delivery.json"),
                "SCREENER_ENV_FILE": str(Path(tmp) / "none.env"),
            },
            clear=False,
        ):
            first = notify_scan([dict(base, plan_generation_id="PG-1")], [], historical=False, shadow_mode=True)
            second = notify_scan([dict(base, plan_generation_id="PG-2")], [], historical=False, shadow_mode=True)
            state = json.loads((Path(tmp) / "delivery.json").read_text())
        self.assertEqual(first["delivered"], 1)
        self.assertEqual(second["deduplicated"], 1)
        self.assertEqual(post.call_count, 1)
        self.assertEqual(state["schema_version"], "1.2.0")
        record = next(iter(state["delivered"].values()))
        self.assertIn("delivered_at", record)
        self.assertEqual(record["material_state"]["pre_pump_trigger_reference"], 0.00788)


if __name__ == "__main__":
    unittest.main()
