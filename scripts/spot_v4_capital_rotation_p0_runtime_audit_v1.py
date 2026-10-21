#!/usr/bin/env python3
"""One-shot, read-only P0 Capital Rotation runtime/source parity audit.

Uses existing persisted producer artifacts and the existing causal RS adapter.
No Binance calls, schedulers, trading signals, mutable snapshots or orders.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import hashlib
from datetime import UTC, datetime
import json
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_live_context_v1 import (
    SCHEMA_VERSION as SOURCE_LIVE_SCHEMA,
    _rs_source_row,
)
from screener_v33.spot_v4.capital_rotation_shadow_v1 import (
    SCHEMA_VERSION as SOURCE_SHADOW_SCHEMA,
)

DEFAULT_RUNTIME_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1")
EVIDENCE_FIELDS = (
    "live_rs_score",
    "rank_velocity_score",
    "volume_acceleration_score",
    "immediate_buy_flow_score",
    "oi_reservoir_score",
    "oi_impulse_score",
    "structure_trigger_score",
    "room_score",
    "base_structure_score",
)


def _load(path: Path) -> dict[str, Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _timestamp(raw: Any) -> datetime | None:
    if not isinstance(raw, str) or not raw:
        return None
    try:
        result = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return None
    if result.tzinfo is None:
        return None
    return result.astimezone(UTC)


def inspect_active_runner(path: Path) -> dict[str, Any]:
    """Attest executable evidence wiring using AST, never execute production code."""
    try:
        data = path.read_bytes()
    except OSError:
        return {"status": "UNREADABLE_OR_MISSING", "path": str(path)}
    report: dict[str, Any] = {
        "path": str(path),
        "sha256": hashlib.sha256(data).hexdigest(),
        "has_umc_input_wiring": False,
        "status": "UNKNOWN",
    }
    try:
        tree = ast.parse(data, filename=str(path))
    except (SyntaxError, ValueError):
        report["status"] = "SOURCE_PARSE_ERROR"
        return report
    calls = [
        node for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "build_live_context"
    ]
    report["has_umc_input_wiring"] = any(
        kw.arg == "unified_market_context"
        for call in calls for kw in call.keywords
    )
    report["status"] = (
        "CAUSAL_UMC_WIRED" if report["has_umc_input_wiring"]
        else "LEGACY_NO_UMC_WIRING"
    )
    return report


def audit(runtime_root: Path, *, now: datetime | None = None) -> dict[str, Any]:
    """Diagnose only; no file writes and no BUY/READY evaluation."""
    now = (now or datetime.now(UTC)).astimezone(UTC)
    cr_dir = runtime_root / "research/spot_v4_capital_rotation_v1"
    cr = _load(cr_dir / "latest.json")
    umc = _load(runtime_root / "research/spot_v4_unified_market_context_v1/latest.json")
    issues: list[dict[str, str]] = []

    def flag(code: str, detail: str, severity: str = "WARN") -> None:
        issues.append({"code": code, "detail": detail, "severity": severity})

    result: dict[str, Any] = {
        "model": "CAPITAL_ROTATION_P0_RUNTIME_AUDIT_V1",
        "as_of": now.isoformat().replace("+00:00", "Z"),
        "mode": "READ_ONLY",
        "decision_authority": "NONE",
        "source_schema_expected": {
            "capital_rotation_shadow": SOURCE_SHADOW_SCHEMA,
            "capital_rotation_live_context": SOURCE_LIVE_SCHEMA,
        },
        "runtime": {},
        "active_producer": {},
        "rs_join": {},
        "evidence": {},
        "storage": {},
        "issues": issues,
    }

    runner = inspect_active_runner(
        runtime_root / "app/scripts/spot_v4_capital_rotation_shadow_v1.py"
    )
    result["active_producer"] = runner
    if runner["status"] == "LEGACY_NO_UMC_WIRING":
        flag(
            "ACTIVE_PRODUCER_MISSING_UMC_WIRING",
            "Original runtime producer does not pass Unified Market Context "
            "to build_live_context; deploy source only after release safety gates",
            "BLOCKER",
        )
    elif runner["status"] == "SOURCE_PARSE_ERROR":
        flag("ACTIVE_PRODUCER_SOURCE_PARSE_ERROR", "Cannot verify producer wiring", "BLOCKER")

    if cr is None:
        flag("CAPITAL_ROTATION_ARTIFACT_MISSING", str(cr_dir / "latest.json"), "BLOCKER")
    else:
        rows = [r for r in cr.get("candidates", []) if isinstance(r, dict)]
        schema = cr.get("schema_version")
        result["runtime"] = {
            "model": cr.get("model"),
            "schema_version": schema,
            "evaluated_at": cr.get("evaluated_at"),
            "candidates": len(rows),
            "sectors": len(cr.get("sectors") or []),
            "memory_snapshot_at": (cr.get("source") or {}).get("memory_snapshot_at"),
            "authority": (cr.get("authority") or {}).get("decision_authority"),
        }
        if schema != SOURCE_SHADOW_SCHEMA:
            flag("SHADOW_SCHEMA_PARITY_MISMATCH",
                 f"runtime={schema}; inspected Git source={SOURCE_SHADOW_SCHEMA}")
        evidence = {
            key: sum(
                isinstance(row.get("live_context"), dict)
                and row["live_context"].get(key) is not None
                for row in rows
            )
            for key in EVIDENCE_FIELDS
        }
        result["evidence"] = {
            "candidate_count": len(rows),
            "non_null_counts": evidence,
            "coverage_pct": {
                key: round(n / len(rows) * 100, 2) if rows else None
                for key, n in evidence.items()
            },
            "live_context_schema_version": None,
        }
        memory_time = _timestamp(result["runtime"]["memory_snapshot_at"])
        if memory_time:
            age_days = round((now - memory_time).total_seconds() / 86400, 2)
            result["runtime"]["memory_snapshot_age_days"] = age_days
            if age_days > 2:
                flag("MEMORY_REFRESH_POLICY_REVIEW",
                     f"memory snapshot age={age_days} days; verify whether frozen by design")
        else:
            flag("MEMORY_SNAPSHOT_TIMESTAMP_UNAVAILABLE",
                 "Cannot determine historical memory freshness")

    live_context = _load(cr_dir / "live_context.json")
    if live_context is not None:
        actual_live_schema = live_context.get("schema_version")
        result["runtime"]["live_context_schema_version"] = actual_live_schema
        if actual_live_schema != SOURCE_LIVE_SCHEMA:
            flag("LIVE_CONTEXT_SCHEMA_PARITY_MISMATCH",
                 f"runtime={actual_live_schema}; inspected Git source={SOURCE_LIVE_SCHEMA}")

    if umc is None:
        flag("UNIFIED_MARKET_CONTEXT_MISSING",
             "Cannot establish canonical upstream RS availability", "BLOCKER")
    else:
        source_contexts = [
            row for row in (umc.get("contexts") or [])
            if isinstance(row, dict) and str(row.get("symbol") or "")
        ]
        valid_rs: dict[str, float] = {}
        rejection = Counter()
        for row in source_contexts:
            parsed = _rs_source_row(
                row, source_model=umc.get("model"),
                source_schema_version=umc.get("schema_version"), now=now,
            )
            rejection[parsed["status"]] += 1
            if parsed["status"] == "AVAILABLE":
                valid_rs[str(row["symbol"]).upper()] = parsed["value"]

        candidate_symbols = {
            str(row.get("symbol") or "").upper()
            for row in (cr or {}).get("candidates", [])
            if isinstance(row, dict) and str(row.get("symbol") or "")
        }
        projected_symbols = {
            str(row.get("symbol") or "").upper()
            for row in (cr or {}).get("candidates", [])
            if isinstance(row, dict)
            and isinstance(row.get("live_context"), dict)
            and row["live_context"].get("live_rs_score") is not None
        }
        eligible_overlap = set(valid_rs) & candidate_symbols
        missing_in_cr = sorted(eligible_overlap - projected_symbols)
        result["rs_join"] = {
            "umc_schema_version": umc.get("schema_version"),
            "umc_contexts": len(source_contexts),
            "causal_valid_upstream_symbols": len(valid_rs),
            "causal_valid_candidate_overlap": len(eligible_overlap),
            "status_counts": dict(sorted(rejection.items())),
            "projected_candidate_symbols": len(projected_symbols),
            "valid_upstream_not_projected_count": len(missing_in_cr),
            "valid_upstream_not_projected_examples": missing_in_cr[:12],
        }
        if cr is not None and missing_in_cr:
            flag("VALID_UPSTREAM_RS_NOT_PROJECTED",
                 f"{len(missing_in_cr)} causal RS symbols not projected in Capital Rotation",
                 "BLOCKER")

    event_file = cr_dir / "events.jsonl"
    try:
        event_bytes = event_file.stat().st_size
    except OSError:
        event_bytes = None
    result["storage"] = {"events_jsonl_bytes": event_bytes}
    if event_bytes is not None and event_bytes > 1024 ** 3:
        flag("EVENT_LOG_RETENTION_REVIEW",
             f"events.jsonl={event_bytes} bytes; inspect retention before any cleanup")

    result["status"] = (
        "BLOCKED" if any(x["severity"] == "BLOCKER" for x in issues)
        else "REVIEW" if issues else "PASS"
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime-root", type=Path, default=DEFAULT_RUNTIME_ROOT)
    parser.add_argument("--strict", action="store_true",
                        help="nonzero exit if P0 has blocking findings")
    args = parser.parse_args()
    outcome = audit(args.runtime_root)
    print(json.dumps(outcome, indent=2, sort_keys=True, ensure_ascii=False))
    return int(args.strict and outcome["status"] == "BLOCKED")


if __name__ == "__main__":
    raise SystemExit(main())
