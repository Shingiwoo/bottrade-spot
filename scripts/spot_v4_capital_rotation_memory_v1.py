#!/usr/bin/env python3
from __future__ import annotations

"""Build deterministic 4x30D Capital Rotation memory from normalized 1D store."""

import argparse
from datetime import UTC, date, datetime, time
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_history_v1 import (
    read_partition,
)
from screener_v33.spot_v4.capital_rotation_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    MODEL,
    SCHEMA_VERSION,
    DailySeries,
    build_historical_memory_snapshot,
)

DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
CAPITAL_REL = Path("market/binance/spot/capital_rotation_v1")


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def load_json(path: Path) -> dict[str, Any]:
    if not path.is_file():
        return {}
    value = json.loads(path.read_text(encoding="utf-8"))
    return dict(value) if isinstance(value, Mapping) else {}


def parse_observed(value: str) -> int:
    raw = value.strip()
    if len(raw) == 10:
        day = date.fromisoformat(raw)
        stamp = datetime.combine(day, time(23, 59, 59, 999000), tzinfo=UTC)
    else:
        stamp = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            stamp = stamp.replace(tzinfo=UTC)
        stamp = stamp.astimezone(UTC)
    return int(stamp.timestamp() * 1000)


def load_daily_series(data_root: Path, symbol: str) -> DailySeries:
    base = (
        data_root
        / CAPITAL_REL
        / "normalized"
        / "1d"
        / symbol
    )
    rows: list[dict[str, Any]] = []
    if base.is_dir():
        for path in sorted(base.glob(f"{symbol}-1d-*.csv.gz")):
            rows.extend(read_partition(path))
    return DailySeries(rows)


def latest_btc_close_ms(data_root: Path) -> int:
    series = load_daily_series(data_root, "BTCUSDT")
    if not series.points:
        raise RuntimeError("BTC_DAILY_HISTORY_EMPTY")
    return series.points[-1].close_time_ms


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--universe", type=Path)
    p.add_argument("--output-root", type=Path)
    p.add_argument("--observed-at")
    p.add_argument("--symbols", nargs="*")
    return p


def main() -> int:
    args = parser().parse_args()
    capital_root = args.data_root / CAPITAL_REL
    universe_path = args.universe or (capital_root / "control" / "universe.json")
    output_root = args.output_root or (capital_root / "memory")
    universe = load_json(universe_path)

    if args.symbols:
        symbols = sorted({str(x).strip().upper() for x in args.symbols if str(x).strip()})
        symbol_source = "CLI"
    else:
        symbols = [
            str(x).strip().upper()
            for x in (universe.get("symbols") or [])
            if str(x).strip()
        ]
        symbol_source = "UNIVERSE_MANIFEST"
    if "BTCUSDT" not in symbols:
        symbols.append("BTCUSDT")
    symbols = sorted(set(symbols))

    observed_at_ms = (
        parse_observed(args.observed_at)
        if args.observed_at
        else latest_btc_close_ms(args.data_root)
    )

    series_by_symbol = {
        symbol: load_daily_series(args.data_root, symbol)
        for symbol in symbols
    }
    snapshot = build_historical_memory_snapshot(
        series_by_symbol,
        observed_at_ms=observed_at_ms,
    )
    snapshot["symbol_source"] = symbol_source
    snapshot["source_git_sha"] = universe.get("source_git_sha")
    snapshot["history_mode"] = "CANONICAL_SELF_DOWNLOADED"

    day = datetime.fromtimestamp(observed_at_ms / 1000.0, tz=UTC).date().isoformat()
    snapshot_path = output_root / "snapshots" / f"{day}.json"
    latest_path = output_root / "latest.json"
    coverage_path = output_root / "coverage.json"

    atomic_json(snapshot_path, snapshot)
    atomic_json(latest_path, snapshot)
    atomic_json(
        coverage_path,
        {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "snapshot_at": snapshot["snapshot_at"],
            "source_git_sha": snapshot.get("source_git_sha"),
            "counts": snapshot["counts"],
            "coverage_gaps": snapshot["coverage_gaps"],
            "no_lookahead": snapshot["no_lookahead"],
            "decision_authority": DECISION_AUTHORITY,
            "execution_effect": EXECUTION_EFFECT,
        },
    )

    print(f"MODEL={MODEL}")
    print(f"SCHEMA_VERSION={SCHEMA_VERSION}")
    print(f"SNAPSHOT_AT={snapshot['snapshot_at']}")
    print(f"MAX_SOURCE_TIMESTAMP={snapshot['max_source_timestamp']}")
    print(f"NO_LOOKAHEAD={str(snapshot['no_lookahead']).upper()}")
    print(f"ROWS={snapshot['counts']['rows']}")
    print(f"ACTIVE={snapshot['counts']['active_at_snapshot']}")
    print(f"HISTORY_ELIGIBLE={snapshot['counts']['rotation_history_eligible']}")
    print(f"COVERAGE_GAPS={snapshot['counts']['coverage_gaps']}")
    print(f"DECISION_AUTHORITY={DECISION_AUTHORITY}")
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")
    print(f"LATEST={latest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
