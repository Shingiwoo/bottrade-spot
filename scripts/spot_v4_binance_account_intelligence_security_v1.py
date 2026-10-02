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
    build_config_only_snapshot,
    load_credentials_from_env,
    verify_live_permission_contract,
)

DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_binance_account_intelligence_security_v1/latest.json"
)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--check-config-only",
        action="store_true",
        help="Report sanitized credential configuration only; performs no network request.",
    )
    args = parser.parse_args()

    if args.check_config_only:
        result = build_config_only_snapshot()
        exit_code = 0
    else:
        try:
            credentials = load_credentials_from_env()
        except CredentialConfigurationError:
            result = build_config_only_snapshot()
            exit_code = 2
        else:
            if credentials is None:
                result = build_config_only_snapshot()
                exit_code = 3
            else:
                result = verify_live_permission_contract(credentials)
                exit_code = (
                    0
                    if result.get("status") == "PASS_A1_READ_ONLY_CONNECTION"
                    else 4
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
