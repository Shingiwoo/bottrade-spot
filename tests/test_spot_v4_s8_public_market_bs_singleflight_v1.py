"""Offline regression of bounded public-only exchangeInfo singleflight."""
import concurrent.futures
import importlib.util
import json
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch

MODULE = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_s8_public_market_bs_singleflight_v1.py"
spec = importlib.util.spec_from_file_location("s8_bs_singleflight", MODULE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


class FakeSession:
    def __init__(self, calls):
        self.calls = calls
    def get(self, url, params=None, timeout=None, allow_redirects=True, **kwargs):
        raise AssertionError("Real HTTP forbidden in test")
    def close(self):
        pass


class PublicCacheTests(unittest.TestCase):
    def test_singleflight_8_parallel_fetches_only_one_provider(self):
        cache=m.ExchangeInfoSingleflight(ttl=2)
        calls=[]
        gate=threading.Lock()
        def provider():
            with gate:calls.append(1)
            time.sleep(.08)
            return {"symbols":[{"symbol":"BTCUSDT"}]}
        with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
            results=list(ex.map(lambda _:cache.fetch("same",provider),range(8)))
        self.assertEqual(len(calls),1)
        self.assertEqual(len(results),8)
        self.assertEqual(results[0],results[-1])

    def test_key_and_expiry_are_separate(self):
        cache=m.ExchangeInfoSingleflight(ttl=.02)
        n=[]
        def make():
            n.append(True)
            return len(n)
        self.assertEqual(cache.fetch("one",make),1)
        self.assertEqual(cache.fetch("one",make),1)
        self.assertEqual(cache.fetch("two",make),2)
        time.sleep(.035)
        self.assertEqual(cache.fetch("one",make),3)

    def test_failed_provider_does_not_cache_or_deadlock(self):
        cache=m.ExchangeInfoSingleflight()
        with self.assertRaisesRegex(RuntimeError,"offline"):
            cache.fetch("one",lambda:(_ for _ in ()).throw(RuntimeError("offline")))
        self.assertEqual(cache.fetch("one",lambda:"recovered"),"recovered")

    def test_only_exchangeinfo_uses_cache(self):
        cache=m.ExchangeInfoSingleflight()
        data={'method':'GET','path':'/api/v3/exchangeInfo','params':{}}
        seen=[]
        def mock_fetch(req,session,on_response=None):
            seen.append(req['path'])
            return {'symbols':[]}
        with patch.object(m,'fetch_public_json',mock_fetch):
            results=[m.handle_packet(json.dumps(data).encode(),cache,lambda:FakeSession(seen)) for _ in range(3)]
            self.assertTrue(all(r.get("ok") for r in results))
            self.assertEqual(seen,['/api/v3/exchangeInfo'])
            data['path']='/api/v3/ticker/24hr'
            data['params']={'symbol':'BTCUSDT'}
            for _ in range(2):
                self.assertTrue(m.handle_packet(json.dumps(data).encode(),cache,lambda:FakeSession(seen))['ok'])
            self.assertEqual(seen.count('/api/v3/ticker/24hr'),2)

    def test_never_allow_order_methods(self):
        cache=m.ExchangeInfoSingleflight()
        for path in ('/api/v3/order','/api/v3/account'):
            bad={'method':'GET','path':path,'params':{}}
            self.assertEqual(m.handle_packet(json.dumps(bad).encode(),cache)['ok'],False)
        bad={'method':'POST','path':'/api/v3/exchangeInfo','params':{}}
        self.assertEqual(m.handle_packet(json.dumps(bad).encode(),cache)['ok'],False)

    def test_bounded_thread_and_ttl(self):
        self.assertLessEqual(m.MAX_ACTIVE,16)
        self.assertLessEqual(m.CACHE_TTL_SECONDS,60)
        with self.assertRaises(ValueError):m.ExchangeInfoSingleflight(ttl=120)

    def test_kline_larger_pure_frame_serves_smaller_fresh_same_candle(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=60)
        seen=[]
        base_end=10 * m.KLINE_INTERVAL_MS["4h"] + 1234

        def mock_fetch(req,session,on_response=None):
            params=req["params"]
            seen.append(dict(params))
            limit=int(params["limit"])
            return [[i, f"row-{i}"] for i in range(limit)]

        pure={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"4h","limit":262,"endTime":base_end},
        }
        fresh={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"4h","limit":92,"endTime":base_end+5000},
        }
        with patch.object(m,"fetch_public_json",mock_fetch):
            first=m.handle_packet(json.dumps(pure).encode(),cache,lambda:FakeSession(seen))
            second=m.handle_packet(json.dumps(fresh).encode(),cache,lambda:FakeSession(seen))

        self.assertTrue(first["ok"])
        self.assertTrue(second["ok"])
        self.assertEqual(len(seen),1)
        self.assertEqual(len(first["data"]),262)
        self.assertEqual(len(second["data"]),92)
        self.assertEqual(second["data"],first["data"][-92:])

    def test_kline_cache_refetches_after_closed_candle_boundary(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=60)
        calls=[]
        interval_ms=m.KLINE_INTERVAL_MS["1h"]

        def mock_fetch(req,session,on_response=None):
            calls.append(dict(req["params"]))
            return [[len(calls)]]

        p1={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":122,
                      "endTime":20*interval_ms+1000},
        }
        p2={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":122,
                      "endTime":21*interval_ms+1},
        }
        with patch.object(m,"fetch_public_json",mock_fetch):
            a=m.handle_packet(json.dumps(p1).encode(),cache,lambda:FakeSession(calls))
            b=m.handle_packet(json.dumps(p2).encode(),cache,lambda:FakeSession(calls))
        self.assertEqual(len(calls),2)
        self.assertEqual(a["data"],[[1]])
        self.assertEqual(b["data"],[[2]])

    def test_kline_cache_never_serves_request_larger_than_stored_tail(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=60)
        calls=[]
        end=30*m.KLINE_INTERVAL_MS["1h"]+1000

        def mock_fetch(req,session,on_response=None):
            calls.append(int(req["params"]["limit"]))
            n=int(req["params"]["limit"])
            return [[i] for i in range(n)]

        small={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":122,"endTime":end},
        }
        large={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":260,"endTime":end+1000},
        }
        with patch.object(m,"fetch_public_json",mock_fetch):
            m.handle_packet(json.dumps(small).encode(),cache,lambda:FakeSession(calls))
            out=m.handle_packet(json.dumps(large).encode(),cache,lambda:FakeSession(calls))
        self.assertEqual(calls,[122,260])
        self.assertEqual(len(out["data"]),260)


    def test_kline_cache_uses_actual_returned_row_count_for_reuse(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=60)
        calls=[]
        end=31*m.KLINE_INTERVAL_MS["1h"]+1000

        def mock_fetch(req,session,on_response=None):
            requested=int(req["params"]["limit"])
            calls.append(requested)
            n=30 if len(calls)==1 else requested
            return [[i] for i in range(n)]

        first={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"NEWUSDT","interval":"1h","limit":122,"endTime":end},
        }
        later={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"NEWUSDT","interval":"1h","limit":90,"endTime":end+1000},
        }
        with patch.object(m,"fetch_public_json",mock_fetch):
            a=m.handle_packet(json.dumps(first).encode(),cache,lambda:FakeSession(calls))
            b=m.handle_packet(json.dumps(later).encode(),cache,lambda:FakeSession(calls))
        self.assertEqual(calls,[122,90])
        self.assertEqual(len(a["data"]),30)
        self.assertEqual(len(b["data"]),90)

    def test_kline_cache_does_not_touch_unsupported_interval_or_shape(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=60)
        calls=[]

        def mock_fetch(req,session,on_response=None):
            calls.append(dict(req["params"]))
            return [[len(calls)]]

        packets=[
            {"method":"GET","path":"/api/v3/klines",
             "params":{"symbol":"AAAUSDT","interval":"5m","limit":102,"endTime":123456789}},
            {"method":"GET","path":"/api/v3/klines",
             "params":{"symbol":"AAAUSDT","interval":"1h","limit":122}},
        ]
        with patch.object(m,"fetch_public_json",mock_fetch):
            for packet in packets:
                m.handle_packet(json.dumps(packet).encode(),cache,lambda:FakeSession(calls))
                m.handle_packet(json.dumps(packet).encode(),cache,lambda:FakeSession(calls))
        self.assertEqual(len(calls),4)

    def test_kline_cached_open_bar_is_irrelevant_to_closed_frame_consumer(self):
        import pandas as pd
        from screener_v33.client import klines_to_frame

        interval_ms=m.KLINE_INTERVAL_MS["1h"]
        bucket=40
        current_open=bucket*interval_ms
        later_as_of=pd.Timestamp(current_open+20*60_000,unit="ms",tz="UTC")

        def row(open_ms, close_price):
            return [
                open_ms, str(close_price), str(close_price), str(close_price),
                str(close_price), "1", open_ms+interval_ms-1, "1", 1,
                "1", "1", "0",
            ]

        closed=[row((bucket-i)*interval_ms,100+i) for i in range(121,0,-1)]
        old_raw=closed+[row(current_open,111)]
        fresh_raw=closed+[row(current_open,999)]
        cache=m.ExchangeInfoSingleflight(kline_ttl=60)
        calls=[]

        def mock_fetch(req,session,on_response=None):
            calls.append(1)
            return old_raw

        packet={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":122,
                      "endTime":current_open+5*60_000},
        }
        later=dict(packet)
        later["params"]=dict(packet["params"],endTime=current_open+20*60_000)
        with patch.object(m,"fetch_public_json",mock_fetch):
            m.handle_packet(json.dumps(packet).encode(),cache,lambda:FakeSession(calls))
            cached=m.handle_packet(json.dumps(later).encode(),cache,lambda:FakeSession(calls))

        self.assertEqual(len(calls),1)
        from_cache=klines_to_frame(cached["data"],later_as_of,5)
        from_fresh=klines_to_frame(fresh_raw,later_as_of,5)
        self.assertTrue(from_cache.equals(from_fresh))

    def test_long_tf_cache_survives_pure_refresh_horizon(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=3600)
        calls=[]
        interval_ms=m.KLINE_INTERVAL_MS["1h"]
        end=50*interval_ms + 5*60_000
        now=[1000.0]

        def mock_fetch(req,session,on_response=None):
            calls.append(dict(req["params"]))
            n=int(req["params"]["limit"])
            return [[i] for i in range(n)]

        first={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":262,"endTime":end},
        }
        later={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":262,
                      "endTime":end+20*60_000},
        }
        with patch.object(m.time,"monotonic",side_effect=lambda:now[0]), \
             patch.object(m,"fetch_public_json",mock_fetch):
            a=m.handle_packet(json.dumps(first).encode(),cache,lambda:FakeSession(calls))
            now[0]+=20*60
            b=m.handle_packet(json.dumps(later).encode(),cache,lambda:FakeSession(calls))
        self.assertEqual(len(calls),1)
        self.assertEqual(a["data"],b["data"])

    def test_15m_cache_remains_short_lived(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=3600)
        calls=[]
        interval_ms=m.KLINE_INTERVAL_MS["15m"]
        end=60*interval_ms + 60_000
        now=[2000.0]

        def mock_fetch(req,session,on_response=None):
            calls.append(dict(req["params"]))
            n=int(req["params"]["limit"])
            return [[len(calls),i] for i in range(n)]

        packet={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"15m","limit":122,"endTime":end},
        }
        later=dict(packet)
        later["params"]=dict(packet["params"],endTime=end+10*60_000)
        with patch.object(m.time,"monotonic",side_effect=lambda:now[0]), \
             patch.object(m,"fetch_public_json",mock_fetch):
            m.handle_packet(json.dumps(packet).encode(),cache,lambda:FakeSession(calls))
            now[0]+=601
            m.handle_packet(json.dumps(later).encode(),cache,lambda:FakeSession(calls))
        self.assertEqual(len(calls),2)

    def test_new_bucket_replaces_previous_symbol_interval_bucket(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=3600)
        calls=[]
        interval_ms=m.KLINE_INTERVAL_MS["1h"]

        def mock_fetch(req,session,on_response=None):
            calls.append(dict(req["params"]))
            n=int(req["params"]["limit"])
            return [[i] for i in range(n)]

        one={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":262,
                      "endTime":70*interval_ms+1000},
        }
        two={
            "method":"GET","path":"/api/v3/klines",
            "params":{"symbol":"AAAUSDT","interval":"1h","limit":262,
                      "endTime":71*interval_ms+1000},
        }
        with patch.object(m,"fetch_public_json",mock_fetch):
            m.handle_packet(json.dumps(one).encode(),cache,lambda:FakeSession(calls))
            m.handle_packet(json.dumps(two).encode(),cache,lambda:FakeSession(calls))
        keys=[k for k in cache._kline_cached if k[:2]==("AAAUSDT","1h")]
        self.assertEqual(keys,[("AAAUSDT","1h",71)])
        self.assertEqual(len(calls),2)

    def test_steady_heavy_cycle_reuses_three_long_timeframes(self):
        cache=m.ExchangeInfoSingleflight(kline_ttl=3600)
        calls=[]
        now=[3000.0]
        base={
            "15m":80*m.KLINE_INTERVAL_MS["15m"]+60_000,
            "1h":80*m.KLINE_INTERVAL_MS["1h"]+5*60_000,
            "4h":80*m.KLINE_INTERVAL_MS["4h"]+5*60_000,
            "1d":80*m.KLINE_INTERVAL_MS["1d"]+5*60_000,
        }
        limits={"15m":162,"1h":262,"4h":262,"1d":262}

        def mock_fetch(req,session,on_response=None):
            calls.append((req["params"]["interval"],int(req["params"]["limit"])))
            n=int(req["params"]["limit"])
            return [[i] for i in range(n)]

        def packet(interval,end):
            return {
                "method":"GET","path":"/api/v3/klines",
                "params":{"symbol":"AAAUSDT","interval":interval,
                          "limit":limits[interval],"endTime":end},
            }

        with patch.object(m.time,"monotonic",side_effect=lambda:now[0]), \
             patch.object(m,"fetch_public_json",mock_fetch):
            for interval in ("15m","1h","4h","1d"):
                m.handle_packet(
                    json.dumps(packet(interval,base[interval])).encode(),
                    cache,lambda:FakeSession(calls),
                )
            now[0]+=20*60
            for interval in ("15m","1h","4h","1d"):
                end=base[interval]+20*60_000
                m.handle_packet(
                    json.dumps(packet(interval,end)).encode(),
                    cache,lambda:FakeSession(calls),
                )
        self.assertEqual(
            calls,
            [("15m",162),("1h",262),("4h",262),("1d",262),("15m",162)],
        )

    def test_kline_cache_limits_are_bounded(self):
        self.assertLessEqual(m.KLINE_CACHE_TTL_SECONDS,3600)
        self.assertLessEqual(m.KLINE_CACHE_MAX_ENTRIES,2048)
        self.assertEqual(
            m.KLINE_CACHE_TTL_BY_INTERVAL_SECONDS,
            {"15m":600.0,"1h":3600.0,"4h":3600.0,"1d":3600.0},
        )
        self.assertEqual(
            m.KLINE_CACHE_STORE_LIMIT,
            {"15m":122,"1h":262,"4h":262,"1d":262},
        )
        with self.assertRaises(ValueError):
            m.ExchangeInfoSingleflight(kline_ttl=3601)

if __name__ == '__main__':
    unittest.main()
