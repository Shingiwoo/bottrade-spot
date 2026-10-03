#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from screener_v33.spot_v4.binance_account_accounting_reconciliation_gate_v1 import (
    AccountingReconciliationError,
    build_accounting_reconciliation_gate,
)

ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research")
DEFAULT_A2 = ROOT / "spot_v4_binance_account_current_snapshot_v1/latest.json"
DEFAULT_A31 = ROOT / "spot_v4_binance_account_cashflow_ledger_v1/latest.json"
DEFAULT_A32 = ROOT / "spot_v4_binance_account_trade_fill_ledger_v1/latest.json"
DEFAULT_OUTPUT = ROOT / "spot_v4_binance_account_accounting_reconciliation_gate_v1/latest.json"


def load_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise AccountingReconciliationError(f"{label}_MISSING:{path}") from exc
    except Exception as exc:
        raise AccountingReconciliationError(f"{label}_INVALID_JSON:{path}") from exc
    if not isinstance(value, dict):
        raise AccountingReconciliationError(f"{label}_NOT_OBJECT:{path}")
    return value


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--a2-artifact", type=Path, default=DEFAULT_A2)
    parser.add_argument("--a3-1-artifact", type=Path, default=DEFAULT_A31)
    parser.add_argument("--a3-2-artifact", type=Path, default=DEFAULT_A32)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    try:
        result = build_accounting_reconciliation_gate(
            a2_payload=load_json(args.a2_artifact, "A2_ARTIFACT"),
            a31_payload=load_json(args.a3_1_artifact, "A3_1_ARTIFACT"),
            a32_payload=load_json(args.a3_2_artifact, "A3_2_ARTIFACT"),
        )
        rc = 0
    except AccountingReconciliationError as exc:
        result = {
            "model": "SPOT_V4_BINANCE_ACCOUNT_ACCOUNTING_RECONCILIATION_GATE_V1",
            "schema_version": "1.0.0",
            "status": "FAIL_A4_0_ACCOUNTING_RECONCILIATION_GATE",
            "error": str(exc),
            "decision_authority": "NONE",
            "execution_effect": "NONE",
            "realized_pnl_computation_enabled": False,
            "live_order_change": False,
        }
        rc = 7

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    agg = result.get("aggregate")
    classes = agg.get("classification_counts", {}) if isinstance(agg, dict) else {}
    print(json.dumps({
        "model": result.get("model"),
        "schema_version": result.get("schema_version"),
        "status": result.get("status"),
        "overall_completeness": result.get("overall_completeness"),
        "realized_pnl_ready": result.get("realized_pnl_ready"),
        "realized_pnl_ready_asset_count": result.get("realized_pnl_ready_asset_count"),
        "asset_count_with_fills": agg.get("asset_count_with_fills") if isinstance(agg, dict) else None,
        "fill_count": agg.get("fill_count") if isinstance(agg, dict) else None,
        "classification_counts": classes,
        "nontrade_flow_coverage": result.get("nontrade_flow_coverage"),
        "decision_authority": result.get("decision_authority"),
        "execution_effect": result.get("execution_effect"),
    }, indent=2, sort_keys=True))
    print(f"OUTPUT={args.output}")
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
