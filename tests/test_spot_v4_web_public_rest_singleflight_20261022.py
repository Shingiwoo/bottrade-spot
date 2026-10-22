"""Public REST cache singleflight is a Web/UI-only quota-reduction measure."""
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Lock
import time
import pytest
from spot_v4_web.alert_data import AlertPriceError, SpotAlertPriceCache
from spot_v4_web.chart_data import SpotKlineCache, ChartDataError


def _bars():
    result = []
    for i in range(60):
        price = 10 + i * .01
        result.append([1700000000000 + i * 300000, str(price), str(price + 1),
          str(price - 1), str(price + .5), "2", 1700000299999 + i * 300000,
          "22", 2, "1", "11", "0"])
    return result


def test_chart_same_key_eight_simultaneous_clients_one_upstream_fetch():
    cache=SpotKlineCache()
    calls=[]
    lock=Lock()
    gate=Barrier(8)
    def fake(url, timeout):
        with lock: calls.append(url)
        time.sleep(.065)
        return _bars()
    def call():
        gate.wait(timeout=3)
        return cache.snapshot("TESTUSDT", interval="15m", limit=60, fetcher=fake)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(lambda _:call(),range(8)))
    assert len(calls)==1
    assert {r["ui"]["decision_authority"] for r in results}=={"NONE"}
    assert {r["candle_count"] for r in results}=={60}
    assert sum(r["cache"]["hit"] is False for r in results)==1
    assert sum(r["cache"]["hit"] is True for r in results)==7


def test_alert_same_symbol_eight_simultaneous_clients_one_upstream_fetch():
    cache=SpotAlertPriceCache()
    calls=[]
    lock=Lock()
    gate=Barrier(8)
    def fake(url, timeout):
        with lock: calls.append(url)
        time.sleep(.065)
        return {"symbol":"TESTUSDT","price":"12.5"}
    def call():
        gate.wait(timeout=3)
        return cache.snapshot("TESTUSDT",fetcher=fake)
    with ThreadPoolExecutor(max_workers=8) as pool:
        results=list(pool.map(lambda _:call(),range(8)))
    assert len(calls)==1
    assert {r["price"] for r in results}=={12.5}
    assert {r["decision_authority"] for r in results}=={"NONE"}
    assert sum(r["cache"]["hit"] is False for r in results)==1
    assert sum(r["cache"]["hit"] is True for r in results)==7


def test_chart_failure_does_not_hold_key_lock_or_cache_invalid_bars():
    cache=SpotKlineCache()
    with pytest.raises(ChartDataError,match="EMPTY_KLINES"):
        cache.snapshot("TESTUSDT",interval="15m",limit=60,fetcher=lambda *_a,**_kw: [])
    out=cache.snapshot("TESTUSDT",interval="15m",limit=60,fetcher=lambda *_a,**_kw: _bars())
    assert out["cache"]["hit"] is False and out["candle_count"]==60


def test_alert_failure_does_not_poison_key_and_stale_fallback_retained():
    cache=SpotAlertPriceCache()
    def fail(url,timeout): raise TimeoutError("offline")
    with pytest.raises(AlertPriceError,match="PRICE_SOURCE_UNAVAILABLE"):
        cache.snapshot("TESTUSDT",fetcher=fail,now_mono=100)
    ok=cache.snapshot("TESTUSDT",fetcher=lambda *_a,**_kw: {"symbol":"TESTUSDT","price":"1.1"},now_mono=101)
    stale=cache.snapshot("TESTUSDT",fetcher=fail,now_mono=112)
    assert ok["cache"]["hit"] is False and stale["stale"] and stale["cache"]["hit"]
    assert bool(stale["fetch_error"])


def test_separate_symbols_are_not_globally_serialized():
    a="TESTUSDT"
    b=next(f"ALT{x}USDT" for x in range(100) if hash(f"ALT{x}USDT")%64!=hash(a)%64)
    cache=SpotAlertPriceCache()
    guard=Barrier(2)
    def fake(url,timeout):
        guard.wait(timeout=2)
        return {"symbol": a if a in url else b,"price":"1.0"}
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(lambda symbol: cache.snapshot(symbol,fetcher=fake),(a,b)))
    assert len(rows)==2 and all(x["cache"]["hit"] is False for x in rows)


def test_no_network_for_invalid_chart_and_alert_inputs():
    calls=[]
    with pytest.raises(ChartDataError):
        SpotKlineCache().snapshot("TESTUSDT",interval="2m",fetcher=lambda *_a,**_kw: calls.append("bad"))
    with pytest.raises(AlertPriceError):
        SpotAlertPriceCache().snapshot("not usable!",fetcher=lambda *_a,**_kw: calls.append("bad"))
    assert not calls
