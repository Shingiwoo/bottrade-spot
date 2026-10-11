import sys
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coin_screener_v3_3 as cli
from screener_v33.config import EvaluationContext, VERSION
from screener_v33.engine import analyze_pump_watch, run_full_scan
from screener_v33.indicators import build_pump_trade_plan, detect_fast_reload


def mira_closed_1h_frame() -> pd.DataFrame:
    rows = [
        (1784581200000,.0407,.0407,.0405,.0405,181.8019),
        (1784584800000,.0405,.0405,.0402,.0402,2097.62761),
        (1784588400000,.0402,.0404,.0402,.0402,5893.86788),
        (1784592000000,.0402,.0405,.0402,.0405,1694.0164),
        (1784595600000,.0405,.0409,.0404,.0404,7729.8803),
        (1784599200000,.0405,.0411,.0405,.0410,4376.90659),
        (1784602800000,.0411,.0420,.0409,.0418,54401.16014),
        (1784606400000,.0418,.0421,.0415,.0418,33144.31651),
        (1784610000000,.0420,.0431,.0420,.0426,166354.30663),
        (1784613600000,.0426,.0435,.0422,.0433,69885.76764),
        (1784617200000,.0433,.0434,.0422,.0430,101237.8434),
        (1784620800000,.0430,.0450,.0424,.0434,416007.82623),
        (1784624400000,.0434,.0434,.0416,.0417,112292.98616),
        (1784628000000,.0418,.0419,.0415,.0417,28927.79393),
        (1784631600000,.0417,.0419,.0415,.0415,37804.03092),
        (1784635200000,.0416,.0422,.0414,.0420,40126.91974),
        (1784638800000,.0419,.0421,.0417,.0420,8847.9728),
        (1784642400000,.0420,.0421,.0413,.0415,38611.89351),
        (1784646000000,.0415,.0420,.0415,.0420,11738.28636),
        (1784649600000,.0419,.0420,.0416,.0419,15552.74504),
        (1784653200000,.0419,.0420,.0416,.0419,19813.74149),
        (1784656800000,.0419,.0420,.0418,.0419,5997.20688),
        (1784660400000,.0419,.0419,.0418,.0419,1766.96038),
        (1784664000000,.0419,.0419,.0416,.0416,5698.11659),
        (1784667600000,.0416,.0418,.0415,.0416,16138.4521),
    ]
    frame = pd.DataFrame(
        rows,
        columns=["open_time", "open", "high", "low", "close", "quote_volume"],
    )
    frame["open_time"] = pd.to_datetime(frame["open_time"], unit="ms", utc=True)
    one_hour_minus_one_ms_ns = 3_599_999_000_000
    open_ns = frame["open_time"].astype("int64").to_numpy()
    frame["close_time"] = pd.to_datetime(
        open_ns + one_hour_minus_one_ms_ns,
        utc=True,
    )
    frame["volume"] = frame["quote_volume"] / frame["close"]
    frame["trades"] = 100
    frame["taker_buy_base"] = frame["volume"] * 0.5
    frame["taker_buy_quote"] = frame["quote_volume"] * 0.5
    frame["ignore"] = 0
    return frame


def generic_frame(n: int, freq: str, start: str, price: float = 0.04) -> pd.DataFrame:
    times = pd.date_range(start, periods=n, freq=freq, tz="UTC")
    wave = np.sin(np.arange(n) / 5.0) * price * 0.002
    close = price + wave
    frame = pd.DataFrame({
        "open_time": times,
        "open": close,
        "high": close * 1.002,
        "low": close * 0.998,
        "close": close,
        "volume": np.full(n, 100_000.0),
        "quote_volume": np.full(n, 4_000.0),
        "trades": np.full(n, 100),
        "taker_buy_base": np.full(n, 50_000.0),
        "taker_buy_quote": np.full(n, 2_000.0),
        "ignore": np.zeros(n),
    })
    # pandas 3 may produce DatetimeIndex with microsecond storage. Convert
    # explicitly to nanoseconds before adding the nanosecond candle offset;
    # otherwise the close stamp incorrectly lands in year 1970.
    offset_ns = pd.tseries.frequencies.to_offset(freq).nanos
    open_time_ns = times.as_unit("ns").asi8
    frame["close_time"] = pd.to_datetime(
        open_time_ns + offset_ns - 1_000_000,
        unit="ns", utc=True,
    )
    return frame


class Patch336Tests(unittest.TestCase):
    def test_version(self):
        self.assertEqual(VERSION, "3.3.35")

    def test_mira_pre_pump_closed_1h_is_fast_reload(self):
        result = detect_fast_reload(mira_closed_1h_frame())
        self.assertTrue(result["detected"], result)
        self.assertEqual(result["blockers"], [])
        self.assertGreaterEqual(result["room_to_high_pct"], 4.0)
        self.assertGreaterEqual(result["volume_acceleration"], 1.25)

    def test_mira_watch_plan_is_before_trigger_and_not_chase(self):
        frame = mira_closed_1h_frame()
        plan = build_pump_trade_plan(
            frame,
            current=float(frame["close"].iloc[-1]),
            recent_high=0.045,
        )
        self.assertEqual(plan["status"], "WAIT_TRIGGER")
        self.assertTrue(plan["anti_chase_pass"])
        self.assertTrue(plan["complete"])
        self.assertGreaterEqual(plan["tp1_pct"], 4.0)
        self.assertGreaterEqual(plan["rr"], 2.0)

    def test_fast_reload_survives_lagging_4h_flow_as_wait_trigger(self):
        history = generic_frame(135, "1h", "2026-07-15T06:00:00Z")
        one_hour = pd.concat([history, mira_closed_1h_frame()], ignore_index=True)
        frames = {
            "1w": generic_frame(52, "7D", "2025-07-21T00:00:00Z"),
            "1d": generic_frame(120, "1D", "2026-03-24T00:00:00Z"),
            "4h": generic_frame(260, "4h", "2026-06-09T12:00:00Z"),
            "1h": one_hour,
        }
        fake = Mock()
        fake.get_klines.side_effect = lambda symbol, interval, limit, as_of: frames[interval].tail(limit)
        context = EvaluationContext(
            as_of=pd.Timestamp("2026-07-21T22:47:40Z"),
            historical=True,
        )
        ticker = {
            "symbol": "MIRAUSDT",
            "lastPrice": "0.0416",
            "priceChangePercent": "3.0",
            "quoteVolume": "1200000",
        }
        with (
            patch("screener_v33.engine.point_in_time_52w_low", return_value={
                "effective_52w_low": 0.0384,
                "prior_closed_weekly_low": 0.0397,
                "current_week_low": 0.0384,
                "new_52w_low": True,
                "distance_pct": 8.333,
                "provenance": "TEST",
            }),
            patch("screener_v33.engine.detect_hhll", return_value={
                "structure": "CHOPPY", "score_bonus": 0,
                "hh": False, "hl": False, "lh": False, "ll": False,
            }),
            patch("screener_v33.engine.analyze_volume", return_value={
                "vol_ratio": 0.5, "vol_trend": "INCREASING",
                "vol_now": 1.0, "vol_avg": 2.0, "vol_spike": False,
                "consecutive_spikes": 0, "vol_confirmed": False,
            }),
            patch("screener_v33.engine.calc_ema_stack", return_value={
                "e13": 0.0418, "e50": 0.0425, "alignment": "MIXED",
            }),
            patch("screener_v33.engine.detect_range_compression", return_value=(False, 0.95)),
            patch("screener_v33.engine.calc_cvd", return_value={
                "cvd_signal": "BEARISH_DIVERGENCE",
            }),
            patch("screener_v33.engine.calc_bbw", return_value={
                "bbw_signal": "EXPANDING",
            }),
            patch("screener_v33.engine.calc_obv", return_value={
                "obv_signal": "DISTRIBUTION_PROXY",
            }),
        ):
            result = analyze_pump_watch(fake, "MIRAUSDT", ticker, context)

        self.assertIsNotNone(result)
        self.assertEqual(result["watch_lane"], "FAST_RELOAD")
        self.assertEqual(result["status"], "WAIT_TRIGGER")
        self.assertTrue(result["sendable"])
        self.assertIn("FLOW_DOUBLE_DISTRIBUTION_LAGGING_4H", result["warning_flags"])
        self.assertIn("entry_zone", result)
        self.assertIn("invalid_below", result)
        self.assertTrue(result["targets"])

    def test_max_symbols_does_not_truncate_pump_lane(self):
        tickers = [
            {
                "symbol": f"T{i}USDT", "lastPrice": "1", "highPrice": "1.1",
                "lowPrice": "0.9", "quoteVolume": "100000", "priceChangePercent": "2",
            }
            for i in range(3)
        ]
        fake = Mock()
        fake.get_all_tickers.return_value = tickers
        context = EvaluationContext.live()
        with (
            patch(
                "screener_v33.engine.load_symbol_snapshot",
                return_value=Mock(),
            ),
            patch(
                "screener_v33.engine.analyze_pump_watch"
            ) as analyze,
        ):
            analyze.side_effect = lambda client, symbol, ticker, ctx, snapshot=None: {
                "symbol": symbol, "core_score": 6, "sendable": True,
            }
            _, pump = run_full_scan(
                fake, context, run_main=False, run_pump=True,
                max_symbols=1, max_pump_symbols=None,
                max_workers=1,
            )
        self.assertEqual(len(pump), 3)
        self.assertEqual(analyze.call_count, 3)

    def test_explicit_max_pump_symbols_is_honored(self):
        tickers = [
            {
                "symbol": f"T{i}USDT", "lastPrice": "1", "highPrice": "1.1",
                "lowPrice": "0.9", "quoteVolume": str(100000 + i),
                "priceChangePercent": "2",
            }
            for i in range(3)
        ]
        fake = Mock()
        fake.get_all_tickers.return_value = tickers
        context = EvaluationContext.live()
        with (
            patch(
                "screener_v33.engine.load_symbol_snapshot",
                return_value=Mock(),
            ),
            patch(
                "screener_v33.engine.analyze_pump_watch"
            ) as analyze,
        ):
            analyze.side_effect = lambda client, symbol, ticker, ctx, snapshot=None: {
                "symbol": symbol, "core_score": 6, "sendable": True,
            }
            _, pump = run_full_scan(
                fake, context, run_main=False, run_pump=True,
                max_symbols=1, max_pump_symbols=1,
                max_workers=1,
            )
        self.assertEqual(len(pump), 1)
        self.assertEqual(analyze.call_count, 1)

    def test_cli_exposes_independent_pump_cap(self):
        with patch.object(sys, "argv", [
            "coin_screener_v3_3.py", "--max-symbols", "200",
            "--max-pump-symbols", "300",
        ]):
            args = cli.parse_args()
        self.assertEqual(args.max_symbols, 200)
        self.assertEqual(args.max_pump_symbols, 300)


if __name__ == "__main__":
    unittest.main()
