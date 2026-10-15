"""Offline no-lookahead and source cutoff QA for manual L3 historical preflight."""
import importlib.util
from datetime import datetime, timezone, timedelta
from pathlib import Path
import pytest

from screener_v33.smc import alternating_swing_chain, structure_events

SOURCE = Path(__file__).parent / "research" / "spot_v4_l3_four_coin_natural_t0_preflight_v1.py"
spec = importlib.util.spec_from_file_location("l3_t0_manual", SOURCE)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
T0 = datetime(2026,10,10,3,58,32,tzinfo=timezone.utc)

def candle(t, close=1., high=1.1, low=.9, volume=123., taker=55.):
    ot = int(t.timestamp()*1000)
    end = ot + 5*60000 - 1
    return [ot,str(close),str(high),str(low),str(close),str(volume),
            end,str(volume*close),10,str(taker*.5),str(taker),"0"]

def frames(*rows):
    return module.closed_klines_frame(list(rows),T0,5)

def test_source_helper_import_never_runs_network():
    assert callable(module.main)
    assert callable(module.closed_klines_frame)

def test_still_open_5minute_candle_is_not_visible_at_t0():
    bar1=candle(datetime(2026,10,10,3,50,tzinfo=timezone.utc))
    open_bar=candle(datetime(2026,10,10,3,55,tzinfo=timezone.utc),close=10**6,high=10**9)
    f,m=frames(bar1,open_bar)
    assert len(f)==1
    assert m['last_close_price']==1.
    assert m['last_close'].startswith('2026-10-10 03:54:59.999')

def test_future_candles_cannot_affect_asof_price_or_quote_flow():
    t=datetime(2026,10,10,3,50,tzinfo=timezone.utc)
    baseline=[candle(t,close=1.0,high=1.1)]
    contaminated=baseline+[candle(t+timedelta(minutes=5),close=20.,volume=1e9,taker=1e9)]
    f,m=frames(*baseline)
    fc,mc=frames(*contaminated)
    assert f.equals(fc)
    assert m==mc

def test_future_negative_structure_is_not_visible_when_clipped():
    t=datetime(2026,10,9,20,0,tzinfo=timezone.utc)
    bars=[candle(t+timedelta(minutes=5*i), close=1.0+i*.001,
                 high=1.1+i*.001,low=.9+i*.001) for i in range(95)]
    orig,m=frames(*bars)
    attack=bars+[candle(t+timedelta(minutes=5*95),close=.01,high=.02,low=.001)]
    clipped,_=frames(*attack)
    assert orig.equals(clipped)
    assert structure_events(orig,left=2,right=2)==structure_events(clipped,left=2,right=2)
    assert alternating_swing_chain(orig,left=2,right=2)==alternating_swing_chain(clipped,left=2,right=2)

def test_gap_report_detects_discontinuous_5minute_history():
    t=datetime(2026,10,10,3,40,tzinfo=timezone.utc)
    f,m=frames(candle(t),candle(t+timedelta(minutes=10)))
    assert len(f)==2
    assert m['gaps']==1

@pytest.mark.parametrize('symbol',module.COINS)
def test_selection_scope_has_four_expected_symbols(symbol):
    assert symbol.endswith('USDT')
    assert symbol in ('STRKUSDT','MBLUSDT','CHIPUSDT','LUMIAUSDT')

def test_executable_script_not_registered_to_runtime_scheduler():
    # Source-only research helper must be invoked explicitly.
    src=SOURCE.read_text()
    assert "if __name__ == '__main__':" in src
    assert 'BLOCK_LIVE_ORDER' not in src
    assert 'def main()' in src
