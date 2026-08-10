#!/usr/bin/env python3
from __future__ import annotations

"""P4 V2 CLI wrapper using post-fill settlement and idempotent freeze."""

import importlib.util
from pathlib import Path
import sys

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.forward_shadow_v2 import (  # noqa: E402
    settle_frozen_snapshot,
    write_frozen_snapshot,
)


def _load_v1_cli():
    path = Path(__file__).resolve().with_name("spot_v4_forward_shadow_harness_p4_v1.py")
    spec = importlib.util.spec_from_file_location("spot_v4_forward_shadow_harness_p4_v1_dep_v2", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("P4_V1_CLI_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


v1 = _load_v1_cli()
v1.MODEL = "SPOT_V4_FORWARD_SHADOW_HARNESS_P4_V2"
v1.settle_frozen_snapshot = settle_frozen_snapshot
v1.write_frozen_snapshot = write_frozen_snapshot


def main() -> int:
    return v1.main()


if __name__ == "__main__":
    raise SystemExit(main())
