"""Read-only S8 Micro UID980 readiness probe.

This is an operational *negative* admission gate, not a producer and not a
market-data client. Never makes network requests, mutates state or starts a
child. It may run without a Micro socket and returns HOLD rather than READY.
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import stat

from scripts.ops.spot_v4_s8_micro_delegated_worker_v1 import (
    MICRO_UID, STATE, SOCKET, identity_passed, root_owned_release,
    protected_state_passed, micro_socket_passed,
)

MODEL = "SPOT_V4_S8_MICRO_OWNER_PREFLIGHT_V1"
MAX_LAST_SNAPSHOT_BYTES = 2 * 1024 * 1024


def assessed_state(now: datetime | None = None, *, root: Path | None = None) -> dict:
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        raise ValueError("UTC-aware clock required")
    base = root if root is not None else Path(
        os.environ.get("SPOT_V4_S8_TRUSTED_CODE_ROOT", "")
    )
    result = {
        "model": MODEL,
        "evaluated_at_utc": current.astimezone(timezone.utc).isoformat(),
        "owner_uid": os.geteuid(),
        "expected_uid": MICRO_UID,
        "mode": "READ_ONLY_FAIL_CLOSED",
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "new_market_requests": 0,
        "state_mutations": 0,
        "trading_mutations": 0,
        "producer_admitted": False,
        "global_ip_budget_attested": False,
        "status": "HOLD_UNKNOWN",
    }
    if not identity_passed(os.geteuid(), os.getegid(), tuple(os.getgroups())):
        result["status"] = "BLOCK_WRONG_UID"
        return result
    if not root_owned_release(base):
        result["status"] = "BLOCK_RELEASE_UNTRUSTED"
        return result
    if not protected_state_passed():
        result["status"] = "BLOCK_MICRO_STATE_UNTRUSTED"
        return result
    if not micro_socket_passed():
        result["status"] = "HOLD_MICRO_BROKER_NOT_APPROVED"
        return result

    # A socket alone NEVER enables the producer. The real-IP budget gate is
    # not available in production, so no market client/child is invoked.
    result["status"] = "HOLD_GLOBAL_IP_GOVERNOR_NOT_ATTESTED"
    return result


def main() -> int:
    data = assessed_state()
    print(json.dumps(data, sort_keys=True, separators=(",", ":")), flush=True)
    return 0 if data["status"].startswith("HOLD_") else 4


if __name__ == "__main__":
    raise SystemExit(main())
