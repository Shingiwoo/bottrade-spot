#!/usr/bin/env python3
from __future__ import annotations

"""P4 V2 CLI wrapper using hardened forward settlement semantics."""

from datetime import timedelta
import importlib.util
from pathlib import Path
import sys
from typing import Any, Mapping

GIT_ROOT = Path(__file__).resolve().parents[1]
if str(GIT_ROOT) in sys.path:
    sys.path.remove(str(GIT_ROOT))
sys.path.insert(0, str(GIT_ROOT))

from screener_v33.spot_v4.forward_shadow_v2 import (  # noqa: E402
    settle_frozen_snapshot,
    write_frozen_snapshot,
)


def _load_v1_cli():
    path = Path(__file__).resolve().with_name("spot_v4_forward_shadow_harness_p4_v1.py")
    spec = importlib.util.spec_from_file_location("spot_v4_forward_shadow_harness_p4_v1_dep_v2", path)
    if spec is None or spec.loader is None:
        raise RuntimeError("P4_V1_CLI_LOAD_FAILED")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


v1 = _load_v1_cli()


def settle_all_v2(
    *,
    target: Path,
    state_dir: Path,
    as_of: Any,
    horizon_hours: float,
) -> dict[str, Any]:
    """Settle only active snapshots and bound every public-kline fetch.

    A finalized/scored settlement is immutable evidence and is not fetched or
    rewritten.  Each active snapshot fetches at most its own 168h horizon, so a
    cohort collected over many weeks never grows into an unbounded 5M request.
    """

    snapshots = v1.load_frozen_snapshots(state_dir)
    if not snapshots:
        return {
            "frozen_snapshot_count": 0,
            "settlement_written_count": 0,
            "settlement_skipped_finalized_count": 0,
            "settlement_error_count": 0,
            "errors": [],
        }
    existing = {
        str(row.get("snapshot_id") or ""): row
        for row in v1.load_settlements(state_dir)
        if isinstance(row, Mapping)
    }
    client = v1._load_client(target)
    written = 0
    skipped = 0
    errors: list[dict[str, Any]] = []
    horizon = max(1.0, float(horizon_hours))

    for snapshot in snapshots:
        snapshot_id = str(snapshot.get("snapshot_id") or "")
        prior = existing.get(snapshot_id)
        if prior and bool(prior.get("finalized")) and bool(prior.get("scored")):
            skipped += 1
            continue
        symbol = str(snapshot.get("symbol") or "")
        trigger = v1._ts(snapshot.get("trigger_at"))
        if not snapshot_id or not symbol or trigger is None:
            errors.append({"snapshot_id": snapshot_id, "symbol": symbol, "error": "SNAPSHOT_ID_SYMBOL_TRIGGER_REQUIRED"})
            continue
        end = min(as_of, trigger + timedelta(hours=horizon))
        if end <= trigger:
            settlement = settle_frozen_snapshot(
                snapshot,
                [],
                as_of=as_of,
                horizon_hours=horizon,
            )
            v1.write_settlement(state_dir, settlement)
            written += 1
            continue
        try:
            frame = client.get_klines_between_paginated(
                symbol,
                "5m",
                trigger - timedelta(minutes=5),
                end,
                max_rows=2500,
            )
            bars = v1._frame_to_rows(frame)
        except Exception as exc:
            errors.append({"snapshot_id": snapshot_id, "symbol": symbol, "error": f"{type(exc).__name__}:{exc}"})
            continue
        relevant = [
            bar for bar in bars
            if (v1._ts(bar.get("open_time")) or trigger) >= trigger
        ]
        settlement = settle_frozen_snapshot(
            snapshot,
            relevant,
            as_of=as_of,
            horizon_hours=horizon,
        )
        v1.write_settlement(state_dir, settlement)
        written += 1

    return {
        "frozen_snapshot_count": len(snapshots),
        "settlement_written_count": written,
        "settlement_skipped_finalized_count": skipped,
        "settlement_error_count": len(errors),
        "errors": errors,
    }


v1.MODEL = "SPOT_V4_FORWARD_SHADOW_HARNESS_P4_V2"
v1.settle_frozen_snapshot = settle_frozen_snapshot
v1.write_frozen_snapshot = write_frozen_snapshot
v1.settle_all = settle_all_v2


def main() -> int:
    return v1.main()


if __name__ == "__main__":
    raise SystemExit(main())
