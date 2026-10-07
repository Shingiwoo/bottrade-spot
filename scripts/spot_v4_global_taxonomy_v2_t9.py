#!/usr/bin/env python3
from __future__ import annotations

import argparse
from datetime import date
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_history_v1 import read_partition
from screener_v33.spot_v4.capital_rotation_v1 import DailySeries
from screener_v33.spot_v4.global_taxonomy_v2_t8 import history_symbols_from_t1
from screener_v33.spot_v4.global_taxonomy_v2_t9 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    MODEL,
    SCHEMA_VERSION,
    run_t9_negative_controls,
)

DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
CAPITAL_REL = Path("market/binance/spot/capital_rotation_v1")


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    return dict(value) if isinstance(value, Mapping) else {}


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def load_daily_series(data_root: Path, symbols: list[str]) -> dict[str, DailySeries]:
    out: dict[str, DailySeries] = {}
    base = data_root / CAPITAL_REL / "normalized" / "1d"
    for symbol in symbols:
        rows: list[dict[str, Any]] = []
        directory = base / symbol
        if directory.is_dir():
            for path in sorted(directory.glob(f"{symbol}-1d-*.csv.gz")):
                rows.extend(read_partition(path))
        out[symbol] = DailySeries(rows)
    return out


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--t1", type=Path, required=True)
    p.add_argument("--t6", type=Path, required=True)
    p.add_argument("--t8", type=Path, required=True)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--evaluation-day", type=date.fromisoformat)
    p.add_argument("--prelisting-day", type=date.fromisoformat)
    return p


def main() -> int:
    args = parser().parse_args()
    t1 = load_json(args.t1)
    t6 = load_json(args.t6)
    t8 = load_json(args.t8)
    symbols = history_symbols_from_t1(t1)

    evaluation_day = args.evaluation_day or date.fromisoformat(str(t8.get("end")))
    prelisting_day = args.prelisting_day or date.fromisoformat(str(t8.get("start")))
    if prelisting_day >= evaluation_day:
        raise SystemExit("T9_PRELISTING_DAY_MUST_PRECEDE_EVALUATION_DAY")

    print(f"MODEL={MODEL}")
    print(f"SCHEMA_VERSION={SCHEMA_VERSION}")
    print(f"EVALUATION_DAY={evaluation_day}")
    print(f"PRELISTING_DAY={prelisting_day}")
    print(f"HISTORY_SERIES={len(symbols)}")
    print(f"DECISION_AUTHORITY={DECISION_AUTHORITY}")
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")

    series_by_symbol = load_daily_series(args.data_root, symbols)
    out = run_t9_negative_controls(
        evaluation_day=evaluation_day,
        prelisting_day=prelisting_day,
        series_by_symbol=series_by_symbol,
        t6=t6,
        t8_gate=t8,
    )
    atomic_json(args.output, out)

    for name, row in out["controls"].items():
        print(
            f"CONTROL={name} "
            f"PASS={str(bool(row.get('pass'))).upper()} "
            f"SYMBOL={row.get('symbol')}"
        )
    print(f"NEGATIVE_CONTROL_COUNT={out['negative_control_count']}")
    print(f"NEGATIVE_CONTROL_PASS_COUNT={out['negative_control_pass_count']}")
    print(f"NEGATIVE_CONTROLS_ALL_PASS={str(out['negative_controls_all_pass']).upper()}")
    print("TAXONOMY_EXHAUSTIVE=FALSE")
    print(f"T9_STATUS={out['t9_status']}")
    print("FINAL_STATUS=" + (
        "PASS_GLOBAL_TAXONOMY_V2_T9_NEGATIVE_CONTROLS"
        if out["t9_status"] == "PASS"
        else "FAIL_GLOBAL_TAXONOMY_V2_T9_NEGATIVE_CONTROLS"
    ))
    return 0 if out["t9_status"] == "PASS" else 2


if __name__ == "__main__":
    raise SystemExit(main())
