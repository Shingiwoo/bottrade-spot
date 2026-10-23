"""Manually invoked, read-only owner-attestation probe for G1B core.

This is not a quota publisher or market sender. It intentionally never opens
a Binance connection and never creates a quota ledger or policy file.
"""
from __future__ import annotations
from datetime import datetime, timezone
import json
import os
from pathlib import Path

from screener_v33.spot_v4.s8_real_ip_governor_core_v1 import (
    GovernorDenied, LockedIPGovernor, load_policy,
)

MODEL = "SPOT_V4_G1B_REAL_IP_OWNER_PREFLIGHT_V1"
EXPECTED_UID = 977
ATTESTATION = Path("/etc/bottrade-spot/spot_v4_s8_global_ip_owners_attestation_v1.json")
ROOT = Path("/var/lib/bottrade-spot-s8/g1b-real-ip-governor-v1")


def assess() -> dict:
    result = {
        "model": MODEL,
        "evaluated_at_utc": datetime.now(timezone.utc).isoformat(),
        "mode": "READ_ONLY",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "process_uid": os.geteuid(),
        "expected_uid": EXPECTED_UID,
        "live_ip_admission": False,
        "all_senders_wired": False,
        "market_requests": 0,
        "state_mutations": 0,
        "trading_mutations": 0,
        "status": "HOLD_UNATTESTED",
    }
    if os.geteuid() != EXPECTED_UID or os.getegid() != 971:
        result["status"] = "BLOCK_WRONG_OWNER_UID"
        return result
    try:
        load_policy(ATTESTATION, expected_uid=0)
    except (OSError, GovernorDenied):
        result["status"] = "HOLD_COMPLETE_OWNER_ATTESTATION_MISSING"
        return result
    try:
        g = LockedIPGovernor(ROOT, ATTESTATION, owner_uid=EXPECTED_UID)
        g._read()
    except (OSError, GovernorDenied, ValueError):
        result["status"] = "HOLD_SHARED_IP_LEDGER_UNINITIALIZED"
        return result
    # Even with local files present, proof of routing *every* real outbound
    # request through the governor is external to this read-only probe.
    result["status"] = "HOLD_BROKER_SENDERS_NOT_WIRED"
    return result


def main() -> int:
    value = assess()
    print(json.dumps(value, sort_keys=True, separators=(",", ":")), flush=True)
    return 0 if value["status"].startswith("HOLD_") else 4


if __name__ == "__main__":
    raise SystemExit(main())
