#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.pre_pump_structure import evaluate_pre_pump_structure
from screener_v33.signals import _pre_pump_risk_geometry



def smc(zone: str) -> dict:
    event = {"direction": "BULLISH", "kind": "BOS", "level": 1.0}
    return {
        "execution_readiness_score": 5,
        "warnings": ["PREMIUM_ZONE"] if zone == "PREMIUM" else [],
        "dealing_range": {"zone": zone},
        "setup_structure": {
            "fresh_bullish_choch_then_bos": True,
            "bias": "BULLISH",
            "bullish_bos_after_choch": event,
            "last_event": event,
        },
        "internal_execution": {"last_event": event},
        "ready_direction_gate": {"passed": True},
    }


def sr(bottom: float, top: float, *, mature: bool, room: float = 6.0) -> dict:
    candidate = {
        "zone_id": "1h:SUPPORT:ROLE_REVERSAL:control",
        "bottom": bottom,
        "top": top,
        "timeframe": "1h",
        "method": "ROLE_REVERSAL",
        "maturity_pass": mature,
    }
    return {
        "nearest_support": candidate if mature else None,
        "nearest_support_candidate": candidate,
        "support_maturity_gate_pass": mature,
        "nearest_resistance": {"zone_id": "4h:R", "bottom": 1.1, "top": 1.11},
        "nearest_resistance_room_pct": room,
        "room_gate_pass": room >= 4.0,
        "by_timeframe": {"1h": {"atr": max(bottom * 0.005, 0.00001)}},
    }


def main() -> int:
    controls = json.loads((ROOT / "QUALITY_REARM_CONTROLS_V3333.json").read_text())["controls"]
    ff = controls["FFUSDT_IMMATURE_ROLE_REVERSAL"]
    ff_result = evaluate_pre_pump_structure(
        current_price=ff["price"],
        features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}, "gainer_persistence": {"consecutive_scans": 2}},
        smc=smc("DISCOUNT"),
        support_resistance=sr(ff["support_bottom"], ff["support_top"], mature=False),
    )
    assert ff_result["status"] == ff["expected_status"], ff_result

    lqty = controls["LQTYUSDT_PREMIUM"]
    lqty_result = evaluate_pre_pump_structure(
        current_price=lqty["price"],
        features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}, "gainer_persistence": {"consecutive_scans": 2}},
        smc=smc("PREMIUM"),
        support_resistance=sr(lqty["support_bottom"], lqty["support_top"], mature=True),
    )
    assert lqty_result["status"] == lqty["expected_status"], lqty_result

    control = controls["MATURE_DISCOUNT_PERSISTENT"]
    mature_result = evaluate_pre_pump_structure(
        current_price=control["price"],
        features={"recent_impulse_phase": {"phase": "NO_RECENT_IMPULSE"}, "gainer_persistence": {"consecutive_scans": control["consecutive_scans"]}},
        smc=smc("DISCOUNT"),
        support_resistance=sr(1.0, 1.01, mature=True, room=control["room_pct"]),
    )
    assert mature_result["status"] == control["expected_status"], mature_result

    ff_geometry = _pre_pump_risk_geometry(
        mode="PRE_PUMP_STRUCTURE_ARMED",
        entry=0.06547,
        lower=0.06514265,
        original_invalid=0.06512012,
        spread=0.00001,
        support_resistance=sr(ff["support_bottom"], ff["support_top"], mature=True),
    )
    assert ff_geometry["passed"], ff_geometry
    assert ff_geometry["recommended_invalid"] < ff["support_bottom"]
    assert ff_geometry["stop_from_entry_low_pct"] >= 0.2

    print("FFUSDT_IMMATURE_ROLE_REVERSAL=WAIT_RETEST")
    print("LQTYUSDT_PREMIUM=WAIT_RETEST")
    print("MATURE_DISCOUNT_PERSISTENT=WAIT_TRIGGER")
    print(f"FFUSDT_REBUILT_INVALID={ff_geometry['recommended_invalid']}")
    print("PASS_QUALITY_REARM_CONTROLS_V3333")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
