import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import coin_screener_v3_3 as cli
from screener_v33.engine import point_in_time_52w_low, pump_universe_eligible
from screener_v33.indicators import resolve_watch_plan
from screener_v33.strategies import check_vol_anomaly

def future_frame(rows):
    base = pd.Timestamp("2026-07-17T00:00:00Z")
    return pd.DataFrame([{"low": low, "high": high, "close_time": base + pd.to_timedelta(int(i) + 1, unit="h")} for i,(low,high) in enumerate(rows)])

class Patch332Tests(unittest.TestCase):
    def test_pump_gate_rejects_late_pump(self):
        self.assertFalse(pump_universe_eligible(60.06, 1_000_000))
        self.assertTrue(pump_universe_eligible(-8.88, 1_000_000))
    def test_point_in_time_low_includes_current_week(self):
        weekly = pd.DataFrame({"low": [0.0800,0.0767], "high": [0.11,0.10]})
        times = pd.date_range("2026-07-13T00:00:00Z", periods=96, freq="1h")
        hourly = pd.DataFrame({"open_time": times, "low": np.linspace(0.0760,0.0734,len(times)), "close": np.linspace(0.0758,0.0739,len(times))})
        r=point_in_time_52w_low(weekly,hourly,pd.Timestamp("2026-07-16T23:59:59Z"))
        self.assertTrue(r["new_52w_low"])
        self.assertAlmostEqual(r["effective_52w_low"],0.0734,places=8)
        self.assertGreaterEqual(r["distance_pct"],0.0)
    def test_watch_plan_no_fill(self):
        self.assertEqual(resolve_watch_plan(future_frame([(95,104),(96,104.9)]),105,99.75,136.5)["outcome"],"INVALID_BEFORE_FILL")
    def test_watch_plan_stop_after_fill(self):
        self.assertEqual(resolve_watch_plan(future_frame([(101,106),(98,108)]),105,99.75,136.5)["outcome"],"STOP_FIRST")
    def test_watch_plan_target_after_fill(self):
        self.assertEqual(resolve_watch_plan(future_frame([(101,106),(104,137)]),105,99.75,136.5)["outcome"],"TARGET_FIRST")
    def test_watch_plan_same_candle_ambiguous(self):
        self.assertEqual(resolve_watch_plan(future_frame([(98,140)]),105,99.75,136.5)["outcome"],"AMBIGUOUS_ENTRY_INVALID_SAME_CANDLE")
    def test_vol_anomaly_rejects_distribution(self):
        features={"rsi_1d":55.0,"rsi_4h":60.0,"volume_4h":{"vol_ratio":3.0,"vol_confirmed":True,"consecutive_spikes":2},"quote_volume":5_000_000,"hhll_4h":{"structure":"DISTRIBUTION"},"cvd":{"cvd_signal":"NEUTRAL"},"obv":{"divergence":None,"accumulation":False,"obv_trend":"NEUTRAL","obv_signal":"NEUTRAL"}}
        r=check_vol_anomaly(features)
        self.assertFalse(r["eligible"])
        self.assertIn("HTF_STRUCTURE_BEARISH",r["blockers"])
    def test_pump_only_suppresses_main_message(self):
        with tempfile.TemporaryDirectory() as tmp:
            argv=["coin_screener_v3_3.py","--symbol","ERAUSDT","--as-of","2026-07-16T23:59:59Z","--pump-only","--output-dir",tmp]
            out=io.StringIO()
            with patch.object(sys,"argv",argv), patch.object(cli,"BinancePublicClient",return_value=object()), patch.object(cli,"scan_one_symbol",return_value=([],[])), contextlib.redirect_stdout(out):
                self.assertEqual(cli.main(),0)
            self.assertNotIn("Jalur 1-3",out.getvalue())

if __name__ == "__main__": unittest.main()
