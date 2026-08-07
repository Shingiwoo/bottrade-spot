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
        print("USAGE: validate_missed_movers_v3328.py <artifact.json>")
        return 10
    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"FAIL_ARTIFACT_MISSING={path}")
        return 10
    payload = json.loads(path.read_text(encoding="utf-8"))
    cases = payload.get("spot_cases", [])
    by_symbol = {item.get("symbol"): item for item in cases}
    failures: list[str] = []
    missing = REQUIRED_SPOT - set(by_symbol)
    if missing:
        failures.append("MISSING_SPOT_CASES=" + ",".join(sorted(missing)))
    for symbol in sorted(REQUIRED_SPOT & set(by_symbol)):
        item = by_symbol[symbol]
        if item.get("error"):
            failures.append(f"{symbol}:ERROR={item['error']}")
            continue
        parity = item.get("ranking_parity", {})
        for field in (
            "available", "passed", "reason", "screenshot_change_pct",
            "screenshot_price", "reference_target_at",
        ):
            if field not in parity:
                failures.append(
                    f"{symbol}:RANKING_PARITY_FIELD_MISSING={field}"
                )
        checkpoints = item.get("checkpoints", [])
        summary = item.get("summary", {})
        for field in (
            "first_main_candidate_at",
            "first_pump_candidate_at",
            "first_ready_at",
            "ready_before_first_4pct_touch",
        ):
            if field not in summary:
                failures.append(f"{symbol}:SUMMARY_FIELD_MISSING={field}")
        if parity.get("passed"):
            expansion = item.get("expansion_evidence", {})
            if not expansion.get("available"):
                failures.append(f"{symbol}:EXPANSION_EVIDENCE_MISSING")
            if int(item.get("adaptive_checkpoint_count", 0)) < 4:
                failures.append(
                    f"{symbol}:ADAPTIVE_CHECKPOINTS_INSUFFICIENT"
                )
            if not checkpoints:
                failures.append(f"{symbol}:CHECKPOINT_RECORDS_MISSING")
            elif all(record.get("error") for record in checkpoints):
                failures.append(f"{symbol}:ALL_CHECKPOINTS_ERROR")
            if item.get("strategy_replay_skipped"):
                failures.append(
                    f"{symbol}:PARITY_PASS_BUT_REPLAY_SKIPPED"
                )
        else:
            if not item.get("strategy_replay_skipped"):
                failures.append(
                    f"{symbol}:PARITY_FAIL_BUT_REPLAY_EXECUTED"
                )
            if checkpoints:
                failures.append(
                    f"{symbol}:PARITY_FAIL_HAS_CHECKPOINTS"
                )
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
    parity_pass = sum(
        1 for item in cases
        if item.get("ranking_parity", {}).get("passed")
    )
    parity_fail = len(cases) - parity_pass
    replayed = sum(
        1 for item in cases
        if not item.get("strategy_replay_skipped", False)
    )
    threshold_reached = sum(
        1 for item in cases
        if item.get("expansion_evidence", {}).get("threshold_reached")
    )
    ready_before = sum(
        1 for item in cases
        if item.get("summary", {}).get("ready_before_first_4pct_touch")
    )
    print(f"MISSED_MOVER_SPOT_TOTAL={len(cases)}")
    print(f"MISSED_MOVER_RANKING_PARITY_PASS={parity_pass}")
    print(f"MISSED_MOVER_RANKING_PARITY_FAIL={parity_fail}")
    print(f"MISSED_MOVER_STRATEGY_REPLAYED={replayed}")
    print(f"MISSED_MOVER_EXPANSION_FOUND={threshold_reached}")
    print(f"MISSED_MOVER_READY_BEFORE_4PCT={ready_before}")
    print("NON_SPOT_SCREENSHOT_TOTAL=7")
    print("PASS_MISSED_MOVER_EXACT_RANKING_RECONSTRUCTION_CONTRACT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
