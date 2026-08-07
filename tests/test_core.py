import sys
from pathlib import Path
import unittest
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from screener_v33 import config as cfg
from screener_v33 import client as client_mod
from screener_v33 import indicators as s

def make_frame(n=260, start='2026-01-01T00:00:00Z', freq='1h'):
    times = pd.date_range(start, periods=n, freq=freq, tz='UTC')
    base = np.linspace(100, 150, n) + np.sin(np.arange(n)/5)
    close = base
    open_ = close - 0.2
    high = close + 1
    low = close - 1
    volume = np.linspace(1000, 2000, n)
    quote = volume * close
    return pd.DataFrame({
        'open_time': times,
        'open': open_, 'high': high, 'low': low, 'close': close,
        'volume': volume,
        'close_time': times + pd.to_timedelta(1, unit='h') - pd.to_timedelta(1, unit='ms'),
        'quote_volume': quote,
        'trades': 100,
        'taker_buy_base': volume * 0.6,
        'taker_buy_quote': quote * 0.6,
        'ignore': 0,
    })


class CoreTests(unittest.TestCase):
    def test_closed_candle_filter(self):
        raw = [
            [0, '1','2','0.5','1.5','10', 999, '15', 1, '6','9','0'],
            [1000, '1.5','2','1','1.8','11', 1999, '18', 1, '7','11','0'],
        ]
        frame = client_mod.klines_to_frame(raw, pd.Timestamp(1500, unit='ms', tz='UTC'), 10)
        self.assertEqual(len(frame), 1)
        self.assertTrue(pd.api.types.is_numeric_dtype(frame['taker_buy_quote']))

    def test_ema200_unavailable_then_available(self):
        short = make_frame(100)
        long = make_frame(260)
        self.assertEqual(s.calc_ema_stack(short)['price_vs_e200'], 'UNAVAILABLE')
        self.assertIn(s.calc_ema_stack(long)['price_vs_e200'], {'ABOVE','BELOW'})

    def test_cvd_uses_quote_numeric(self):
        frame = make_frame(40)
        result = s.calc_cvd(frame)
        self.assertEqual(result['proxy'], True)
        self.assertEqual(result['cvd_signal'], 'STRONG_BUY_PRESSURE')

    def test_bbw_returns_percentile(self):
        result = s.calc_bbw(make_frame(260))
        self.assertIsNotNone(result['bbw_percentile'])
        self.assertIn(result['bbw_signal'], {'SQUEEZE_EXPANDING','SQUEEZE','EXPANDING','WIDE','NORMAL'})

    def test_first_event_stop(self):
        frame = make_frame(3)
        frame.loc[0, 'low'] = 90
        frame.loc[0, 'high'] = 105
        result = s.resolve_first_event(frame, stop_price=95, target_price=110)
        self.assertEqual(result['outcome'], 'STOP_FIRST')

    def test_pump_score_contract(self):
        self.assertEqual(cfg.CONFIG['PUMP_SCORE_MAX'], 27)
        self.assertFalse(hasattr(s, '_calc_rsi_list'))

    def test_structural_reference(self):
        frame1h = make_frame(260)
        frame4h = make_frame(260, freq='4h')
        frame1d = make_frame(260, freq='1d')
        ref = s.structural_trade_reference(150.0, 'TEST', frame1h, frame4h, frame1d)
        self.assertIn('entry_zone', ref)
        self.assertIn('invalid_below', ref)
        self.assertGreaterEqual(len(ref['targets']), 1)

    def test_flat_rsi_is_neutral(self):
        series = pd.Series([100.0] * 40)
        self.assertEqual(float(s.calc_rsi(series).iloc[-1]), 50.0)

    def test_breakout_acceptance_must_be_recent(self):
        frame = make_frame(80)
        # Swing high terkonfirmasi di index 60, lalu break pada 78 dan hold pada 79.
        frame.loc[55:65, 'high'] = 190.0
        frame.loc[60, 'high'] = 200.0
        frame.loc[77, 'close'] = 195.0
        frame.loc[78, 'close'] = 201.0
        frame.loc[79, 'close'] = 202.0
        frame.loc[78, 'open'] = 198.0
        frame.loc[79, 'open'] = 201.0
        result = s.breakout_context(frame)
        self.assertTrue(result['accepted'] or result['confirmed'])

    def test_score_max_is_not_18(self):
        self.assertEqual(cfg.CONFIG['PUMP_SCORE_MAX'], 27)


if __name__ == '__main__':
    unittest.main()
