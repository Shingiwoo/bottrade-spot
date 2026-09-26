#!/usr/bin/env python3
from __future__ import annotations

"""Finalize a validated Phase-B total-40 freezer result into canonical config."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from typing import Any

MODEL = "SPOT_V4_PHASE_B_40_COHORT_FINALIZE_V1"
OUTPUT_MODEL = "SPOT_V4_PHASE_B_40_COHORT_V1"
SCHEMA_VERSION = "1.0.0"
PHASE_A = (
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT",
    "DOGEUSDT", "PEPEUSDT", "ADAUSDT", "TRXUSDT", "AVAXUSDT",
)


def digest(symbols: list[str]) -> str:
    return hashlib.sha256(("\n".join(symbols) + "\n").encode("utf-8")).hexdigest()


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def validate_freeze(payload: dict[str, Any]) -> list[dict[str, Any]]:
    if payload.get("model") != "SPOT_V4_PHASE_B_40_COHORT_FREEZE_V1":
        raise RuntimeError("FREEZE_MODEL_INVALID")
    if payload.get("status") != "PASS_PHASE_B_40_COHORT_FROZEN":
        raise RuntimeError("FREEZE_STATUS_INVALID")
    if payload.get("current_pairlist_used") is not False:
        raise RuntimeError("CURRENT_PAIRLIST_MUST_BE_FALSE")
    if payload.get("current_exchangeinfo_used") is not False:
        raise RuntimeError("CURRENT_EXCHANGEINFO_MUST_BE_FALSE")
    window = payload.get("full_audit_policy") or {}
    if window.get("start") != "2024-01-01" or window.get("end") != "2026-09-24" or int(window.get("days") or 0) != 998:
        raise RuntimeError("AUDIT_WINDOW_INVALID")
    rows = payload.get("symbols")
    if not isinstance(rows, list) or len(rows) != 40:
        raise RuntimeError("SYMBOL_COUNT_INVALID")
    symbols = [str(row.get("symbol")) for row in rows if isinstance(row, dict)]
    if len(symbols) != 40 or len(set(symbols)) != 40:
        raise RuntimeError("SYMBOL_IDENTITY_INVALID")
    if tuple(symbols[:10]) != PHASE_A:
        raise RuntimeError("PHASE_A_PREFIX_INVALID")
    memberships = [str(row.get("membership")) for row in rows]
    if memberships[:10] != ["PHASE_A_FROZEN"] * 10:
        raise RuntimeError("PHASE_A_MEMBERSHIP_INVALID")
    if memberships[10:] != ["PHASE_B_ADDITION"] * 30:
        raise RuntimeError("PHASE_B_ADDITION_MEMBERSHIP_INVALID")
    if int(payload.get("phase_a_count") or 0) != 10 or int(payload.get("phase_b_addition_count") or 0) != 30:
        raise RuntimeError("MEMBERSHIP_COUNT_INVALID")
    actual = digest(symbols)
    if payload.get("symbol_digest_sha256") != actual:
        raise RuntimeError("SYMBOL_DIGEST_MISMATCH")
    for row in rows:
        if row.get("status") != "PASS":
            raise RuntimeError(f"ROW_STATUS_INVALID:{row.get('symbol')}")
        if int(row.get("observed_days") or 0) != 998:
            raise RuntimeError(f"ROW_DAYS_INVALID:{row.get('symbol')}")
    return rows


def finalize(payload: dict[str, Any], *, source_git_sha: str) -> dict[str, Any]:
    rows = validate_freeze(payload)
    symbols = [row["symbol"] for row in rows]
    config_rows = []
    for row in rows:
        item = {
            "rank": int(row["phase_b_rank"]),
            "symbol": row["symbol"],
            "membership": row["membership"],
            "median_daily_quote_volume_usdt": float(row["median_daily_quote_volume_usdt"]),
            "observed_days": int(row["observed_days"]),
        }
        if "full_audit_liquidity_rank" in row:
            item["full_audit_liquidity_rank"] = int(row["full_audit_liquidity_rank"])
        config_rows.append(item)
    return {
        "model": OUTPUT_MODEL,
        "schema_version": SCHEMA_VERSION,
        "phase": "PHASE_B_TOTAL40",
        "status": "FROZEN",
        "source_git_sha": source_git_sha,
        "source_freeze_model": payload["model"],
        "source_freeze_created_at": payload.get("created_at"),
        "source_policy": payload["source_policy"],
        "current_pairlist_used": False,
        "current_exchangeinfo_used": False,
        "audit_window": {
            "start": "2024-01-01",
            "end": "2026-09-24",
            "days": 998,
        },
        "selection_policy": payload["selection_policy"],
        "prefilter_policy": payload["prefilter_policy"],
        "selection_metric": "MEDIAN_DAILY_QUOTE_VOLUME_USDT",
        "target_total": 40,
        "phase_a_frozen_count": 10,
        "phase_b_addition_count": 30,
        "symbol_digest_sha256": digest(symbols),
        "symbols": config_rows,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--freeze", type=Path, required=True)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--source-git-sha", required=True)
    args = p.parse_args()
    payload = json.loads(args.freeze.read_text(encoding="utf-8"))
    config = finalize(payload, source_git_sha=args.source_git_sha)
    atomic_json(args.output, config)
    print(json.dumps({
        "model": MODEL,
        "status": "PASS_PHASE_B_40_CANONICAL_CONFIG_FINALIZED",
        "target_total": config["target_total"],
        "symbol_digest_sha256": config["symbol_digest_sha256"],
        "output": str(args.output),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
