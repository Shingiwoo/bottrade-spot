"""FAST SL R2: S8 client git-blob pin must match the exact repository client.

The legacy client pin is intentionally unchanged; no Binance/live endpoints used.
"""
from pathlib import Path
import ast
import re
import subprocess
import unittest

ROOT=Path(__file__).resolve().parents[1]
FRESH=ROOT/"scripts/spot_v4_bs_fresh_rotation_refresh_v1.py"
CLIENT=ROOT/"screener_v33/client.py"

class S8PinnedClient(unittest.TestCase):
    def test_s8_expected_client_matches_git_blob(self):
        tree=ast.parse(FRESH.read_text())
        values={}
        for node in tree.body:
            if isinstance(node,ast.Assign):
                for t in node.targets:
                    if isinstance(t,ast.Name) and t.id in ("S8_EXPECTED_CLIENT_BLOB","EXPECTED_CLIENT_BLOB"):
                        values[t.id]=ast.literal_eval(node.value)
        actual=subprocess.run(["git","hash-object",str(CLIENT)],cwd=ROOT,text=True,capture_output=True,timeout=5,check=True).stdout.strip()
        self.assertRegex(actual,r"^[0-9a-f]{40}$")
        self.assertEqual(values["S8_EXPECTED_CLIENT_BLOB"],actual)
        self.assertEqual(values["EXPECTED_CLIENT_BLOB"],"b854d9364525b095bf88fa4557958aec87af88ed")
    def test_market_broker_transport_is_not_replaced_with_live_http(self):
        code=(ROOT/"screener_v33/spot_v4/s8_public_market_uds_client_v1.py").read_text()
        self.assertIn("SPOT_V4_S8_PUBLIC_MARKET_SOCKET",code)
        self.assertIn("SPOT_V4_S8_MARKET_BROKER_UID",code)
        self.assertIn("MarketOnlyRejected",code)

if __name__=="__main__":
    unittest.main()
