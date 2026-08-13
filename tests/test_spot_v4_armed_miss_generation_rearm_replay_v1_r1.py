from __future__ import annotations

import importlib.util
from pathlib import Path
import sys
import types


def _load_module():
    root = Path(__file__).resolve().parents[1]
    path = root / "scripts" / "spot_v4_armed_miss_generation_rearm_replay_v1_r1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_armed_miss_replay_r1_test_dep", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_bootstrap_repairs_cached_runtime_package_path(monkeypatch) -> None:
    module = _load_module()
    root = Path(__file__).resolve().parents[1]
    checkout_package = str((root / "screener_v33").resolve())

    fake = types.ModuleType("screener_v33")
    fake.__path__ = ["/home/coin_screener_v3_3_35_package/screener_v33"]
    monkeypatch.setitem(sys.modules, "screener_v33", fake)

    repaired = module.bootstrap_checkout_package(root)
    assert list(repaired.__path__)[0] == checkout_package
    assert "/home/coin_screener_v3_3_35_package/screener_v33" in list(repaired.__path__)


def test_bootstrap_is_idempotent(monkeypatch) -> None:
    module = _load_module()
    root = Path(__file__).resolve().parents[1]
    checkout_package = str((root / "screener_v33").resolve())

    fake = types.ModuleType("screener_v33")
    fake.__path__ = [checkout_package, checkout_package, "/runtime/screener_v33"]
    monkeypatch.setitem(sys.modules, "screener_v33", fake)

    first = module.bootstrap_checkout_package(root)
    second = module.bootstrap_checkout_package(root)
    paths = list(second.__path__)
    assert first is second
    assert paths[0] == checkout_package
    assert paths.count(checkout_package) == 1
    assert paths[-1] == "/runtime/screener_v33"


def test_r1_is_package_resolution_only() -> None:
    module = _load_module()
    assert module.MODEL == "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1_R1"
    assert module.EXECUTION_EFFECT == "NONE"
