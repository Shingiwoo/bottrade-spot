#!/usr/bin/env python3
from __future__ import annotations

"""SPOT V4 P4 forward pre-entry-frozen shadow harness.

This sidecar is read-only with respect to scanner/executor state.  It consumes a
canonical READY feed, freezes unseen records before outcome evidence, settles
frozen snapshots from public 5M klines, and summarizes the forward cohort.
"""

import argparse
from datetime import UTC, datetime, timedelta
import json
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.forward_shadow import (  # noqa: E402
    freeze_ready_snapshot,
    load_frozen_snapshots,
    settle_frozen_snapshot,
    summarize_forward_settlements,
    write_frozen_snapshot,
    write_settlement,
)

MODEL = "SPOT_V4_FORWARD_SHADOW_HARNESS_P4_V1"


def _ts(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    text = str(value).strip().replace("Z", "+00:00")
    try:
        stamp = datetime.fromisoformat(text)
    except ValueError:
        return None
    return stamp.astimezone(UTC) if stamp.tzinfo else stamp.replace(tzinfo=UTC)


def load_ready_feed(path: Path) -> list[dict[str, Any]]:
    text = path.read_text(encoding="utf-8").strip()
    if not text:
        return []
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        rows: list[dict[str, Any]] = []
        for line_no, raw in enumerate(text.splitlines(), start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                item = json.loads(line)
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"READY_FEED_JSONL_INVALID_LINE:{line_no}:{exc}") from exc
            if not isinstance(item, Mapping):
                raise RuntimeError(f"READY_FEED_JSONL_NON_OBJECT_LINE:{line_no}")
            rows.append(dict(item))
        return rows
    if isinstance(payload, Mapping):
        if isinstance(payload.get("rows"), list):
            return [dict(row) for row in payload["rows"] if isinstance(row, Mapping)]
        return [dict(payload)]
    if isinstance(payload, list):
        return [dict(row) for row in payload if isinstance(row, Mapping)]
    raise RuntimeError("READY_FEED_ROOT_INVALID")


def load_settlements(state_dir: Path) -> list[dict[str, Any]]:
    root = state_dir / "settlements"
    if not root.exists():
        return []
    rows: list[dict[str, Any]] = []
    for path in sorted(root.glob("P4F-*.json")):
        payload = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(payload, Mapping):
            rows.append(dict(payload))
    return rows


def freeze_feed(
    *,
    feed_path: Path,
    state_dir: Path,
    tp1_fraction: float,
    fee_rate: float,
    extension_cap_pct: float,
) -> dict[str, Any]:
    rows = load_ready_feed(feed_path)
    created = 0
    duplicate = 0
    rejected: list[dict[str, Any]] = []
    frozen_ids: list[str] = []
    for raw in rows:
        snapshot = freeze_ready_snapshot(
            raw,
            tp1_fraction=tp1_fraction,
            fee_rate=fee_rate,
            extension_cap_pct=extension_cap_pct,
        )
        if not bool(snapshot.get("valid")):
            rejected.append({
                "symbol": raw.get("symbol"),
                "signal_id": raw.get("signal_id"),
                "generation_id": raw.get("rearm_generation_id") or raw.get("generation_id"),
                "reason": snapshot.get("reason"),
                "forbidden_outcome_fields": snapshot.get("forbidden_outcome_fields") or [],
            })
            continue
        _, was_created = write_frozen_snapshot(state_dir, snapshot)
        frozen_ids.append(str(snapshot.get("snapshot_id")))
        if was_created:
            created += 1
        else:
            duplicate += 1
    return {
        "feed_row_count": len(rows),
        "frozen_created_count": created,
        "frozen_duplicate_count": duplicate,
        "freeze_rejected_count": len(rejected),
        "frozen_snapshot_ids": frozen_ids,
        "rejected": rejected,
    }


def _load_client(target: Path):
    root = str(target.resolve())
    if root not in sys.path:
        sys.path.append(root)
    from screener_v33.client import BinancePublicClient  # type: ignore
    return BinancePublicClient()


def _frame_to_rows(frame: Any) -> list[dict[str, Any]]:
    if frame is None or getattr(frame, "empty", True):
        return []
    return [row.to_dict() for _, row in frame.iterrows()]


def settle_all(
    *,
    target: Path,
    state_dir: Path,
    as_of: datetime,
    horizon_hours: float,
) -> dict[str, Any]:
    snapshots = load_frozen_snapshots(state_dir)
    if not snapshots:
        return {
            "frozen_snapshot_count": 0,
            "settlement_written_count": 0,
            "settlement_error_count": 0,
            "errors": [],
        }
    client = _load_client(target)
    grouped: dict[str, list[dict[str, Any]]] = {}
    for snapshot in snapshots:
        grouped.setdefault(str(snapshot.get("symbol") or ""), []).append(snapshot)

    written = 0
    errors: list[dict[str, Any]] = []
    for symbol, rows in sorted(grouped.items()):
        trigger_times = [_ts(row.get("trigger_at")) for row in rows]
        trigger_times = [stamp for stamp in trigger_times if stamp is not None]
        if not symbol or not trigger_times:
            continue
        start = min(trigger_times) - timedelta(minutes=5)
        try:
            frame = client.get_klines_between_paginated(
                symbol,
                "5m",
                start,
                as_of,
                max_rows=5000,
            )
            bars = _frame_to_rows(frame)
        except Exception as exc:
            errors.append({"symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})
            continue
        for snapshot in rows:
            trigger = _ts(snapshot.get("trigger_at"))
            if trigger is None:
                errors.append({"snapshot_id": snapshot.get("snapshot_id"), "error": "TRIGGER_AT_INVALID"})
                continue
            relevant = [
                bar for bar in bars
                if (_ts(bar.get("open_time")) or datetime.min.replace(tzinfo=UTC)) >= trigger
            ]
            settlement = settle_frozen_snapshot(
                snapshot,
                relevant,
                as_of=as_of,
                horizon_hours=horizon_hours,
            )
            write_settlement(state_dir, settlement)
            written += 1
    return {
        "frozen_snapshot_count": len(snapshots),
        "settlement_written_count": written,
        "settlement_error_count": len(errors),
        "errors": errors,
    }


def compact_summary(
    *,
    state_dir: Path,
    freeze_result: Mapping[str, Any] | None,
    settle_result: Mapping[str, Any] | None,
) -> dict[str, Any]:
    frozen = load_frozen_snapshots(state_dir)
    settlements = load_settlements(state_dir)
    cohort = summarize_forward_settlements(settlements)
    return {
        "model": MODEL,
        "read_only": True,
        "execution_effect": "NONE",
        "state_dir": str(state_dir),
        "frozen_snapshot_count": len(frozen),
        "settlement_file_count": len(settlements),
        "freeze": dict(freeze_result or {}),
        "settle": dict(settle_result or {}),
        "cohort": cohort,
        "production_gate_change": "NO",
    }


def print_compact(report: Mapping[str, Any]) -> None:
    print(MODEL)
    print("READ_ONLY=TRUE")
    print("V4_CODE_SOURCE=GIT_CHECKOUT")
    print("COHORT_PROVENANCE=FORWARD_PRE_ENTRY_FROZEN")
    print(f"STATE_DIR={report.get('state_dir')}")
    print(f"FROZEN_SNAPSHOT_COUNT={report.get('frozen_snapshot_count', 0)}")
    print(f"SETTLEMENT_FILE_COUNT={report.get('settlement_file_count', 0)}")
    freeze = report.get("freeze") if isinstance(report.get("freeze"), Mapping) else {}
    settle = report.get("settle") if isinstance(report.get("settle"), Mapping) else {}
    cohort = report.get("cohort") if isinstance(report.get("cohort"), Mapping) else {}
    if freeze:
        print(f"FREEZE_FEED_ROW_COUNT={freeze.get('feed_row_count', 0)}")
        print(f"FREEZE_CREATED_COUNT={freeze.get('frozen_created_count', 0)}")
        print(f"FREEZE_DUPLICATE_COUNT={freeze.get('frozen_duplicate_count', 0)}")
        print(f"FREEZE_REJECTED_COUNT={freeze.get('freeze_rejected_count', 0)}")
    if settle:
        print(f"SETTLEMENT_WRITTEN_COUNT={settle.get('settlement_written_count', 0)}")
        print(f"SETTLEMENT_ERROR_COUNT={settle.get('settlement_error_count', 0)}")
    print(f"FINALIZED_SCORED_SNAPSHOT_COUNT={cohort.get('finalized_scored_snapshot_count', 0)}")
    print("POLICY_FORWARD_SUMMARY=" + json.dumps(cohort.get("policies") or {}, sort_keys=True))
    print("FORWARD_DECISION=" + str(cohort.get("decision") or ""))
    print("PRODUCTION_GATE_CHANGE=NO")


def main() -> int:
    parser = argparse.ArgumentParser(description="SPOT V4 P4 forward shadow harness")
    parser.add_argument("--action", choices=("freeze", "settle", "summary", "run-once"), default="summary")
    parser.add_argument("--target", default="/home/coin_screener_v3_3_35_package")
    parser.add_argument("--state-dir", default="/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v1")
    parser.add_argument("--ready-feed", default="")
    parser.add_argument("--as-of", default="")
    parser.add_argument("--horizon-hours", type=float, default=168.0)
    parser.add_argument("--tp1-fraction", type=float, default=0.50)
    parser.add_argument("--fee-rate", type=float, default=0.001)
    parser.add_argument("--extension-cap-pct", type=float, default=150.0)
    parser.add_argument("--json-out", default="")
    args = parser.parse_args()

    target = Path(args.target)
    state_dir = Path(args.state_dir)
    state_dir.mkdir(parents=True, exist_ok=True)
    freeze_result = None
    settle_result = None

    if args.action in {"freeze", "run-once"}:
        if not args.ready_feed:
            raise RuntimeError("READY_FEED_REQUIRED_FOR_FREEZE")
        feed = Path(args.ready_feed)
        if not feed.is_file():
            raise RuntimeError(f"READY_FEED_NOT_FOUND:{feed}")
        freeze_result = freeze_feed(
            feed_path=feed,
            state_dir=state_dir,
            tp1_fraction=args.tp1_fraction,
            fee_rate=args.fee_rate,
            extension_cap_pct=args.extension_cap_pct,
        )

    if args.action in {"settle", "run-once"}:
        as_of = _ts(args.as_of) if args.as_of else datetime.now(UTC)
        if as_of is None:
            raise RuntimeError("AS_OF_INVALID")
        settle_result = settle_all(
            target=target,
            state_dir=state_dir,
            as_of=as_of,
            horizon_hours=max(1.0, args.horizon_hours),
        )

    report = compact_summary(
        state_dir=state_dir,
        freeze_result=freeze_result,
        settle_result=settle_result,
    )
    if args.json_out:
        out = Path(args.json_out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
        print(f"FULL_REPORT={out}")
    print_compact(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
