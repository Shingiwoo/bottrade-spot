#!/usr/bin/env python3
from __future__ import annotations

"""Run daily causal Capital Rotation replay from Jan-2026 to requested end."""

import argparse
from datetime import UTC, date, datetime
import gzip
import json
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.spot_v4.capital_rotation_history_v1 import read_partition
from screener_v33.spot_v4.capital_rotation_replay_v1 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    MODEL,
    SCHEMA_VERSION,
    build_replay_day,
    iter_days,
    replay_summary,
)
from screener_v33.spot_v4.capital_rotation_v1 import DailySeries

DEFAULT_DATA_ROOT = Path("/mnt/bottrade-data")
CAPITAL_REL = Path("market/binance/spot/capital_rotation_v1")
DEFAULT_TAXONOMY = ROOT / "config/spot_v4_capital_rotation_sector_taxonomy_v1.json"


def parse_date(value: str) -> date:
    return date.fromisoformat(value)


def load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    return dict(value) if isinstance(value, Mapping) else {}


def atomic_json(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    os.replace(tmp, path)


def atomic_json_gz(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    raw = (
        json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        + "\n"
    ).encode("utf-8")
    with tmp.open("wb") as fh:
        with gzip.GzipFile(filename="", fileobj=fh, mode="wb", compresslevel=6, mtime=0) as gz:
            gz.write(raw)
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


def latest_btc_day(data_root: Path) -> date:
    series = load_daily_series(data_root, ["BTCUSDT"])["BTCUSDT"]
    if not series.points:
        raise RuntimeError("BTC_DAILY_HISTORY_EMPTY")
    return datetime.fromtimestamp(
        series.points[-1].close_time_ms / 1000.0,
        tz=UTC,
    ).date()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    p.add_argument("--universe", type=Path)
    p.add_argument("--output-root", type=Path)
    p.add_argument("--start", type=parse_date, default=date(2026, 1, 1))
    p.add_argument("--end", type=parse_date)
    p.add_argument("--overwrite", action="store_true")
    p.add_argument("--summary-only", action="store_true")
    return p


def main() -> int:
    args = parser().parse_args()
    capital_root = args.data_root / CAPITAL_REL
    universe_path = args.universe or (capital_root / "control" / "universe.json")
    output_root = args.output_root or (capital_root / "replay")
    universe = load_json(universe_path)
    taxonomy = load_json(args.taxonomy)
    symbols = sorted({
        str(value).strip().upper()
        for value in (universe.get("symbols") or [])
        if str(value).strip()
    } | {"BTCUSDT"})
    if not symbols:
        raise SystemExit("UNIVERSE_EMPTY")

    end = args.end or latest_btc_day(args.data_root)
    if end < args.start:
        raise SystemExit("END_BEFORE_START")

    print(f"MODEL={MODEL}")
    print(f"SCHEMA_VERSION={SCHEMA_VERSION}")
    print(f"START={args.start}")
    print(f"END={end}")
    print(f"SYMBOLS={len(symbols)}")
    print(f"TAXONOMY_VERSION={taxonomy.get('taxonomy_version')}")
    print(f"TAXONOMY_MODE={taxonomy.get('taxonomy_mode')}")
    print(f"DECISION_AUTHORITY={DECISION_AUTHORITY}")
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")

    series_by_symbol = load_daily_series(args.data_root, symbols)
    index_rows: list[dict[str, Any]] = []
    pass_count = 0
    skip_count = 0

    for day in iter_days(args.start, end):
        detailed_path = output_root / "daily" / f"{day.isoformat()}.json.gz"
        summary_path = output_root / "summary" / f"{day.isoformat()}.json"
        if (
            not args.overwrite
            and summary_path.is_file()
            and (args.summary_only or detailed_path.is_file())
        ):
            index_rows.append(load_json(summary_path))
            skip_count += 1
            continue

        payload = build_replay_day(
            day=day,
            series_by_symbol=series_by_symbol,
            taxonomy=taxonomy,
        )
        summary = replay_summary(payload)
        summary["source_git_sha"] = universe.get("source_git_sha")
        summary["history_mode"] = "CANONICAL_SELF_DOWNLOADED"
        atomic_json(summary_path, summary)
        if not args.summary_only:
            atomic_json_gz(detailed_path, payload)
        index_rows.append(summary)
        pass_count += 1
        print(
            f"PASS {day} active={(summary.get('memory_counts') or {}).get('active_at_snapshot')} "
            f"candidates={summary.get('candidate_count')} "
            f"taxonomy={summary.get('taxonomy_coverage_pct')}"
        )

    index_payload = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "start": args.start.isoformat(),
        "end": end.isoformat(),
        "day_count": len(index_rows),
        "generated_days": pass_count,
        "skipped_existing_days": skip_count,
        "taxonomy_version": taxonomy.get("taxonomy_version"),
        "taxonomy_mode": taxonomy.get("taxonomy_mode"),
        "source_git_sha": universe.get("source_git_sha"),
        "no_lookahead_all": all(bool(row.get("no_lookahead")) for row in index_rows),
        "future_outcome_read_any": any(bool(row.get("future_outcome_read")) for row in index_rows),
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "days": index_rows,
    }
    atomic_json(output_root / "index.json", index_payload)
    print(f"GENERATED_DAYS={pass_count}")
    print(f"SKIPPED_EXISTING_DAYS={skip_count}")
    print(f"NO_LOOKAHEAD_ALL={str(index_payload['no_lookahead_all']).upper()}")
    print(f"FUTURE_OUTCOME_READ_ANY={str(index_payload['future_outcome_read_any']).upper()}")
    print(f"INDEX={output_root / 'index.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
