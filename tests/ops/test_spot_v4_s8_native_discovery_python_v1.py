"""Scoped S8 Pure-BS native discovery immutable interpreter tests."""
from __future__ import annotations

import importlib.util
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[2] / "scripts/spot_v4_bs_pure_discovery_refresh_v1.py"
spec = importlib.util.spec_from_file_location("s8_native_pure", SRC)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
SHA = "3b433d6758c152d1a01166e0ae2fd08971e51303"
CODE = Path("/opt/bottrade-spot/releases") / SHA / "app"
PY = CODE.parent / "venv/bin/python"


def env(sha=SHA, trusted=str(PY)):
    return {
        "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(CODE),
        "SPOT_V4_S8_EXACT_MERGED_SHA": sha,
        "SPOT_V4_S8_TRUSTED_PYTHON": trusted,
    }


class NativeDiscoveryInterpreterTests(unittest.TestCase):
    def test_legacy_path_unchanged(self):
        with tempfile.TemporaryDirectory() as t:
            state = Path(t)
            with patch.dict(os.environ, {}, clear=True):
                self.assertEqual(
                    m._native_discovery_python(app_root=Path("/a"), runtime_root=state),
                    state / ".venv/bin/python",
                )

    def test_missing_exact_release_sha_denied(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, env(sha=""), clear=True):
            with self.assertRaisesRegex(RuntimeError, "EXACT_INTERPRETER_CONTRACT"):
                m._native_discovery_python(app_root=CODE, runtime_root=Path(t))

    def test_mutable_or_alternate_interpreter_denied(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, env(trusted="/var/lib/other/python"), clear=True):
            with self.assertRaisesRegex(RuntimeError, "EXACT_INTERPRETER_CONTRACT"):
                m._native_discovery_python(app_root=CODE, runtime_root=Path(t))

    def test_wrong_code_root_denied(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, env(), clear=True):
            with self.assertRaisesRegex(RuntimeError, "EXACT_INTERPRETER_CONTRACT"):
                m._native_discovery_python(app_root=Path(t), runtime_root=Path(t))

    def test_mutable_env_file_denied(self):
        with tempfile.TemporaryDirectory() as t:
            state = Path(t)
            (state / ".env").write_text("dummy")
            fake_stat = SimpleNamespace(st_uid=0, st_mode=0o100755)
            with patch.dict(os.environ, env(), clear=True), \
                 patch.object(m.Path, "lstat", return_value=fake_stat), \
                 patch.object(m.Path, "is_symlink", return_value=False), \
                 patch.object(m.Path, "is_file", return_value=True), \
                 patch.object(m.os, "access", return_value=True), \
                 patch.object(m.Path, "exists", autospec=True, side_effect=lambda self: str(self).endswith("/.env")):
                with self.assertRaisesRegex(RuntimeError, "MUTABLE_ENV_DENIED"):
                    m._native_discovery_python(app_root=CODE, runtime_root=state)

    def test_trusted_immutable_interpreter_selected(self):
        with tempfile.TemporaryDirectory() as t:
            fake_stat = SimpleNamespace(st_uid=0, st_mode=0o100755)
            with patch.dict(os.environ, env(), clear=True), \
                 patch.object(m.Path, "lstat", return_value=fake_stat), \
                 patch.object(m.Path, "is_symlink", return_value=False), \
                 patch.object(m.Path, "is_file", return_value=True), \
                 patch.object(m.os, "access", return_value=True), \
                 patch.object(m.Path, "exists", return_value=False):
                self.assertEqual(
                    m._native_discovery_python(app_root=CODE, runtime_root=Path(t)), PY
                )

    def test_native_runner_receives_pinned_immutable_python(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, env(), clear=True), \
             patch.object(m.Path, "is_file", return_value=True), \
             patch.object(m, "_native_discovery_python", return_value=PY), \
             patch.object(m.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
            m._refresh_native_discovery(
                app_root=CODE, runtime_root=Path(t), timeout_seconds=90
            )
            kwargs = run.call_args.kwargs
            self.assertEqual(kwargs["env"]["SPOT_V4_PYTHON"], str(PY))
            self.assertEqual(kwargs["env"]["SPOT_V4_RUNTIME_ROOT"], t)
            self.assertEqual(kwargs["env"]["BLOCK_LIVE_ORDER"], "true")

    def test_legacy_native_runner_still_uses_state_venv(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, {}, clear=True), \
             patch.object(m.Path, "is_file", return_value=True), \
             patch.object(m.subprocess, "run", return_value=SimpleNamespace(returncode=0)) as run:
            m._refresh_native_discovery(
                app_root=Path("/legacy/app"), runtime_root=Path(t), timeout_seconds=90
            )
            self.assertEqual(
                run.call_args.kwargs["env"]["SPOT_V4_PYTHON"],
                str(Path(t) / ".venv/bin/python"),
            )

    def test_wrapper_does_not_run_discovery_on_invalid_contract(self):
        with tempfile.TemporaryDirectory() as t, patch.dict(os.environ, env(sha="x"), clear=True), \
             patch.object(m.Path, "is_file", return_value=True), \
             patch.object(m.subprocess, "run") as run:
            with self.assertRaisesRegex(RuntimeError, "EXACT_INTERPRETER_CONTRACT"):
                m._refresh_native_discovery(app_root=CODE, runtime_root=Path(t), timeout_seconds=60)
            run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
