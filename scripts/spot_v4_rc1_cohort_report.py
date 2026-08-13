#!/usr/bin/env python3
from __future__ import annotations

"""Compact evaluation report for the active V4.0.0-rc1 paper cohort."""

import argparse
import importlib.util
import json
from pathlib import Path
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_RC1_COHORT_REPORT_V1"
VERSION = "4.0.0-rc1-paper"


def load_module(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"DEPENDENCY_LOAD_FAILED:{path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def tracker_symbol_count(path: Path) -> tuple[int, int]:
    payload = read_json(path, [])
    if isinstance(payload, list):
        symbols = {str(row.get("symbol") or "").upper() for row in payload if isinstance(row, Mapping) and row.get("symbol")}
        return len(payload), len(symbols)
    if isinstance(payload, Mapping):
        rows = payload.get("rows") if isinstance(payload.get("rows"), list) else []
        if rows:
            symbols = {str(row.get("symbol") or "").upper() for row in rows if isinstance(row, Mapping) and row.get("symbol")}
            return len(rows), len(symbols)
        symbols = {str(key).upper() for key, value in payload.items() if isinstance(value, Mapping)}
        return len(payload), len(symbols)
    return 0, 0


def build_report(*, git_root: Path, runtime_root: Path) -> dict[str, Any]:
    harness = load_module(git_root / "scripts" / "spot_v4_forward_shadow_harness_p4_v1.py", "spot_v4_rc1_cohort_harness_dep")
    paper_dir = runtime_root / "paper"
    frozen = harness.load_frozen_snapshots(paper_dir)
    settlements = harness.load_settlements(paper_dir)
    summary = harness.compact_summary(state_dir=paper_dir, freeze_result=None, settle_result=None)
    cohort = summary.get("cohort") if isinstance(summary.get("cohort"), Mapping) else {}
    tracker_rows, tracker_symbols = tracker_symbol_count(runtime_root / "state" / "forward_high_mover_v4.json")
    discovery = read_json(runtime_root / "state" / "discovery_status.json", {})
    paper_status = read_json(paper_dir / "stream_status.json", {})
    cutover = (runtime_root / "CUTOVER_AT").read_text(encoding="utf-8").strip() if (runtime_root / "CUTOVER_AT").is_file() else None

    policies = cohort.get("policies") if isinstance(cohort.get("policies"), Mapping) else {}
    best_name = None
    best = None
    for name, row in policies.items():
        if not isinstance(row, Mapping):
            continue
        if best is None or float(row.get("total_net_return_pct") or 0.0) > float(best.get("total_net_return_pct") or 0.0):
            best_name, best = str(name), dict(row)

    promotion_policy_pass = any(bool(row.get("promotion_gate_pass")) for row in policies.values() if isinstance(row, Mapping))
    return {
        "model": MODEL,
        "version": VERSION,
        "runtime_root": str(runtime_root),
        "cutover_at": cutover,
        "paper_owner": True,
        "live_order_enabled": False,
        "discovery_cycle_status": discovery.get("cycle_status"),
        "paper_frame_or_symbol_error_count": paper_status.get("frame_or_symbol_error_count"),
        "tracker_row_count": tracker_rows,
        "tracker_symbol_count": tracker_symbols,
        "frozen_candidate_count": len(frozen),
        "settlement_file_count": len(settlements),
        "finalized_scored_count": cohort.get("finalized_scored_snapshot_count", 0),
        "policies": dict(policies),
        "best_policy_by_total_net": best_name,
        "best_policy_metrics": best,
        "forward_promotion_policy_pass": promotion_policy_pass,
        "decision": "FORWARD_GATE_MET" if promotion_policy_pass else "COLLECT_AND_EVALUATE_CURRENT_V4_VERSION",
        "v3335_new_decision_data_required": False,
    }


def print_compact(report: Mapping[str, Any]) -> None:
    print(MODEL)
    print(f"VERSION={VERSION}")
    print(f"CUTOVER_AT={report.get('cutover_at')}")
    print("PAPER_OWNER=TRUE")
    print("V3335_NEW_DECISION_DATA_REQUIRED=FALSE")
    print(f"DISCOVERY_CYCLE_STATUS={report.get('discovery_cycle_status')}")
    print(f"TRACKER_SYMBOL_COUNT={report.get('tracker_symbol_count', 0)}")
    print(f"FROZEN_CANDIDATE_COUNT={report.get('frozen_candidate_count', 0)}")
    print(f"SETTLEMENT_FILE_COUNT={report.get('settlement_file_count', 0)}")
    print(f"FINALIZED_SCORED_COUNT={report.get('finalized_scored_count', 0)}")
    print(f"BEST_POLICY={report.get('best_policy_by_total_net')}")
    print("BEST_POLICY_METRICS=" + json.dumps(report.get("best_policy_metrics") or {}, sort_keys=True))
    print("POLICIES=" + json.dumps(report.get("policies") or {}, sort_keys=True))
    print(f"FORWARD_PROMOTION_POLICY_PASS={str(bool(report.get('forward_promotion_policy_pass'))).upper()}")
    print(f"DECISION={report.get('decision')}")
    print("LIVE_ORDER_ENABLED=FALSE")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--git-root", type=Path, default=Path("/home/bottrade-spot-sync"))
    parser.add_argument("--runtime-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1"))
    parser.add_argument("--json-out", type=Path, default=None)
    args = parser.parse_args()
    report = build_report(git_root=args.git_root.resolve(), runtime_root=args.runtime_root.resolve())
    if args.json_out:
        args.json_out.parent.mkdir(parents=True, exist_ok=True)
        args.json_out.write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2, default=str) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={args.json_out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
