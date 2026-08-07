#!/usr/bin/env python3
from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.pre_pump_structure import evaluate_pre_pump_structure


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--fixture",
        type=Path,
        default=ROOT / "COTI_PRE_PUMP_CONTROL_V3332.json",
    )
    args = parser.parse_args()
    payload = json.loads(args.fixture.read_text(encoding="utf-8"))
    expected = payload["expected"]

    decision = evaluate_pre_pump_structure(
        current_price=float(payload["current_price"]),
        features=payload["features"],
        smc=payload["smc"],
        support_resistance=payload["support_resistance"],
    )
    failures: list[str] = []
    for key in ("eligible", "mode", "status", "trigger_reference"):
        if decision.get(key) != expected.get(key):
            failures.append(f"{key}:actual={decision.get(key)!r}:expected={expected.get(key)!r}")

    bearish = copy.deepcopy(payload["smc"])
    bearish["production_confluence"] = False
    bearish["ready_direction_gate"] = {
        "passed": False,
        "conflicts": ["LATEST_INTERNAL_BREAK_BEARISH"],
    }
    bearish["internal_execution"]["bias"] = "BEARISH"
    bearish["internal_execution"]["last_event"] = {
        "direction": "BEARISH",
        "kind": "CHOCH",
        "level": 0.00781,
        "event_at": "2026-07-27T18:39:59.999000+00:00",
        "close": 0.00778,
    }
    bearish_decision = evaluate_pre_pump_structure(
        current_price=float(payload["current_price"]),
        features=payload["features"],
        smc=bearish,
        support_resistance=payload["support_resistance"],
    )
    if bearish_decision.get("eligible") or "LATEST_INTERNAL_BREAK_BEARISH" not in bearish_decision.get("blockers", []):
        failures.append("bearish_internal_control_not_rejected")

    post_pump_features = copy.deepcopy(payload["features"])
    post_pump_features["recent_impulse_phase"] = {
        "phase": "POST_PUMP_RETRACE",
        "episode_active": True,
    }
    post_pump = evaluate_pre_pump_structure(
        current_price=0.01132,
        features=post_pump_features,
        smc=payload["smc"],
        support_resistance=payload["support_resistance"],
    )
    if post_pump.get("eligible") or "POST_PUMP_RETRACE_REQUIRES_REARM" not in post_pump.get("blockers", []):
        failures.append("post_pump_control_not_rejected")

    output = {
        "control_id": payload["control_id"],
        "decision": decision,
        "bearish_internal_control": bearish_decision,
        "post_pump_control": post_pump,
        "failure_count": len(failures),
        "failures": failures,
    }
    print(json.dumps(output, indent=2, ensure_ascii=False))
    if failures:
        print("FAIL_COTI_PRE_PUMP_V3332")
        return 20
    print("COTI_PRE_PUMP_PROMOTION=PASS")
    print("COTI_BEARISH_INTERNAL_REJECTION=PASS")
    print("COTI_POST_PUMP_REARM_GUARD=PASS")
    print("PASS_COTI_PRE_PUMP_CONTROL_V3332")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
