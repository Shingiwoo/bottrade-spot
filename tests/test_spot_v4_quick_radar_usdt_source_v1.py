"""Quick Radar must read the same canonical market-context root as live-root."""
import os
import unittest
from pathlib import Path
from unittest import mock

from spot_v4_web import app as webapp
from spot_v4_web.adapter import _NATIVE_S8_RESEARCH_ROOT


class QuickRadarUsdtSourceTest(unittest.TestCase):
    def test_route_uses_canonical_research_root_in_s8_mode(self):
        captured = {}

        def fake_build(symbols, cache, **kwargs):
            captured.update(kwargs)
            return {"model": "TEST"}

        key = "BS_PRESENTATION_S8_CANONICAL_READ_ONLY"
        old = os.environ.get(key)
        os.environ[key] = "READ_ONLY"
        try:
            with mock.patch.object(webapp, "build_dual_radar", fake_build):
                webapp.quick_radar_v2_shadow("")
        finally:
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old
        path = Path(captured["market_context_path"])
        self.assertEqual(
            path,
            _NATIVE_S8_RESEARCH_ROOT / "spot_v4_unified_market_context_v1/latest.json",
        )

    def test_fresh_context_produces_available_proxy(self):
        import json
        import tempfile
        import time
        from spot_v4_web.quick_radar_v2_shadow import _usdt_context

        now_ms = int(time.time() * 1000)
        iso = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(now_ms / 1000)) + "Z"
        cutoff = iso
        payload = {
            "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "observed_at": iso,
            "contexts": [{
                "market_context_id": "MC-TEST",
                "btc": {"btc_context_complete": True, "btc_closed_bar_cutoff_at": cutoff},
                "usdt_d": {
                    "usdt_d_available": True, "usdt_d_context_complete": True,
                    "usdt_d_freshness": "FRESH", "usdt_d_maturity": "FULL",
                    "usdt_d_source": "coingecko_global_market_cap_percentage_usdt",
                    "usdt_d_source_mode": "FALLBACK", "usdt_d_sample_at": iso,
                    "usdt_d_pct": 9.3, "usdt_d_delta_1h_pct_points": -0.02,
                },
                "source_cutoffs": {"btc_closed_bar_cutoff_at": cutoff, "usdt_d_sample_at": iso},
            }],
        }
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "latest.json"
            p.write_text(json.dumps(payload), encoding="utf-8")
            ctx = _usdt_context(p, now_ms)
        self.assertTrue(ctx["available"])
        self.assertEqual(ctx["status"], "FRESH")
        self.assertTrue(ctx["is_proxy"])
        self.assertEqual(ctx["data_definition"], "USDT_GLOBAL_MARKET_CAP_SHARE")


if __name__ == "__main__":
    unittest.main()
