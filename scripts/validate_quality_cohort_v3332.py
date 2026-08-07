#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

POSITIVE_CONTROLS = {"MIRAUSDT", "MITOUSDT"}
NEGATIVE_CONTROLS = {
    "ADAUSDT", "OPUSDT", "LINKUSDT",
    "CTSIUSDT", "EDUUSDT", "CELRUSDT",
}


def load_records(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, list):
        raise ValueError(f"artifact must contain a list: {path}")
    return [item for item in payload if isinstance(item, dict)]


def positive_pass(records: list[dict[str, Any]]) -> bool:
    for record in records:
        if record.get("status") != "READY_SIGNAL":
            continue
        signal = record.get("canonical_signal", {})
        replay = signal.get("replay_outcome", {})
        if (
            replay.get("outcome") == "TARGET_FIRST"
            and signal.get("before_pump_complete") is True
            and signal.get("severe_chase") is False
        ):
            return True
    return False


def negative_rejected(records: list[dict[str, Any]]) -> bool:
    return not any(
        record.get("status") == "READY_SIGNAL"
        for record in records
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--root",
        default=".",
        help="Package root containing acceptance_v3332_<SYMBOL> directories.",
    )
    args = parser.parse_args()
    root = Path(args.root)
    failures: list[str] = []
    positive_count = 0
    negative_count = 0

    for symbol in sorted(POSITIVE_CONTROLS):
        path = root / f"acceptance_v3332_{symbol}" / "hasil_historical_replay_v3_3.json"
        try:
            records = load_records(path)
        except Exception as exc:
            failures.append(f"{symbol}:ARTIFACT={type(exc).__name__}:{exc}")
            continue
        if positive_pass(records):
            positive_count += 1
            print(f"QUALITY_POSITIVE={symbol}:PASS_TARGET_FIRST")
        else:
            failures.append(f"{symbol}:POSITIVE_CONTROL_NOT_TARGET_FIRST")

    for symbol in sorted(NEGATIVE_CONTROLS):
        path = root / f"acceptance_v3332_{symbol}" / "hasil_historical_replay_v3_3.json"
        try:
            records = load_records(path)
        except Exception as exc:
            failures.append(f"{symbol}:ARTIFACT={type(exc).__name__}:{exc}")
            continue
        if negative_rejected(records):
            negative_count += 1
            print(f"QUALITY_NEGATIVE={symbol}:PASS_NO_READY")
        else:
            ready = [
                record.get("canonical_signal", {}).get("ready_at")
                for record in records
                if record.get("status") == "READY_SIGNAL"
            ]
            failures.append(f"{symbol}:LATE_READY_STILL_PRESENT={ready}")

    print(f"QUALITY_POSITIVE_PASS={positive_count}/{len(POSITIVE_CONTROLS)}")
    print(f"QUALITY_NEGATIVE_REJECT_PASS={negative_count}/{len(NEGATIVE_CONTROLS)}")
    if failures:
        for failure in failures:
            print("FAIL_" + failure)
        print(f"QUALITY_COHORT_FAILURE_COUNT={len(failures)}")
        return 20
    print("PASS_V3332_FULL_QUALITY_COHORT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
