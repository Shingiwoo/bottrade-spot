#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    CredentialConfigurationError,
    load_credentials_from_env,
)
from screener_v33.spot_v4.binance_account_current_snapshot_v1 import (
    AccountSnapshotError,
    build_current_snapshot,
)

DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_binance_account_current_snapshot_v1/latest.json"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    try:
        credentials = load_credentials_from_env()
    except CredentialConfigurationError as exc:
        print(f"ERROR={exc}", file=sys.stderr)
        return 2

    if credentials is None:
        print("ERROR=ACCOUNT_INTELLIGENCE_CREDENTIALS_NOT_CONFIGURED", file=sys.stderr)
        return 3

    try:
        result = build_current_snapshot(credentials)
    except AccountSnapshotError as exc:
        result = {
            "model": "SPOT_V4_BINANCE_ACCOUNT_CURRENT_SNAPSHOT_V1",
            "schema_version": "1.1.0",
            "status": "FAIL_A2_CURRENT_SPOT_SNAPSHOT",
            "error": str(exc),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "order_create": "FORBIDDEN",
            "order_cancel": "FORBIDDEN",
            "transfer": "FORBIDDEN",
            "withdraw": "FORBIDDEN",
            "be_mutation": False,
            "live_order_change": False,
        }
        exit_code = 4
    else:
        exit_code = (
            0
            if result["status"] == "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV"
            else 5
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    print(f"OUTPUT={args.output}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
