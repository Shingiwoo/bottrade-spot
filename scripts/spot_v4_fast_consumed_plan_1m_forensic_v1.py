#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path
import sys
from typing import Any, Mapping

import pandas as pd

APP_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))

from screener_v33.client import BinancePublicClient  # noqa: E402
from screener_v33.spot_v4.fast_consumed_plan_1m_forensic_v1 import (  # noqa: E402
    MAX_HORIZON_MIN,
    audit_row,
    build_forensic_snapshot,
)

DEFAULT_COMPARISON = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_fast_consumed_plan_requalification_comparison_v1/latest.json"
)
DEFAULT_SHADOW = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_fast_consumed_plan_requalification_shadow_v1/latest.json"
)
DEFAULT_OUTPUT = Path(
    "/home/coin_screener_v4_0_0_rc1_1/research/"
    "spot_v4_fast_consumed_plan_1m_forensic_v1/latest.json"
)


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"JSON object required: {path}")
    return value


def _bars(frame: pd.DataFrame) -> list[dict[str, Any]]:
    out = []
    for _, row in frame.iterrows():
        out.append({
            "open_time": row["open_time"].isoformat(),
            "high": float(row["high"]),
            "low": float(row["low"]),
        })
    return out


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--comparison", type=Path, default=DEFAULT_COMPARISON)
    parser.add_argument("--shadow", type=Path, default=DEFAULT_SHADOW)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument(
        "--holdout-watermark",
        required=True,
        help="Immutable UTC ISO timestamp; only later frozen plans count toward policy holdout.",
    )
    args = parser.parse_args()

    comparison = _json(args.comparison)
    shadow = _json(args.shadow)
    source_index = {
        str(row.get("registration_id")): row
        for row in shadow.get("rows") or []
        if isinstance(row, Mapping) and row.get("registration_id")
    }
    client = BinancePublicClient()
    now = pd.Timestamp.now(tz="UTC")
    audited = []

    for row in comparison.get("rows") or []:
        if not isinstance(row, Mapping):
            continue
        registration_id = str(row.get("registration_id") or "")
        source = source_index.get(registration_id)
        if not isinstance(source, Mapping):
            continue
        plan = source.get("shadow_plan")
        if not isinstance(plan, Mapping):
            continue
        frozen_at = pd.Timestamp(plan.get("frozen_at"))
        if frozen_at.tzinfo is None:
            frozen_at = frozen_at.tz_localize("UTC")
        else:
            frozen_at = frozen_at.tz_convert("UTC")
        horizon_end = frozen_at + pd.Timedelta(minutes=MAX_HORIZON_MIN)
        end = min(now, horizon_end)
        frame = client.get_klines_between_paginated(
            str(row.get("symbol")),
            "1m",
            frozen_at,
            end,
            max_rows=MAX_HORIZON_MIN + 5,
        )
        audited.append(audit_row(row, source, _bars(frame)))

    holdout_watermark = datetime.fromisoformat(
        str(args.holdout_watermark).replace("Z", "+00:00")
    )
    if holdout_watermark.tzinfo is None:
        holdout_watermark = holdout_watermark.replace(tzinfo=UTC)
    snapshot = build_forensic_snapshot(
        comparison,
        shadow,
        audited,
        evaluated_at=datetime.now(UTC),
        holdout_watermark=holdout_watermark,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(
        json.dumps(snapshot, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(snapshot["summary"], indent=2, sort_keys=True))
    print(f"OUTPUT={args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
