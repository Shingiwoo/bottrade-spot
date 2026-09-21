#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.telegram_public_signal_id_v1 import PublicSignalIdStore

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")


def _rows(runtime_root: Path) -> list[dict]:
    state_root = runtime_root / "research/spot_v4_multi_strategy_paper_v1"
    rows: list[dict] = []
    for path in sorted((state_root / "signals").glob("MSP-*.json")):
        try:
            row = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(row, dict) and row.get("signal_id"):
            rows.append(row)
    return rows


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--resolve")
    args = parser.parse_args()

    if (
        args.runtime_root.resolve() == DEFAULT_RUNTIME_ROOT.resolve()
        and os.geteuid() != 0
    ):
        print("BOOTSTRAP_FATAL=ROOT_REQUIRED_FOR_PRODUCTION_STATE")
        return 2

    state_root = args.runtime_root / "research/spot_v4_multi_strategy_paper_v1"
    store = PublicSignalIdStore(state_root / "public_signal_ids_v1.json")
    if args.resolve:
        print(store.resolve(args.resolve) or "NOT_FOUND")
        return 0

    result = store.bootstrap(_rows(args.runtime_root))
    for key, value in result.items():
        print(f"{key.upper()}={value}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
