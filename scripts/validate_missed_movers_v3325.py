#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path
import sys

REQUIRED_SPOT = {
    "ESPUSDT", "PUMPUSDT", "CUSDT", "SIGNUSDT", "AEVOUSDT",
    "KITEUSDT", "GUNUSDT", "TOWNSUSDT", "MAVUSDT",
}
REQUIRED_NON_SPOT = {
    "YALAUSDT", "ATHUSDT", "STBLUSDT", "RIVERUSDT",
    "TAGUSDT", "ROAMUSDT", "LABUSDT",
}


def main() -> int:
    if len(sys.argv) != 2:
        print("USAGE: validate_missed_movers_v3325.py <artifact.json>")
        return 10
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"FAIL_ARTIFACT_MISSING={path}")
        return 10
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload.get("spot_cases", [])
    by_symbol = {item.get("symbol"): item for item in cases}
    failures = []
    missing = REQUIRED_SPOT - set(by_symbol)
    if missing:
        failures.append("MISSING_SPOT_CASES=" + ",".join(sorted(missing)))
    for symbol in sorted(REQUIRED_SPOT & set(by_symbol)):
        item = by_symbol[symbol]
        if item.get("error"):
            failures.append(f"{symbol}:ERROR={item['error']}")
            continue
        main = item.get("main_diagnostic", {})
        pump = item.get("pump_diagnostic", {})
        future = item.get("future_evidence", {})
        if not main.get("status"):
            failures.append(f"{symbol}:MAIN_DIAGNOSTIC_MISSING")
        if not pump.get("status"):
            failures.append(f"{symbol}:PUMP_DIAGNOSTIC_MISSING")
        if not future.get("available"):
            failures.append(f"{symbol}:FUTURE_EVIDENCE_MISSING")
    non_spot = set(payload.get("non_spot_screenshot_symbols", {}))
    missing_non_spot = REQUIRED_NON_SPOT - non_spot
    if missing_non_spot:
        failures.append(
            "MISSING_NON_SPOT_CLASSIFICATION="
            + ",".join(sorted(missing_non_spot))
        )
    if failures:
        for failure in failures:
            print("FAIL_" + failure)
        print(f"FAILURE_COUNT={len(failures)}")
        return 20
    reached = sum(
        1 for item in cases
        if float(item.get("future_evidence", {}).get(
            "max_future_gain_pct", -999
        )) >= 4.0
    )
    print(f"MISSED_MOVER_SPOT_TOTAL={len(cases)}")
    print(f"MISSED_MOVER_4PCT_COUNT={reached}")
    print("NON_SPOT_SCREENSHOT_TOTAL=7")
    print("PASS_MISSED_MOVER_FORENSICS_CONTRACT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
