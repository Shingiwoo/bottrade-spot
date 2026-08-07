#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path


def load(path: str) -> list[dict]:
    return json.loads(Path(path).read_text())


def inspect(rows: list[dict], symbol: str) -> dict:
    row = next(
        (item for item in rows if item.get("symbol") == symbol),
        {},
    )
    replay = row.get("historical_replay", {})
    signal = row.get("canonical_signal", {})
    return {
        "symbol": symbol,
        "status": replay.get("status"),
        "outcome": (
            replay.get("replay_outcome", {}).get("outcome")
        ),
        "ready_signal_produced": replay.get(
            "ready_signal_produced",
            False,
        ),
        "before_pump_complete": replay.get(
            "before_pump_complete"
        ),
        "severe_chase": replay.get("severe_chase"),
        "lane": signal.get("lane"),
        "entry_zone": signal.get("entry_zone"),
        "invalid_below": signal.get("invalid_below"),
        "targets": signal.get("targets"),
    }


def main() -> int:
    if len(sys.argv) != 3:
        raise SystemExit(
            "usage: validate_zkc_zama_v3321.py ZKC.json ZAMA.json"
        )
    zkc = inspect(load(sys.argv[1]), "ZKCUSDT")
    zama = inspect(load(sys.argv[2]), "ZAMAUSDT")

    print("ZKC=" + json.dumps(zkc, sort_keys=True))
    print("ZAMA=" + json.dumps(zama, sort_keys=True))

    if zkc["status"] == "READY_SIGNAL":
        if not (
            zkc["before_pump_complete"] is True
            and zkc["severe_chase"] is False
            and zkc["entry_zone"]
            and zkc["invalid_below"]
            and zkc["targets"]
        ):
            print("FAIL_ZKC_LATE_OR_INCOMPLETE_READY")
            return 2

    if zama["status"] == "READY_SIGNAL":
        if zama["lane"] != "CONTINUATION_RECLAIM":
            print("FAIL_ZAMA_WRONG_LANE")
            return 3
        if not (
            zama["before_pump_complete"] is True
            and zama["severe_chase"] is False
            and zama["entry_zone"]
            and zama["invalid_below"]
            and zama["targets"]
        ):
            print("FAIL_ZAMA_CONTINUATION_ACCEPTANCE")
            return 4

    print("PASS_ZKC_NO_LATE_FALSE_READY")
    print("PASS_ZAMA_CONTINUATION_CONTRACT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
