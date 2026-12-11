#!/usr/bin/env python3
"""H5 kill switch and circuit breaker for local ledger operations.

The breaker freezes all mutating runner commands after three consecutive
failures. Freeze state is a JSON file; the only writers are ``freeze``,
``unfreeze`` (operator), and ``record-failure`` (automatic at 3).

Usage::

    ledger_ops_kill_switch.py --state /path/freeze.json status
    ledger_ops_kill_switch.py --state /path/freeze.json record-failure --label scrub
    ledger_ops_kill_switch.py --state /path/freeze.json record-success
    ledger_ops_kill_switch.py --state /path/freeze.json freeze --reason "..."
    ledger_ops_kill_switch.py --state /path/freeze.json unfreeze

Exit codes: 0 ok, 1 frozen/refused, 2 usage/state error.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
from pathlib import Path

MODEL = "SPOT_V4_LEDGER_OPS_KILL_SWITCH_V1"
FAILURE_THRESHOLD = 3


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def read_state(path: Path) -> dict:
    try:
        document = json.loads(path.read_text())
        if not isinstance(document, dict):
            raise ValueError("state is not an object")
        return document
    except FileNotFoundError:
        return {"model": MODEL, "frozen": False, "consecutive_failures": 0,
                "failures": [], "updated_at": _now()}
    except (OSError, ValueError):
        return {"model": MODEL, "frozen": False, "consecutive_failures": 0,
                "failures": [], "updated_at": _now(),
                "state_error": "UNREADABLE_RESET"}


def write_state(path: Path, document: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(document, sort_keys=True, indent=2))
    temporary.chmod(0o600)
    temporary.replace(path)


def is_frozen(path: Path) -> bool:
    return bool(read_state(path).get("frozen"))


def record_failure(path: Path, label: str) -> dict:
    state = read_state(path)
    if state.get("frozen"):
        return state
    count = int(state.get("consecutive_failures", 0)) + 1
    state["consecutive_failures"] = count
    state.setdefault("failures", []).append({"at": _now(), "label": label})
    state["failures"] = state["failures"][-FAILURE_THRESHOLD:]
    state["updated_at"] = _now()
    if count >= FAILURE_THRESHOLD:
        state["frozen"] = True
        state["frozen_at"] = _now()
        state["reason"] = f"CIRCUIT_BREAKER:{count}_CONSECUTIVE_FAILURES"
    write_state(path, state)
    return state


def record_success(path: Path) -> dict:
    state = read_state(path)
    state["consecutive_failures"] = 0
    state["failures"] = []
    state["last_success_at"] = _now()
    state["updated_at"] = _now()
    write_state(path, state)
    return state


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--state", required=True, type=Path)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    failure = sub.add_parser("record-failure")
    failure.add_argument("--label", default="unknown")
    sub.add_parser("record-success")
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--reason", default="OPERATOR_FREEZE")
    sub.add_parser("unfreeze")
    args = parser.parse_args(argv)

    state = read_state(args.state)
    if args.command == "status":
        print(json.dumps(state, sort_keys=True))
        return 1 if state.get("frozen") else 0
    if args.command == "record-failure":
        state = record_failure(args.state, args.label)
        print(json.dumps(state, sort_keys=True))
        return 1 if state.get("frozen") else 0
    if args.command == "record-success":
        print(json.dumps(record_success(args.state), sort_keys=True))
        return 0
    if args.command == "freeze":
        state.update({"frozen": True, "frozen_at": _now(),
                      "reason": args.reason, "updated_at": _now()})
        write_state(args.state, state)
        print(json.dumps(state, sort_keys=True))
        return 1
    state.update({"frozen": False, "reason": None, "frozen_at": None,
                  "consecutive_failures": 0, "failures": [],
                  "unfrozen_at": _now(), "updated_at": _now()})
    write_state(args.state, state)
    print(json.dumps(state, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
