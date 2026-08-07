#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "path",
        nargs="?",
        default="output/hasil_historical_replay_v3_3.json",
    )
    parser.add_argument(
        "--require-target-first",
        action="store_true",
        help="Require at least one TARGET_FIRST outcome.",
    )
    args = parser.parse_args()
    path = Path(args.path)
    if not path.exists():
        raise SystemExit("FAIL_HISTORICAL_REPLAY_OUTPUT_MISSING")
    rows = json.loads(path.read_text())
    ready = [
        row for row in rows
        if row.get("historical_replay", {}).get("ready_signal_produced")
    ]
    if not ready:
        raise SystemExit("FAIL_NO_READY_SIGNAL_PRODUCED")

    target_first_count = 0
    stop_first_count = 0
    stop_then_target_count = 0
    pending_symbols: list[str] = []
    for row in ready:
        symbol = row.get("symbol")
        signal = row.get("canonical_signal", {})
        replay = row.get("historical_replay", {})
        required = {
            "entry_zone",
            "invalid_below",
            "targets",
            "anti_chase_pass",
            "before_pump_complete",
            "severe_chase",
            "replay_outcome",
            "plan_valid_until",
            "historical_checkpoint",
            "trigger_timeframe",
            "trigger_closed_at",
            "execution_provenance",
        }
        missing = sorted(required - set(signal))
        if missing:
            raise SystemExit(
                f"FAIL_READY_FIELDS_MISSING:{symbol}:{missing}"
            )

        lower, upper = signal["entry_zone"]
        invalid = signal["invalid_below"]
        tp1 = signal["targets"][0]["price"]
        if not (
            invalid
            < lower
            <= signal["entry_reference"]
            <= upper
            < tp1
        ):
            raise SystemExit(f"FAIL_READY_GEOMETRY:{symbol}")
        if (
            signal["anti_chase_pass"] is not True
            or signal["severe_chase"] is not False
        ):
            raise SystemExit(f"FAIL_SEVERE_CHASE:{symbol}")

        replay_outcome = signal["replay_outcome"].get("outcome")
        if replay_outcome == "PENDING_INCOMPLETE_WINDOW":
            pending_symbols.append(str(symbol))
            continue

        if signal["before_pump_complete"] is not True:
            raise SystemExit(
                f"FAIL_READY_NOT_BEFORE_PUMP_COMPLETE:{symbol}"
            )

        ready_at = pd.Timestamp(signal["ready_at"])
        trigger_closed_at = pd.Timestamp(signal["trigger_closed_at"])
        if trigger_closed_at > ready_at:
            raise SystemExit(
                f"FAIL_TRIGGER_CLOSE_AFTER_READY:{symbol}"
            )

        checkpoint = signal["historical_checkpoint"]
        if checkpoint.get("checkpoint_kind") == "DETECTION":
            detection_at = pd.Timestamp(signal["detection_at"])
            if ready_at != detection_at:
                raise SystemExit(
                    f"FAIL_DETECTION_READY_TIME_PARITY:{symbol}"
                )
            if trigger_closed_at > detection_at:
                raise SystemExit(
                    f"FAIL_DETECTION_TRIGGER_PARITY:{symbol}"
                )
            if checkpoint.get("ready_at_equals_detection") is not True:
                raise SystemExit(
                    f"FAIL_DETECTION_CHECKPOINT_FLAG:{symbol}"
                )

        if replay_outcome == "TARGET_FIRST":
            target_first_count += 1
        if replay_outcome == "STOP_FIRST":
            stop_first_count += 1
        recovery = signal["replay_outcome"].get(
            "stop_recovery", {}
        )
        if recovery.get("stop_then_target") is True:
            stop_then_target_count += 1
        if replay_outcome not in {
            "TARGET_FIRST",
            "STOP_FIRST",
            "FILLED_NO_EVENT",
            "PENDING_INCOMPLETE_WINDOW",
            "AMBIGUOUS_AGG_TRADES_GAP",
        }:
            raise SystemExit(
                f"FAIL_REPLAY_OUTCOME_UNKNOWN:{symbol}:{replay_outcome}"
            )
        if replay.get("trigger_interval") != signal["trigger_timeframe"]:
            raise SystemExit(
                f"FAIL_TRIGGER_INTERVAL_PARITY:{symbol}"
            )

    print(f"HISTORICAL_READY_SIGNAL_COUNT={len(ready)}")
    print(f"PENDING_WINDOW_COUNT={len(pending_symbols)}")
    if pending_symbols:
        print("PENDING_SYMBOLS=" + ",".join(pending_symbols))
        raise SystemExit(3)
    print(f"TARGET_FIRST_COUNT={target_first_count}")
    print(f"STOP_FIRST_COUNT={stop_first_count}")
    print(
        "STOP_FIRST_THEN_TARGET_COUNT="
        f"{stop_then_target_count}"
    )
    if args.require_target_first and target_first_count <= 0:
        raise SystemExit("FAIL_NO_TARGET_FIRST_OUTCOME")
    print("PASS_HISTORICAL_READY_SIGNAL_ACCEPTANCE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
