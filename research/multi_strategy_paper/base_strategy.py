"""Base strategy contract for the Spot V4 Multi-Strategy Paper Engine.

Every plugin implements two methods:
  evaluate_entry(symbol, ctx, state) -> EntrySignal | None
  evaluate_exit(symbol, position, ctx, state) -> ExitSignal | None

The runner owns wallet, position size, fees, persistence and Telegram alerts.
Plugins own entry and exit rules only (100% full exit at signal).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Mapping


@dataclass(frozen=True)
class EntrySignal:
    entry_price: float
    stop_price: float
    risk_pct: float
    reason: str


@dataclass(frozen=True)
class ExitSignal:
    exit_price: float
    reason: str


@dataclass
class PositionState:
    symbol: str
    entry_price: float
    stop_price: float
    init_risk: float
    highest_price: float
    entry_bar_open_time: int
    entry_at: str
    reason: str = ""
    extra: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "entry_price": self.entry_price,
            "stop_price": self.stop_price,
            "init_risk": self.init_risk,
            "highest_price": self.highest_price,
            "entry_bar_open_time": self.entry_bar_open_time,
            "entry_at": self.entry_at,
            "reason": self.reason,
            **self.extra,
        }


class BaseStrategy(ABC):
    """Plugin contract. Subclasses must set STRATEGY_ID."""

    STRATEGY_ID: str = ""
    REQUIRED_TIMEFRAMES: tuple[str, ...] = ()

    def __init__(self, strategy_id: str, config: Mapping[str, Any]):
        self.strategy_id = strategy_id
        self.config = dict(config)

    @abstractmethod
    def prepare_symbol(
        self,
        symbol: str,
        frames: Mapping[str, Any],
        tick_size: float | None,
    ) -> dict[str, Any]:
        """Build closed-bar context for one symbol from internal klines frames."""

    @abstractmethod
    def evaluate_entry(
        self,
        symbol: str,
        ctx: Mapping[str, Any],
        state: dict[str, Any],
    ) -> EntrySignal | None:
        """Return an entry signal on the closed candle, or None."""

    @abstractmethod
    def evaluate_exit(
        self,
        symbol: str,
        position: Mapping[str, Any],
        ctx: Mapping[str, Any],
        state: dict[str, Any],
    ) -> ExitSignal | None:
        """Return a 100% full exit signal on the closed candle, or None."""
