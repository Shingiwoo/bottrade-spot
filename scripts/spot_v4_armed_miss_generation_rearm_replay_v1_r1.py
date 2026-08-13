#!/usr/bin/env python3
from __future__ import annotations

"""Bootstrap hotfix for the V4 ARMED-miss generation-rearm replay.

The v1 replay deliberately mixes two sources:

* immutable v3.3.35 runtime data / historical market access from ``--target``;
* V4 shadow code from the Git checkout.

When the v3.3.35 runtime imports ``screener_v33`` first, Python caches that
package with a ``__path__`` that points only at the runtime tree.  The runtime
correctly has no ``screener_v33.spot_v4`` package, so a later V4 import fails
with ``ModuleNotFoundError`` even after the Git checkout is moved to the front
of ``sys.path``.

R1 fixes only package resolution.  It preloads/repairs the cached
``screener_v33`` package so the Git checkout package directory is first in the
package search path, then delegates to the unchanged v1 replay.  Strategy
thresholds, READY ownership, runtime state and execution behavior are untouched.
"""

import importlib
from pathlib import Path
import runpy
import sys
from types import ModuleType
from typing import Iterable

MODEL = "SPOT_V4_ARMED_MISS_GENERATION_REARM_REPLAY_V1_R1"
EXECUTION_EFFECT = "NONE"


def _dedupe_paths(paths: Iterable[object]) -> list[str]:
    result: list[str] = []
    seen: set[str] = set()
    for raw in paths:
        text = str(raw)
        if not text or text in seen:
            continue
        seen.add(text)
        result.append(text)
    return result


def bootstrap_checkout_package(checkout_root: Path | None = None) -> ModuleType:
    """Ensure ``screener_v33`` resolves V4 modules from the Git checkout first."""
    root = (checkout_root or Path(__file__).resolve().parents[1]).resolve()
    root_text = str(root)
    checkout_package = str((root / "screener_v33").resolve())
    if not Path(checkout_package).is_dir():
        raise RuntimeError(f"CHECKOUT_SCREENER_PACKAGE_NOT_FOUND:{checkout_package}")

    # Package discovery must prefer the audited Git checkout.  Keep any runtime
    # path as a fallback because the replay may still consume v3.3.35 modules.
    sys.path[:] = [root_text, *[item for item in sys.path if str(item) != root_text]]
    importlib.invalidate_caches()

    package = sys.modules.get("screener_v33")
    if package is None:
        package = importlib.import_module("screener_v33")

    current_paths = list(getattr(package, "__path__", ()))
    repaired = _dedupe_paths([checkout_package, *current_paths])
    package.__path__ = repaired  # type: ignore[attr-defined]
    importlib.invalidate_caches()

    if not repaired or repaired[0] != checkout_package:
        raise RuntimeError("CHECKOUT_PACKAGE_PATH_BOOTSTRAP_FAILED")
    return package


def main() -> int:
    checkout_root = Path(__file__).resolve().parents[1]
    bootstrap_checkout_package(checkout_root)
    delegate = Path(__file__).with_name(
        "spot_v4_armed_miss_generation_rearm_replay_v1.py"
    )
    if not delegate.is_file():
        raise RuntimeError(f"DELEGATE_NOT_FOUND:{delegate}")
    runpy.run_path(str(delegate), run_name="__main__")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
