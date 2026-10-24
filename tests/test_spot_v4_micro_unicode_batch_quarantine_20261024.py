"""No network: never synthesize rolling ticker rows for unsupported symbols."""
from screener_v33.spot_v4.micro_sonar_observer_v1 import fetch_live_rolling_1m


def test_real_symbols_survive_one_unicode_symbol_unsupported():
    seen=[]
    class Market:
        def get_all_tickers(self,quote):
            assert quote=="USDT"
            return [{"symbol":"BTCUSDT"},{"symbol":"币USDT"},{"symbol":"ETHUSDT"}]
        def get_rolling_tickers(self,symbols,window):
            seen.append((symbols,window))
            return {name:{"symbol":name,"priceChangePercent":"1"} for name in symbols}
    rolling,report=fetch_live_rolling_1m(Market())
    assert seen==[(['BTCUSDT','ETHUSDT'],'1m')]
    assert set(rolling)=={'BTCUSDT','ETHUSDT'}
    assert report['rolling_nonascii_excluded_count']==1
    assert report['spot_universe_count']==3
    assert report['rolling_1m_count']==2
    assert report['execution_effect']=='NONE'


def test_ascii_only_cohort_has_no_false_exclusions():
    class Market:
        def get_all_tickers(self,quote):
            return [{"symbol":"BTCUSDT"},{"symbol":"SOLUSDT"}]
        def get_rolling_tickers(self,symbols,window):
            assert symbols==['BTCUSDT','SOLUSDT']
            return {}
    output,report=fetch_live_rolling_1m(Market())
    assert not output
    assert report['rolling_nonascii_excluded_count']==0
    assert report['rolling_1m_count']==0


def test_empty_or_only_unsupported_cohort_stays_empty():
    class Market:
        def get_all_tickers(self,quote):return [{"symbol":"币USDT"}]
        def get_rolling_tickers(self,symbols,window):
            assert symbols==[]
            return {}
    out,r=fetch_live_rolling_1m(Market())
    assert not out
    assert r['rolling_nonascii_excluded_count']==1
    assert r['rolling_batch_count']==0
