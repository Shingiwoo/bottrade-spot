#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

_BASE = Path(os.environ.get("SCREENER_BASE_DIR", Path(__file__).resolve().parents[1])).resolve()
sys.path.insert(0, str(_BASE))

from screener_v33.high_mover_telegram import (  # noqa: E402
    load_env_file,
    process_cycle,
    rename_topics,
    send_system_test,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="High-Mover Telegram Sidecar V1")
    parser.add_argument(
        "--shadow-root",
        type=Path,
        default=Path("shadow_acceptance_v3335"),
    )
    parser.add_argument("--tracker", type=Path)
    parser.add_argument("--state", type=Path)
    parser.add_argument("--pattern-library", type=Path)
    parser.add_argument("--loop-seconds", type=int, default=60)
    parser.add_argument("--once", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--rename-topics", action="store_true")
    parser.add_argument("--system-test", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    os.chdir(_BASE)
    load_env_file(_BASE / ".env")

    if args.rename_topics:
        result = rename_topics()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if not result.get("errors") else 2

    if args.system_test:
        result = send_system_test()
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0 if result.get("ok") else 2

    interval = max(30, int(args.loop_seconds))
    while True:
        result = process_cycle(
            shadow_root=args.shadow_root.resolve(),
            tracker_path=args.tracker.resolve() if args.tracker else None,
            delivery_path=args.state.resolve() if args.state else None,
            library_path=args.pattern_library.resolve() if args.pattern_library else None,
            dry_run=args.dry_run,
        )
        print(json.dumps(result, ensure_ascii=False, sort_keys=True), flush=True)
        if args.once:
            return 0 if not result.get("errors") else 1
        time.sleep(interval)


if __name__ == "__main__":
    raise SystemExit(main())
