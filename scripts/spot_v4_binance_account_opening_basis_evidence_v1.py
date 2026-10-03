#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33.spot_v4.binance_account_current_snapshot_v1 import AccountSnapshotError
from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    CredentialConfigurationError,
    load_credentials_from_env,
)
from screener_v33.spot_v4.binance_account_opening_basis_evidence_v1 import (
    MODEL,
    SCHEMA_VERSION,
    OpeningBasisEvidenceError,
    build_opening_basis_evidence,
)
from screener_v33.spot_v4.binance_account_trade_fill_ledger_v1 import TradeFillLedgerError

ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research")
DEFAULT_A40 = ROOT / "spot_v4_binance_account_accounting_reconciliation_gate_v1/latest.json"
DEFAULT_A32 = ROOT / "spot_v4_binance_account_trade_fill_ledger_v1/latest.json"
DEFAULT_OUTPUT = ROOT / "spot_v4_binance_account_opening_basis_evidence_v1/latest.json"


def _load_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise OpeningBasisEvidenceError(f"{label}_MISSING:{path}") from exc
    except Exception as exc:
        raise OpeningBasisEvidenceError(f"{label}_INVALID_JSON:{path}") from exc
    if not isinstance(value, dict):
        raise OpeningBasisEvidenceError(f"{label}_NOT_OBJECT:{path}")
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--a4-0-artifact", type=Path, default=DEFAULT_A40)
    parser.add_argument("--a3-2-artifact", type=Path, default=DEFAULT_A32)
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
        result = build_opening_basis_evidence(
            credentials,
            a40_payload=_load_json(args.a4_0_artifact, "A4_0_ARTIFACT"),
            a32_payload=_load_json(args.a3_2_artifact, "A3_2_ARTIFACT"),
        )
    except (OpeningBasisEvidenceError, TradeFillLedgerError, AccountSnapshotError) as exc:
        result = {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "FAIL_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE",
            "error": str(exc),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "realized_pnl_computation_enabled": False,
            "live_order_change": False,
        }
        rc = 7
    else:
        rc = 0 if result.get("status") == "PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE" else 8

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    print(json.dumps({
        "model": result.get("model"),
        "schema_version": result.get("schema_version"),
        "status": result.get("status"),
        "target_asset_count": result.get("target_asset_count"),
        "target_symbol_count": result.get("target_symbol_count"),
        "older_trade_event_count": result.get("older_trade_event_count"),
        "prefix_coverage_complete_symbol_count": result.get(
            "prefix_coverage_complete_symbol_count"
        ),
        "prefix_coverage_incomplete_symbol_count": result.get(
            "prefix_coverage_incomplete_symbol_count"
        ),
        "trade_request_count": result.get("trade_request_count"),
        "evidence_status_counts": result.get("evidence_status_counts"),
        "overall_completeness": result.get("overall_completeness"),
        "realized_pnl_ready": result.get("realized_pnl_ready"),
        "decision_authority": result.get("decision_authority"),
        "execution_effect": result.get("execution_effect"),
    }, indent=2, sort_keys=True))
    print(f"OUTPUT={args.output}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
