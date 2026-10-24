"""S8 Fresh Rotation writes only candidate BS-owned snapshot/evidence paths.

Do not load or execute a real market scanner; both runtime environments are
simulated from the same source to prove legacy behavior remains untouched.
"""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import ModuleType
import unittest
from unittest.mock import patch
from datetime import datetime, timezone

SCRIPT = Path(__file__).resolve().parents[2] / "scripts/spot_v4_bs_fresh_rotation_refresh_v1.py"
BS_ROOT = Path("/var/lib/bottrade-spot-s8/bs")
APP = Path("/opt/bottrade-spot/releases/51f13dc2d670b1c47974a1bd7d33e6bdf897aa46/app")
PY = APP.parent / "venv/bin/python"


def load(*, candidate, runtime_root=BS_ROOT):
    stub = ModuleType("spot_v4_s8_hotpath_opt_in_v1")
    stub.select = lambda _: {"runtime_root": runtime_root, "code_root": APP, "enabled": True}
    stub.child_code_path = lambda roots, relative: roots["code_root"] / relative
    stub.candidate_child_environment = lambda roots, env: {
        "PYTHONPATH": str(APP), "PATH": "/usr/bin:/bin",
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(APP),
        "SPOT_V4_S8_EXACT_MERGED_SHA": "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46",
    }
    stub.reject_legacy_executable = lambda *args, **kwargs: None
    module_name = "s8_refresh_fixture" if candidate else "legacy_refresh_fixture"
    spec = importlib.util.spec_from_file_location(module_name, SCRIPT)
    module = importlib.util.module_from_spec(spec)
    env = {"SPOT_V4_S8_TRUSTED_CODE_ROOT": str(APP)} if candidate else {}
    with patch.dict(os.environ, env, clear=True), patch.dict(sys.modules, {
        "spot_v4_s8_hotpath_opt_in_v1": stub,
    }):
        spec.loader.exec_module(module)
    module._s8_test_stub = stub
    return module


class FreshRotationIsolationTests(unittest.TestCase):
    def test_candidate_snapshot_and_state_owned_by_bs(self):
        m = load(candidate=True)
        self.assertEqual(m.DEFAULT_SNAPSHOT,
                         BS_ROOT / "research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json")
        self.assertEqual(m.DEFAULT_STATE_ROOT,
                         BS_ROOT / "research/spot_v4_bs_fresh_rotation_refresh_v1")
        self.assertEqual(m._S8_FRESH_EVIDENCE,
                         BS_ROOT / "research/spot_v4_fresh_rotation_funnel_evidence_v1/rejections.jsonl")
        for p in (m.DEFAULT_SNAPSHOT, m.DEFAULT_STATE_ROOT, m._S8_FRESH_EVIDENCE):
            self.assertTrue(p.is_relative_to(BS_ROOT))

    def test_s8_wrong_state_root_denied_before_any_io(self):
        with self.assertRaisesRegex(RuntimeError, "S8_FRESH_ROTATION_BS_STATE_ROOT_REQUIRED"):
            load(candidate=True, runtime_root=Path("/home/coin_screener_v4_0_0_rc1_1"))

    def test_legacy_snapshot_defaults_exactly_unchanged(self):
        m = load(candidate=False)
        self.assertEqual(str(m.DEFAULT_SNAPSHOT),
                         "/home/market-intelligence-research/fresh_rotation_top10_latest.json")
        self.assertEqual(str(m.DEFAULT_STATE_ROOT),
                         "/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_bs_fresh_rotation_refresh_v1")
        self.assertFalse(hasattr(m, "_S8_FRESH_EVIDENCE"))

    def test_s8_pin_matches_release_client_without_changing_legacy(self):
        candidate = load(candidate=True)
        legacy = load(candidate=False)
        self.assertEqual(candidate.DEFAULT_EXPECTED_CLIENT_BLOB, candidate.S8_EXPECTED_CLIENT_BLOB)
        self.assertEqual(candidate.DEFAULT_EXPECTED_CLIENT_BLOB, "2df74dc44a212f4da05dcacb6e6af69379ec031f")
        self.assertEqual(legacy.DEFAULT_EXPECTED_CLIENT_BLOB, legacy.EXPECTED_CLIENT_BLOB)
        self.assertEqual(legacy.DEFAULT_EXPECTED_CLIENT_BLOB, "b854d9364525b095bf88fa4557958aec87af88ed")
        self.assertNotEqual(candidate.DEFAULT_EXPECTED_CLIENT_BLOB, legacy.DEFAULT_EXPECTED_CLIENT_BLOB)

    def test_candidate_scanner_args_use_isolated_evidence(self):
        m = load(candidate=True)
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state"
            snapshot = Path(tmp) / "fresh.json"
            seen = []
            def scanner(argv, **kwargs):
                seen.append((argv,kwargs))
                snapshot.write_text(json.dumps({
                    "metadata": {
                        "model": "FRESH_ROTATION_TOP10_V1",
                        "captured_at_utc": datetime.now(timezone.utc).isoformat(),
                    },
                    "candidates": [],
                }))
                return subprocess.CompletedProcess(argv, 0, "", "")
            with patch.dict(sys.modules, {"spot_v4_s8_hotpath_opt_in_v1": m._s8_test_stub}):
                result = m.run(
                    state_root=state, snapshot_path=snapshot, runtime_python=PY,
                    blob_fn=lambda p: (
                        m.EXPECTED_SCANNER_BLOB if "top10" in p.name
                        else m.DEFAULT_EXPECTED_CLIENT_BLOB
                    ),
                    runner=scanner,
                )
            self.assertEqual(result["status"], "PASS")
            argv,kw = seen[0]
            self.assertEqual(argv[argv.index("--json-out")+1], str(snapshot))
            self.assertEqual(argv[argv.index("--evidence-jsonl")+1], str(m._S8_FRESH_EVIDENCE))
            self.assertEqual(argv[argv.index("--spot-root")+1], str(APP))
            self.assertEqual(
                argv[argv.index("--workers")+1],
                str(m.S8_FRESH_ROTATION_WORKERS),
            )
            self.assertEqual(m.S8_FRESH_ROTATION_WORKERS, 14)
            self.assertTrue(str(m._S8_FRESH_EVIDENCE).startswith(str(BS_ROOT)))
            self.assertEqual(kw["env"]["SPOT_V4_S8_TRUSTED_CODE_ROOT"], str(APP))
            self.assertNotIn("API_SECRET",kw["env"])

    def test_legacy_scanner_has_no_s8_evidence_override(self):
        m = load(candidate=False)
        with tempfile.TemporaryDirectory() as tmp:
            state=Path(tmp) / "state"
            snapshot=Path(tmp) / "out.json"
            seen=[]
            def scanner(argv,**kwargs):
                seen.append(argv)
                snapshot.write_text(json.dumps({
                    "metadata":{"model":"FRESH_ROTATION_TOP10_V1",
                                "captured_at_utc":datetime.now(timezone.utc).isoformat()},
                    "candidates":[],
                }))
                return subprocess.CompletedProcess(argv,0,"","")
            result=m.run(
                state_root=state,snapshot_path=snapshot,runtime_python=PY,
                blob_fn=lambda p: m.EXPECTED_SCANNER_BLOB if "top10" in p.name else m.EXPECTED_CLIENT_BLOB,
                runner=scanner,
            )
            self.assertEqual(result["status"],"PASS")
            self.assertNotIn("--evidence-jsonl",seen[0])
            self.assertNotIn("--spot-root",seen[0])
            self.assertNotIn("--workers",seen[0])


if __name__ == "__main__":
    unittest.main()
