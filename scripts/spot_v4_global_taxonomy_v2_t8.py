#!/usr/bin/env python3
from __future__ import annotations


import argparse
from datetime import UTC, date, datetime
import hashlib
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
from screener_v33.spot_v4.global_taxonomy_v2_t8 import (
    DECISION_AUTHORITY,
    EXECUTION_EFFECT,
    MODEL,
    SCHEMA_VERSION,
    TAXONOMY_APPLICATION_MODE,
    audit_history_manifests,
    build_t8_replay_day,
    replay_day_summary,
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


def latest_btc_day(data_root: Path) -> date:
    series = load_daily_series(data_root, ["BTCUSDT"])["BTCUSDT"]
    if not series.points:
        raise RuntimeError("BTC_DAILY_HISTORY_EMPTY")
    return datetime.fromtimestamp(series.points[-1].close_time_ms / 1000.0, tz=UTC).date()


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=MODEL)
    p.add_argument("--t6", type=Path, required=True)
    p.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    p.add_argument("--t1", type=Path, required=True)
    p.add_argument("--output-dir", type=Path, required=True)
    p.add_argument("--start", type=date.fromisoformat, default=date(2026, 1, 1))
    p.add_argument("--end", type=date.fromisoformat)
    return p


def main() -> int:
    args = parser().parse_args()
    t6 = load_json(args.t6)
    capital_root = args.data_root / CAPITAL_REL
    t1 = load_json(args.t1)
    active_rows = [
        row for row in (t1.get("registry") or [])
        if isinstance(row, Mapping) and bool(row.get("active_at_snapshot"))
    ]
    symbols = sorted({
        str(row.get("symbol") or "").strip().upper()
        for row in active_rows
        if str(row.get("symbol") or "").strip()
    } | {"BTCUSDT"})
    expected_active = int((t1.get("counts") or {}).get("active_universe") or 0)
    if expected_active <= 0 or len(active_rows) != expected_active:
        raise SystemExit("T1_ACTIVE_UNIVERSE_MISMATCH")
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
    print(f"TAXONOMY_APPLICATION_MODE={TAXONOMY_APPLICATION_MODE}")
    print("TAXONOMY_POINT_IN_TIME_CLAIMED=FALSE")
    print(f"DECISION_AUTHORITY={DECISION_AUTHORITY}")
    print(f"EXECUTION_EFFECT={EXECUTION_EFFECT}")

    manifest_audit = audit_history_manifests(data_root=args.data_root, symbols=symbols)
    atomic_json(args.output_dir / "history_manifest_audit.json", manifest_audit)
    for interval, row in (manifest_audit.get("intervals") or {}).items():
        print(
            f"MANIFEST_{interval.upper()}="
            f"{row.get('manifests_available')}/{row.get('symbols_requested')} "
            f"GAPS={row.get('partition_gap_count')} "
            f"MISSING={row.get('missing_manifest_count')} "
            f"PASS={str(bool(row.get('pass'))).upper()}"
        )
    if not manifest_audit.get("pass"):
        print("FINAL_STATUS=FAIL_T8_HISTORY_MANIFEST_AUDIT")
        return 2

    series_by_symbol = load_daily_series(args.data_root, symbols)
    summaries: list[dict[str, Any]] = []
    current = args.start
    while current <= end:
        payload = build_t8_replay_day(day=current, series_by_symbol=series_by_symbol, t6=t6)
        summary = replay_day_summary(payload)
        summaries.append(summary)
        atomic_json(args.output_dir / "summary" / f"{current.isoformat()}.json", summary)
        print(
            f"PASS {current} "
            f"active={summary.get('active_market_symbols')} "
            f"primary={summary.get('historical_primary_members')} "
            f"unclassified={summary.get('historical_unclassified_count')} "
            f"metrics={str(summary.get('sector_metrics_sha256') or '')[:12]}"
        )
        current = date.fromordinal(current.toordinal() + 1)


    taxonomy_versions = sorted({str(row.get("taxonomy_version")) for row in summaries})
    taxonomy_hashes = sorted({str(row.get("taxonomy_sha256")) for row in summaries})
    replay_hash = hashlib.sha256(
        json.dumps(summaries, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    result = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "start": args.start.isoformat(),
        "end": end.isoformat(),
        "day_count": len(summaries),
        "universe_symbol_count": len(symbols),
        "history_manifest_audit_pass": True,
        "taxonomy_versions": taxonomy_versions,
        "taxonomy_hashes": taxonomy_hashes,
        "taxonomy_frozen_single_version": (
            len(taxonomy_versions) == 1 and len(taxonomy_hashes) == 1
        ),
        "taxonomy_application_mode": TAXONOMY_APPLICATION_MODE,
        "taxonomy_point_in_time_claimed": False,
        "retrospective_mapping_days": sum(
            row.get("taxonomy_known_at_market_snapshot") is False
            for row in summaries
        ),
        "historical_market_no_lookahead_all": all(
            bool(row.get("historical_market_no_lookahead"))
            for row in summaries
        ),
        "future_outcome_read_any": any(
            bool(row.get("future_outcome_read"))
            for row in summaries
        ),
        "historical_unclassified_max": max(
            (int(row.get("historical_unclassified_count") or 0) for row in summaries),
            default=0,
        ),
        "all_daily_audits_pass": all(
            bool(row.get("audit_pass")) for row in summaries
        ),
        "sector_replay_sha256": replay_hash,
        "taxonomy_exhaustive": False,
        "decision_authority": DECISION_AUTHORITY,
        "execution_effect": EXECUTION_EFFECT,
        "days": summaries,
    }

    if not result["taxonomy_frozen_single_version"]:
        raise SystemExit("T8_TAXONOMY_NOT_FROZEN")
    if not result["historical_market_no_lookahead_all"]:
        raise SystemExit("T8_NO_LOOKAHEAD_FAIL")
    if result["future_outcome_read_any"]:
        raise SystemExit("T8_FUTURE_OUTCOME_READ_FAIL")
    if result["historical_unclassified_max"] != 0:
        raise SystemExit("T8_HISTORICAL_UNCLASSIFIED_FAIL")
    if not result["all_daily_audits_pass"]:
        raise SystemExit("T8_DAILY_AUDIT_FAIL")

    result["t8_status"] = "PASS"
    atomic_json(args.output_dir / "latest.json", result)
    print(f"DAYS={len(summaries)}")
    print("TAXONOMY_FROZEN_SINGLE_VERSION=TRUE")
    print("HISTORICAL_MARKET_NO_LOOKAHEAD_ALL=TRUE")
    print("FUTURE_OUTCOME_READ_ANY=FALSE")
    print("HISTORICAL_UNCLASSIFIED_MAX=0")
    print(f"SECTOR_REPLAY_SHA256={replay_hash}")
    print("TAXONOMY_EXHAUSTIVE=FALSE")
    print("FINAL_STATUS=PASS_GLOBAL_TAXONOMY_V2_T8_HISTORICAL_SECTOR_REPLAY")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
