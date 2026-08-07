from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any, Mapping

import pandas as pd

from .client import BinancePublicClient
from .config import CONFIG, EvaluationContext


@dataclass(frozen=True, slots=True)
class SymbolMarketSnapshot:
    symbol: str
    ticker: Mapping[str, Any]
    as_of: pd.Timestamp
    loaded_at: pd.Timestamp
    frames: Mapping[str, pd.DataFrame]

    def frame(self, interval: str) -> pd.DataFrame:
        return self.frames[interval]


MAIN_INTERVALS: dict[str, int] = {
    "1d": int(CONFIG["KLINE_1D_LIMIT"]),
    "4h": int(CONFIG["KLINE_4H_LIMIT"]),
    "1h": int(CONFIG["KLINE_1H_LIMIT"]),
    "15m": int(CONFIG["KLINE_15M_LIMIT"]),
}

PUMP_INTERVALS: dict[str, int] = {
    "1w": 52,
    # Keep shared HTF history at Main depth. A promoted Pump symbol then
    # requires exactly one additional frame: 15m.
    "1d": int(CONFIG["KLINE_1D_LIMIT"]),
    "4h": int(CONFIG["KLINE_4H_LIMIT"]),
    "1h": int(CONFIG["KLINE_1H_LIMIT"]),
}


def required_intervals(
    need_main: bool,
    need_pump: bool,
) -> dict[str, int]:
    requirements: dict[str, int] = {}
    if need_main:
        requirements.update(MAIN_INTERVALS)
    if need_pump:
        for interval, limit in PUMP_INTERVALS.items():
            requirements[interval] = max(
                requirements.get(interval, 0),
                int(limit),
            )
    return requirements


def load_symbol_snapshot(
    client: BinancePublicClient,
    symbol: str,
    ticker: dict[str, Any],
    context: EvaluationContext,
    need_main: bool,
    need_pump: bool,
) -> SymbolMarketSnapshot:
    requirements = required_intervals(need_main, need_pump)
    frames = {
        interval: client.get_klines(
            symbol,
            interval,
            limit,
            context.as_of,
        )
        for interval, limit in requirements.items()
    }
    return SymbolMarketSnapshot(
        symbol=symbol,
        ticker=MappingProxyType(dict(ticker)),
        as_of=context.as_of,
        loaded_at=pd.Timestamp.now(tz="UTC"),
        frames=MappingProxyType(frames),
    )
def augment_snapshot_for_main(
    client: BinancePublicClient,
    snapshot: SymbolMarketSnapshot,
    context: EvaluationContext,
) -> tuple[SymbolMarketSnapshot, list[str]]:
    """Add only Main intervals absent from an immutable Pump snapshot."""
    frames = dict(snapshot.frames)
    fetched: list[str] = []
    for interval, limit in MAIN_INTERVALS.items():
        if interval in frames:
            continue
        frames[interval] = client.get_klines(
            snapshot.symbol,
            interval,
            limit,
            context.as_of,
        )
        fetched.append(interval)
    return (
        SymbolMarketSnapshot(
            symbol=snapshot.symbol,
            ticker=snapshot.ticker,
            as_of=snapshot.as_of,
            loaded_at=pd.Timestamp.now(tz="UTC"),
            frames=MappingProxyType(frames),
        ),
        fetched,
    )
