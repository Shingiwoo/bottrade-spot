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

if __name__ == '__main__':
    unittest.main()
