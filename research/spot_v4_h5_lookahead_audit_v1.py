#!/usr/bin/env python3
from __future__ import annotations

"""H5 lookahead audit for H4 historical causal replay.

At a frozen historical decision timestamp t, compare:
  A. normal H2.3 history + logical as_of=t truncation
  B. a separately materialized H2.3 market-data root whose last candle <= t

Both runs start from the exact same causal checkpoint immediately before t and
execute the unchanged H4 replay pipeline for t only.
"""

import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_H5_LOOKAHEAD_AUDIT_V1"
SCHEMA_VERSION = "1.1.0"
PHASE_A = "PHASE_A_TOP10"
PHASE_B = "PHASE_B_TOTAL40"
SUPPORTED_PHASES = {PHASE_A, PHASE_B}
DECISION_AUTHORITY = "NONE"
EXECUTION_EFFECT = "NONE"

DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
DEFAULT_H3_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_h3_historical_universe_v1/full_phase_a"
)
DEFAULT_OUTPUT_ROOT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_h5_lookahead_audit_v1"
)
DEFAULT_SYMBOLS = (
    "BTCUSDT", "ETHUSDT", "SOLUSDT", "XRPUSDT", "BNBUSDT",
    "DOGEUSDT", "PEPEUSDT", "ADAUSDT", "TRXUSDT", "AVAXUSDT",
)
INTERVALS = ("5m", "15m")
TAIL_ROWS = 256


def _load_h3_contract(root: Path) -> dict[str, Any]:
    manifest_path = Path(root) / "manifest.json"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"H5_H3_MANIFEST_MISSING:{manifest_path}")
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    phase = str(payload.get("phase") or "")
    if phase not in SUPPORTED_PHASES:
        raise ValueError(f"H5_H3_PHASE_UNSUPPORTED:{phase}")

    if phase == PHASE_A:
        if payload.get("status") != "PASS":
            raise ValueError("H5_H3_PHASE_A_NOT_PASS")
        symbols = tuple(payload.get("symbols") or DEFAULT_SYMBOLS)
        if len(symbols) != 10:
            raise ValueError("H5_H3_PHASE_A_SYMBOL_COUNT")
    else:
        if payload.get("status") != "PASS_PHASE_B_H3_COMPLETE":
            raise ValueError("H5_H3_PHASE_B_NOT_COMPLETE")
        symbols = tuple(str(x) for x in (payload.get("symbols") or []))
        if int(payload.get("symbol_count") or 0) != 40 or len(symbols) != 40:
            raise ValueError("H5_H3_PHASE_B_SYMBOL_COUNT")
        if payload.get("current_pairlist_used") is not False:
            raise ValueError("H5_H3_PHASE_B_CURRENT_PAIRLIST_USED")
        if payload.get("current_exchangeinfo_used") is not False:
            raise ValueError("H5_H3_PHASE_B_CURRENT_EXCHANGEINFO_USED")
        if payload.get("full_market_parity") is not False:
            raise ValueError("H5_H3_PHASE_B_PARITY_INVALID")

    return {
        "manifest": payload,
        "manifest_path": str(manifest_path),
        "phase": phase,
        "symbols": symbols,
        "cohort_digest_sha256": payload.get("cohort_symbol_digest_sha256"),
    }

STAGE_PATHS = {
    "feature_snapshot": ("lane_strategy_profile_research", "facts_snapshot"),
    "discovery": ("discovery",),
    "opportunity": ("opportunity",),
    "market_context": ("market_context",),
    "structure": ("structure",),
    "lane": ("lane_strategy_profile_research", "lane"),
    "strategy_profile_evidence": ("lane_strategy_profile_research",),
    "entry_plan": ("entry_plan",),
    "freeze": ("freeze",),
}


def _canonical(value: Any) -> str:
    return json.dumps(
        value,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        default=str,
    )


def _sha(value: Any) -> str:
    return hashlib.sha256(_canonical(value).encode("utf-8")).hexdigest()


def _sha_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _atomic_json(path: Path, value: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def _read_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.is_file():
        raise FileNotFoundError(path)
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def _load_h4(repo_root: Path):
    path = repo_root / "research" / "spot_v4_h4_historical_causal_replay_v1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_h4_for_h5", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("H5_H4_IMPORT_SPEC_FAIL")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _value_at(row: Mapping[str, Any], path: tuple[str, ...]) -> Any:
    cur: Any = row
    for key in path:
        if not isinstance(cur, Mapping):
            return None
        cur = cur.get(key)
    return cur


def _anchor_key(row: Mapping[str, Any]) -> tuple[str, str]:
    identity = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
    return (
        str(identity.get("opportunity_id") or ""),
        str(identity.get("generation_id") or ""),
    )


def _decision_key(row: Mapping[str, Any]) -> tuple[str, str, str, str]:
    return (
        str(row.get("decision_at") or ""),
        str(row.get("symbol") or ""),
        str(row.get("opportunity_id") or ""),
        str(row.get("generation_id") or ""),
    )


def _materialize_one(
    *,
    source_root: Path,
    physical_root: Path,
    symbol: str,
    interval: str,
    cutoff_ms: int,
) -> dict[str, Any]:
    import pyarrow as pa
    import pyarrow.compute as pc
    import pyarrow.parquet as pq

    src = source_root / "market/binance/spot/derived" / interval / symbol
    files = sorted(src.glob(f"{symbol}-{interval}-*.parquet"))
    if not files:
        raise FileNotFoundError(f"H5_SOURCE_MISSING:{symbol}:{interval}")

    selected = []
    rows_needed = TAIL_ROWS
    for path in reversed(files):
        table = pq.read_table(path)
        if "close_time_ms" not in table.column_names:
            raise ValueError(f"H5_CLOSE_TIME_MISSING:{path}")
        mask = pc.less_equal(table["close_time_ms"], pa.scalar(int(cutoff_ms), type=pa.int64()))
        table = table.filter(mask)
        if table.num_rows:
            selected.append(table)
            rows_needed -= table.num_rows
        if rows_needed <= 0:
            break

    if not selected:
        raise RuntimeError(f"H5_NO_PHYSICAL_ROWS:{symbol}:{interval}")

    table = pa.concat_tables(list(reversed(selected)))
    if table.num_rows > TAIL_ROWS:
        table = table.slice(table.num_rows - TAIL_ROWS, TAIL_ROWS)

    close_times = table["close_time_ms"].to_pylist()
    max_close = max(int(x) for x in close_times)
    if max_close > cutoff_ms:
        raise ValueError(f"H5_PHYSICAL_FUTURE_ROW:{symbol}:{interval}")

    dst = physical_root / "market/binance/spot/derived" / interval / symbol
    dst.mkdir(parents=True, exist_ok=True)
    out = dst / f"{symbol}-{interval}-H5-{cutoff_ms}.parquet"
    pq.write_table(table, out, compression="zstd")
    return {
        "symbol": symbol,
        "interval": interval,
        "rows": table.num_rows,
        "min_close_time_ms": min(int(x) for x in close_times),
        "max_close_time_ms": max_close,
        "sha256": _sha_file(out),
        "path": str(out),
    }


def materialize_physical_root(
    *,
    source_root: Path,
    physical_root: Path,
    cutoff_ms: int,
    symbols: tuple[str, ...],
) -> dict[str, Any]:
    if physical_root.exists():
        shutil.rmtree(physical_root)
    artifacts = []
    for interval in INTERVALS:
        for symbol in symbols:
            artifacts.append(
                _materialize_one(
                    source_root=source_root,
                    physical_root=physical_root,
                    symbol=symbol,
                    interval=interval,
                    cutoff_ms=cutoff_ms,
                )
            )
    violations = sum(int(x["max_close_time_ms"]) > cutoff_ms for x in artifacts)
    if violations:
        raise RuntimeError("H5_PHYSICAL_BOUNDARY_VIOLATION")
    manifest = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "type": "PHYSICALLY_TRUNCATED_MARKET_DATA_ROOT",
        "cutoff_ms": cutoff_ms,
        "symbols": list(symbols),
        "intervals": list(INTERVALS),
        "tail_rows_per_symbol_interval": TAIL_ROWS,
        "artifact_count": len(artifacts),
        "future_row_violations": violations,
        "artifacts": artifacts,
    }
    _atomic_json(physical_root / "h5_physical_root_manifest.json", manifest)
    return manifest


def _compare_rows(
    logical_rows: list[dict[str, Any]],
    physical_rows: list[dict[str, Any]],
    *,
    key_fn,
) -> dict[str, Any]:
    li = {key_fn(row): row for row in logical_rows}
    pi = {key_fn(row): row for row in physical_rows}
    keys = sorted(set(li) | set(pi))
    mismatches = []
    for key in keys:
        left = li.get(key)
        right = pi.get(key)
        if left is None or right is None:
            mismatches.append({
                "key": list(key),
                "reason": "ROW_PRESENCE_MISMATCH",
                "logical_present": left is not None,
                "physical_present": right is not None,
            })
            continue
        if _canonical(left) != _canonical(right):
            mismatches.append({
                "key": list(key),
                "reason": "ROW_CONTENT_MISMATCH",
                "logical_sha256": _sha(left),
                "physical_sha256": _sha(right),
            })
    return {
        "logical_count": len(logical_rows),
        "physical_count": len(physical_rows),
        "key_count": len(keys),
        "mismatch_count": len(mismatches),
        "mismatches": mismatches,
    }


def audit_target(
    *,
    repo_root: Path,
    source_root: Path,
    h3_root: Path,
    checkpoint_in: Path,
    target_ms: int,
    output_root: Path,
    symbols: tuple[str, ...],
    expected_symbol: str | None = None,
    expected_opportunity_id: str | None = None,
    expected_generation_id: str | None = None,
) -> dict[str, Any]:
    h4 = _load_h4(repo_root)
    h3_contract = _load_h3_contract(h3_root)
    if tuple(symbols) != tuple(h3_contract["symbols"]):
        raise ValueError("H5_SYMBOL_SCOPE_MISMATCH")
    target_dir = output_root / str(target_ms)
    logical_out = target_dir / "logical"
    physical_out = target_dir / "physical"
    physical_root = target_dir / "physical_data_root"

    physical_manifest = materialize_physical_root(
        source_root=source_root,
        physical_root=physical_root,
        cutoff_ms=target_ms,
        symbols=symbols,
    )

    for p in (logical_out, physical_out):
        if p.exists():
            shutil.rmtree(p)

    logical_manifest = h4.replay(
        data_root=source_root,
        h3_root=h3_root,
        output=logical_out,
        start_ms=target_ms,
        end_ms=target_ms,
        checkpoint_in=checkpoint_in,
        checkpoint_out=target_dir / "logical.checkpoint.json",
    )
    physical_manifest_replay = h4.replay(
        data_root=physical_root,
        h3_root=h3_root,
        output=physical_out,
        start_ms=target_ms,
        end_ms=target_ms,
        checkpoint_in=checkpoint_in,
        checkpoint_out=target_dir / "physical.checkpoint.json",
    )

    logical_decisions = _read_jsonl(logical_out / "decision_ledger.jsonl")
    physical_decisions = _read_jsonl(physical_out / "decision_ledger.jsonl")
    logical_anchors = _read_jsonl(logical_out / "historical_causal_anchors.jsonl")
    physical_anchors = _read_jsonl(physical_out / "historical_causal_anchors.jsonl")

    decision_comparison = _compare_rows(
        logical_decisions, physical_decisions, key_fn=_decision_key
    )
    anchor_comparison = _compare_rows(
        logical_anchors, physical_anchors, key_fn=_anchor_key
    )

    logical_anchor_index = {_anchor_key(x): x for x in logical_anchors}
    physical_anchor_index = {_anchor_key(x): x for x in physical_anchors}
    common_anchor_keys = sorted(set(logical_anchor_index) & set(physical_anchor_index))

    stage_results = []
    for key in common_anchor_keys:
        left = logical_anchor_index[key]
        right = physical_anchor_index[key]
        stages = {}
        for name, path in STAGE_PATHS.items():
            lv = _value_at(left, path)
            rv = _value_at(right, path)
            stages[name] = {
                "equal": _canonical(lv) == _canonical(rv),
                "logical_sha256": _sha(lv),
                "physical_sha256": _sha(rv),
            }
        stage_results.append({
            "opportunity_id": key[0],
            "generation_id": key[1],
            "symbol": (left.get("identity") or {}).get("symbol"),
            "stages": stages,
            "stage_mismatch_count": sum(
                not item["equal"] for item in stages.values()
            ),
            "full_anchor_equal": _canonical(left) == _canonical(right),
            "logical_anchor_sha256": _sha(left),
            "physical_anchor_sha256": _sha(right),
        })

    expected_match = None
    if expected_symbol or expected_opportunity_id or expected_generation_id:
        expected_match = False
        for row in logical_anchors:
            ident = row.get("identity") if isinstance(row.get("identity"), Mapping) else {}
            if expected_symbol and ident.get("symbol") != expected_symbol:
                continue
            if expected_opportunity_id and ident.get("opportunity_id") != expected_opportunity_id:
                continue
            if expected_generation_id and ident.get("generation_id") != expected_generation_id:
                continue
            expected_match = True
            break

    stage_mismatches = sum(x["stage_mismatch_count"] for x in stage_results)
    fail_reasons = []
    if physical_manifest["future_row_violations"]:
        fail_reasons.append("PHYSICAL_DATA_FUTURE_ROW")
    if logical_manifest.get("status") != "PASS":
        fail_reasons.append("LOGICAL_REPLAY_NOT_PASS")
    if physical_manifest_replay.get("status") != "PASS":
        fail_reasons.append("PHYSICAL_REPLAY_NOT_PASS")
    if decision_comparison["mismatch_count"]:
        fail_reasons.append("DECISION_LEDGER_MISMATCH")
    if anchor_comparison["mismatch_count"]:
        fail_reasons.append("ANCHOR_MISMATCH")
    if stage_mismatches:
        fail_reasons.append("STAGE_MISMATCH")
    if expected_match is False:
        fail_reasons.append("EXPECTED_ANCHOR_NOT_CREATED")

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "LOOKAHEAD_PASS" if not fail_reasons else "LOOKAHEAD_FAIL",
        "target_ms": target_ms,
        "h3_source_phase": h3_contract["phase"],
        "h3_source_manifest": h3_contract["manifest_path"],
        "h3_source_cohort_digest_sha256": h3_contract["cohort_digest_sha256"],
        "symbol_count": len(symbols),
        "checkpoint_in": str(checkpoint_in),
        "checkpoint_in_sha256": _sha_file(checkpoint_in),
        "physical_data": {
            "root": str(physical_root),
            "future_row_violations": physical_manifest["future_row_violations"],
            "artifact_count": physical_manifest["artifact_count"],
            "tail_rows_per_symbol_interval": TAIL_ROWS,
        },
        "logical_replay_status": logical_manifest.get("status"),
        "physical_replay_status": physical_manifest_replay.get("status"),
        "decision_comparison": decision_comparison,
        "anchor_comparison": anchor_comparison,
        "stage_results": stage_results,
        "stage_mismatch_count": stage_mismatches,
        "expected_anchor_match": expected_match,
        "fail_reasons": fail_reasons,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "ready_mutation": False,
        "paper_mutation": False,
        "telegram_mutation": False,
        "be_mutation": False,
        "live_order_change": False,
        "h6_allowed": False,
    }
    _atomic_json(target_dir / "lookahead_audit.json", result)
    return result


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description="H5 physical-vs-logical lookahead audit")
    p.add_argument("--repo-root", default=str(Path(__file__).resolve().parents[1]))
    p.add_argument("--data-root", default=str(DEFAULT_DATA_ROOT))
    p.add_argument("--h3-root", default=str(DEFAULT_H3_ROOT))
    p.add_argument("--checkpoint-in", required=True)
    p.add_argument("--target-ms", required=True, type=int)
    p.add_argument("--output-root", default=str(DEFAULT_OUTPUT_ROOT))
    p.add_argument("--expected-symbol")
    p.add_argument("--expected-opportunity-id")
    p.add_argument("--expected-generation-id")
    return p.parse_args()


def main() -> int:
    args = parse_args()
    h3_contract = _load_h3_contract(Path(args.h3_root))
    result = audit_target(
        repo_root=Path(args.repo_root),
        source_root=Path(args.data_root),
        h3_root=Path(args.h3_root),
        checkpoint_in=Path(args.checkpoint_in),
        target_ms=args.target_ms,
        output_root=Path(args.output_root),
        symbols=tuple(h3_contract["symbols"]),
        expected_symbol=args.expected_symbol,
        expected_opportunity_id=args.expected_opportunity_id,
        expected_generation_id=args.expected_generation_id,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if result["status"] == "LOOKAHEAD_PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
