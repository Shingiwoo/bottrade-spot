#!/usr/bin/env python3
from __future__ import annotations

"""Bounded-memory launcher for the validated Spot V4 12-month replay V1.

Only the historical discovery ticker-series representation is replaced.  The
validated V1 contract, universe freeze, admissions, leader rotation, episode
coalescing, persistent acceptance, room/risk/SMC/chase evaluation, terminal
features, outcomes and reporting remain owned by the V1 module.

V1 materializes every hourly point as a nested Python dict.  That is convenient
for a smoke cohort but can consume several GiB for a one-year, full-market run.
This launcher stores the same rolling 24h ticker values in compact pandas
columns and materializes one ticker dict per symbol only when an hourly value
actually advances.
"""

from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any, Mapping

import pandas as pd

from scripts import spot_v4_terminal_impulse_historical_replay_12m_v1 as hist

MODEL = "SPOT_V4_TERMINAL_IMPULSE_HISTORICAL_REPLAY_12M_V1_BOUNDED"
SCHEMA_VERSION = "1.0.0"
BASE_MODEL = hist.MODEL
BASE_SCHEMA_VERSION = hist.SCHEMA_VERSION
READ_ONLY = True
EXECUTION_EFFECT = "NONE"
PRODUCTION_GATE_CHANGE = "NO"
THRESHOLD_CHANGE = "NO"
COHORT_RESET = "NO"
DISCOVERY_SEMANTICS_CHANGE = "NO"
TICKER_SERIES_STORAGE = "PANDAS_COLUMNAR_NO_PER_BAR_NESTED_DICTS"

_COMPILED_COLUMNS = (
    "available_at",
    "lastPrice",
    "priceChangePercent",
    "quoteVolume",
    "volume",
    "count",
    "highPrice",
    "lowPrice",
)


def compile_hourly_ticker_frame(
    frame: pd.DataFrame,
    symbol: str,
    start: datetime,
    end: datetime,
) -> pd.DataFrame:
    """Compile the exact V1 historical 24h ticker semantics columnarly."""
    work = hist.normalize_hourly(frame)
    if len(work) < 25:
        return pd.DataFrame(columns=_COMPILED_COLUMNS)

    close = work["close"].astype(float)
    prior = close.shift(24)
    qv = work["quote_volume"].astype(float).rolling(24, min_periods=24).sum()
    vol = work["volume"].astype(float).rolling(24, min_periods=24).sum()
    trades = work["trades"].astype(float).rolling(24, min_periods=24).sum()
    high = work["high"].astype(float).rolling(24, min_periods=24).max()
    low = work["low"].astype(float).rolling(24, min_periods=24).min()

    available = pd.to_datetime(work["close_time"], utc=True)
    start_ts = pd.Timestamp(start)
    end_ts = pd.Timestamp(end)
    if start_ts.tzinfo is None:
        start_ts = start_ts.tz_localize("UTC")
    else:
        start_ts = start_ts.tz_convert("UTC")
    if end_ts.tzinfo is None:
        end_ts = end_ts.tz_localize("UTC")
    else:
        end_ts = end_ts.tz_convert("UTC")

    valid = prior.notna() & (available >= start_ts) & (available < end_ts)
    result = pd.DataFrame({
        "available_at": available,
        "lastPrice": close,
        "priceChangePercent": (close / prior - 1.0) * 100.0,
        "quoteVolume": qv,
        "volume": vol,
        "count": trades,
        "highPrice": high,
        "lowPrice": low,
    }).loc[valid, list(_COMPILED_COLUMNS)]

    numeric = [
        "lastPrice", "priceChangePercent", "quoteVolume", "volume",
        "count", "highPrice", "lowPrice",
    ]
    result[numeric] = result[numeric].apply(pd.to_numeric, errors="coerce")
    result = result.dropna(subset=list(_COMPILED_COLUMNS)).reset_index(drop=True)
    return result


def ticker_from_compiled_row(symbol: str, row: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "lastPrice": str(float(row["lastPrice"])),
        "priceChangePercent": str(float(row["priceChangePercent"])),
        "quoteVolume": str(float(row["quoteVolume"])),
        "volume": str(float(row["volume"])),
        "count": str(int(float(row["count"]))),
        "highPrice": str(float(row["highPrice"])),
        "lowPrice": str(float(row["lowPrice"])),
        "ticker_provenance": "DERIVED_FROM_CLOSED_1H_24H",
        "historical_spread_evidence": "UNAVAILABLE",
    }


def build_episodes_bounded(
    *,
    runtime: Mapping[str, Any],
    cache_dir: Path,
    universe: list[str],
    start: datetime,
    end: datetime,
    checkpoint_minutes: int,
    discovery_scope: str,
    persistence_path: Path,
    gap_minutes: int,
    max_hours: float,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """V1 build_episodes semantics with bounded columnar ticker storage."""
    series: dict[str, pd.DataFrame] = {}
    total_series_rows = 0
    for symbol in universe:
        compiled = compile_hourly_ticker_frame(
            hist.load_hourly(hist.cache_path(cache_dir, symbol)),
            symbol,
            start,
            end,
        )
        series[symbol] = compiled
        total_series_rows += len(compiled)

    positions = {symbol: 0 for symbol in universe}
    latest: dict[str, dict[str, Any]] = {}
    persistence: dict[str, dict[str, Any]] = {}
    episodes: list[dict[str, Any]] = []
    opened: dict[str, dict[str, Any]] = {}
    source_counts = Counter()
    availability: set[str] = set()
    checkpoints = hist.checkpoint_range(start, end, checkpoint_minutes)

    for at in checkpoints:
        at_ts = pd.Timestamp(at)
        if at_ts.tzinfo is None:
            at_ts = at_ts.tz_localize("UTC")
        else:
            at_ts = at_ts.tz_convert("UTC")

        for symbol in universe:
            table = series[symbol]
            if table.empty:
                continue
            previous = positions[symbol]
            advanced = int(table["available_at"].searchsorted(at_ts, side="right"))
            if advanced <= previous:
                continue
            row = table.iloc[advanced - 1]
            latest[symbol] = ticker_from_compiled_row(symbol, row)
            availability.add(symbol)
            positions[symbol] = advanced

        tickers = list(latest.values())
        if not tickers:
            continue

        _policy, main = runtime["build_main_admission_policy"](tickers, None)
        gainers = runtime["select_gainer_diagnostic_candidates"](tickers)
        ranked = sorted(
            tickers,
            key=lambda item: float(item.get("priceChangePercent", 0) or 0),
            reverse=True,
        )
        persisted = hist.update_gainer_persistence_memory(
            persistence,
            ranked,
            observed_at=at,
            config=runtime["CONFIG"],
        )
        leader = runtime["build_leader_rotation_candidates"](
            tickers,
            persisted,
        ).get("candidates", [])
        pump = [
            item for item in tickers
            if runtime["pump_universe_eligible"](
                float(item.get("priceChangePercent", 0) or 0),
                float(item.get("quoteVolume", 0) or 0),
            )
        ]
        pump = runtime["select_pump_candidates"](pump, None)
        selected = hist.anchor_sources_for_checkpoint(
            main_candidates=main,
            gainer_candidates=gainers,
            leader_candidates=list(leader),
            pump_candidates=pump,
            discovery_scope=discovery_scope,
        )
        source_counts.update(
            source for sources in selected.values() for source in sources
        )
        hist.coalesce_selection(
            episodes,
            opened,
            selected_sources=selected,
            tickers={str(item["symbol"]): item for item in tickers},
            at=at,
            gap_minutes=gap_minutes,
            max_hours=max_hours,
        )

    result = hist.finalize_episodes(episodes, opened)
    hist.atomic_json(
        persistence_path,
        {"schema_version": "1.0.0", "symbols": persistence},
    )
    return result, {
        "checkpoint_count": len(checkpoints),
        "historically_available_symbol_count": len(availability),
        "episode_count": len(result),
        "selection_source_counts": dict(source_counts),
        "discovery_scope": discovery_scope,
        "ticker_series_storage": TICKER_SERIES_STORAGE,
        "ticker_series_row_count": total_series_rows,
        "bounded_memory_runner": True,
        "discovery_semantics_change": DISCOVERY_SEMANTICS_CHANGE,
    }


def install_bounded_patch() -> None:
    hist.build_episodes = build_episodes_bounded


def main() -> int:
    install_bounded_patch()
    return hist.main()


if __name__ == "__main__":
    raise SystemExit(main())
