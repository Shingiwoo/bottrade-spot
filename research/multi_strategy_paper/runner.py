#!/usr/bin/env python3
"""Spot V4 Multi-Strategy Paper Engine (forward-only, plugin based).

Reuses internal bottrade-spot modules from the active release:
  - screener_v33.client.BinancePublicClient (klines + exchangeInfo via UDS broker)
  - screener_v33.spot_v4.s8_telegram_uds_client_v1.candidate_notify
  - screener_v33.spot_v4.canonical_signal_dev_paper_v1 (_net_return_pct, fee rates)
  - screener_v33.spot_v4.multi_strategy_paper (normalize_price_to_tick, parse_timestamp)

State root: /mnt/spot/research/multi_strategy_paper
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from datetime import UTC, datetime, timedelta
import fcntl
import hashlib
import html
import json
import math
import os
from pathlib import Path
import sys
from typing import Any, Mapping

ROOT = Path(__file__).resolve().parent
APP_ROOT = Path(
    os.environ.get(
        "SPOT_V4_MULTI_STRATEGY_APP_ROOT",
        "/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d/app",
    )
)
if str(APP_ROOT) not in sys.path:
    sys.path.insert(0, str(APP_ROOT))
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

MODEL = "SPOT_V4_MULTI_STRATEGY_PAPER_V1"
SCHEMA_VERSION = "1.0.0"
KLINE_LIMIT = {"1h": 200, "15m": 200, "1m": 200, "30m": 200, "45m": 200, "4h": 200}
DEFAULT_SETTINGS = {
    "ready_feed": "/var/lib/bottrade-spot-s8/paper/ready_feed.json",
    "telegram_route": "/var/lib/bottrade-spot-s8/paper/telegram/route.json",
    "telegram_enabled": True,
    "candidate_lookback_hours": 24,
    "execution_tf_seconds": 3600,
    "entry_delay_seconds": 0,
    "watch_all_feed_symbols": False,
    "state_dir": "states",
    "trades_file": "trades.jsonl",
    "summary_file": "multi_strategy_summary.json",
}


def _parse_dt(value: Any) -> datetime | None:
    if value in (None, ""):
        return None
    if isinstance(value, datetime):
        dt = value
    else:
        try:
            dt = datetime.fromisoformat(str(value).strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None or dt.utcoffset() is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(UTC)


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    return dt.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _timeframe_ms(timeframe: str) -> int:
    text = str(timeframe or "").strip().lower()
    units = {"m": 60_000, "h": 3_600_000, "d": 86_400_000, "w": 604_800_000}
    if len(text) < 2 or text[-1] not in units:
        raise ValueError(f"TIMEFRAME_UNSUPPORTED:{timeframe}")
    amount = int(text[:-1])
    if amount <= 0:
        raise ValueError(f"TIMEFRAME_INVALID:{timeframe}")
    return amount * units[text[-1]]


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.chmod(tmp, 0o640)
    os.replace(tmp, path)


def _append_jsonl(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(value, ensure_ascii=False, sort_keys=True) + "\n")
        handle.flush()
        os.fsync(handle.fileno())


@contextmanager
def _cycle_lock(root: Path):
    root.mkdir(parents=True, exist_ok=True)
    lock_path = root / ".runner.lock"
    with lock_path.open("a+", encoding="utf-8") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _load_registry(path: Path) -> dict[str, Any]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        raise ValueError("REGISTRY_NOT_OBJECT")
    strategies = raw.get("strategies")
    if not isinstance(strategies, list):
        raise ValueError("REGISTRY_STRATEGIES_MISSING")
    settings = dict(DEFAULT_SETTINGS)
    if isinstance(raw.get("settings"), Mapping):
        settings.update(dict(raw["settings"]))
    return {"settings": settings, "strategies": strategies}


def _load_candidates(
    feed_path: Path,
    *,
    now: datetime,
    lookback_hours: float,
    open_symbols: set[str],
    watch_all: bool = False,
) -> tuple[list[str], dict[str, Any]]:
    raw = json.loads(feed_path.read_text(encoding="utf-8"))
    signals = raw.get("signals") if isinstance(raw, Mapping) else None
    if not isinstance(signals, list):
        raise ValueError("READY_FEED_SIGNALS_MISSING")
    cutoff = now - timedelta(hours=float(lookback_hours))
    eligible: set[str] = set()
    for row in signals:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").strip().upper()
        if not symbol:
            continue
        if watch_all:
            eligible.add(symbol)
            continue
        stamp = _parse_dt(row.get("ready_at") or row.get("decision_at"))
        if stamp is not None and stamp >= cutoff:
            eligible.add(symbol)
    symbols = sorted(eligible | {s for s in open_symbols if s})
    meta = {
        "feed_signals": len(signals),
        "lookback_hours": float(lookback_hours),
        "recent_symbols": len(eligible),
        "open_position_symbols": len(open_symbols),
        "candidate_symbols": len(symbols),
        "watch_all_feed_symbols": bool(watch_all),
    }
    return symbols, meta


def _tick_size_from_exchange_info(info: Mapping[str, Any] | None) -> float | None:
    if not isinstance(info, Mapping):
        return None
    for row in info.get("filters") or []:
        if isinstance(row, Mapping) and str(row.get("filterType") or "") == "PRICE_FILTER":
            try:
                tick = float(row.get("tickSize"))
            except (TypeError, ValueError):
                return None
            return tick if tick > 0 and math.isfinite(tick) else None
    return None


def _load_tick_sizes(
    client,
    symbols: list[str],
    errors: list[str],
    *,
    cache_path: Path | None = None,
    now: datetime | None = None,
    dry_run: bool = False,
) -> dict[str, float]:
    if not symbols:
        return {}
    now = now or datetime.now(UTC)
    cached: dict[str, float] = {}
    fetched_at: datetime | None = None
    if cache_path is not None and cache_path.is_file():
        try:
            raw = json.loads(cache_path.read_text(encoding="utf-8"))
            fetched_at = _parse_dt(raw.get("fetched_at"))
            cached = {
                str(k): float(v) for k, v in (raw.get("tick_sizes") or {}).items()
                if isinstance(v, (int, float)) and float(v) > 0
            }
        except (OSError, ValueError, TypeError):
            cached = {}
            fetched_at = None
    fresh = (
        fetched_at is not None
        and (now - fetched_at) < timedelta(hours=24)
        and all(symbol in cached for symbol in symbols)
    )
    if fresh:
        return {symbol: cached[symbol] for symbol in symbols if symbol in cached}
    try:
        info = client.get_spot_exchange_info()
    except Exception as exc:  # noqa: BLE001
        errors.append(f"EXCHANGE_INFO_FAILED:{type(exc).__name__}:{exc}")
        return {symbol: cached[symbol] for symbol in symbols if symbol in cached}
    result: dict[str, float] = dict(cached)
    for symbol in symbols:
        tick = _tick_size_from_exchange_info(info.get(symbol))
        if tick is not None:
            result[symbol] = tick
    if cache_path is not None and not dry_run:
        try:
            _atomic_json(cache_path, {"fetched_at": _iso(now), "tick_sizes": result})
        except OSError:
            pass
    return {symbol: result[symbol] for symbol in symbols if symbol in result}


class TelegramNotifier:
    def __init__(self, *, enabled: bool, route_path: Path):
        self.enabled = bool(enabled)
        self.route_path = route_path
        self._route: dict[str, Any] | None = None
        self.errors: list[str] = []

    def _load_route(self) -> dict[str, Any] | None:
        if self._route is not None:
            return self._route
        try:
            raw = json.loads(self.route_path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            self.errors.append(f"ROUTE_UNAVAILABLE:{type(exc).__name__}")
            return None
        if not isinstance(raw, Mapping) or not raw.get("chat_id") or raw.get("message_thread_id") is None:
            self.errors.append("ROUTE_EXPLICIT_CHAT_OR_THREAD_MISSING")
            return None
        try:
            self._route = {
                "chat_id": str(raw["chat_id"]),
                "message_thread_id": int(raw["message_thread_id"]),
            }
        except (TypeError, ValueError):
            self.errors.append("ROUTE_INVALID")
            return None
        return self._route

    def send(self, text: str, *, delivery_key: str) -> bool:
        if not self.enabled:
            return False
        route = self._load_route()
        if route is None:
            return False
        try:
            from screener_v33.spot_v4.s8_telegram_uds_client_v1 import candidate_notify

            candidate_notify(
                "sendMessage",
                {
                    "chat_id": route["chat_id"],
                    "message_thread_id": route["message_thread_id"],
                    "text": text[:4096],
                    "parse_mode": "HTML",
                    "disable_web_page_preview": True,
                },
                delivery_key=delivery_key,
            )
            return True
        except Exception as exc:  # noqa: BLE001
            self.errors.append(f"TELEGRAM_SEND_FAILED:{type(exc).__name__}:{exc}")
            return False


def _new_strategy_state(config: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "model": MODEL,
        "strategy_id": config["strategy_id"],
        "timeframe": config["timeframe"],
        "wallet": {
            "initial_capital": float(config["initial_capital"]),
            "alloc_per_trade": float(config["alloc_per_trade"]),
            "max_positions": int(config["max_positions"]),
            "fee_pct": float(config["fee_pct"]),
            "realized_pnl": 0.0,
        },
        "positions": {},
        "symbols": {},
        "stats": {
            "trades": 0,
            "wins": 0,
            "losses": 0,
            "gross_profit": 0.0,
            "gross_loss": 0.0,
            "net_pnl": 0.0,
        },
        "last_cycle": {},
    }


def _wallet_view(state: Mapping[str, Any]) -> dict[str, Any]:
    wallet = state["wallet"]
    positions = state["positions"]
    alloc = float(wallet["alloc_per_trade"])
    reserved = alloc * len(positions)
    initial = float(wallet["initial_capital"])
    realized = float(wallet.get("realized_pnl") or 0.0)
    cash = initial - reserved + realized
    unrealized = 0.0
    for pos in positions.values():
        mark = float(pos.get("last_price") or pos["entry_price"])
        unrealized += alloc * (mark / float(pos["entry_price"]) - 1.0)
    equity = cash + reserved + unrealized
    return {
        "initial_capital": round(initial, 6),
        "cash": round(cash, 6),
        "reserved": round(reserved, 6),
        "realized_pnl": round(realized, 6),
        "unrealized_pnl": round(unrealized, 6),
        "equity": round(equity, 6),
        "return_pct": round((equity / initial - 1.0) * 100.0, 6) if initial else None,
    }


def _telegram_buy_text(strategy_id: str, symbol: str, timeframe: str, sig, cfg) -> str:
    return (
        f"🟢 <b>BUY 100%</b> [{html.escape(strategy_id)}]\n"
        f"Symbol: <b>{html.escape(symbol)}</b> · TF {html.escape(timeframe)}\n"
        f"Entry: {sig.entry_price:.8g} · Stop: {sig.stop_price:.8g} · Risk: {sig.risk_pct:.2f}%\n"
        f"Alloc: ${float(cfg['alloc_per_trade']):.0f} · Reason: {html.escape(sig.reason)}"
    )


def _telegram_sell_text(strategy_id: str, trade: Mapping[str, Any]) -> str:
    return (
        f"🔴 <b>SELL FULL EXIT 100%</b> [{html.escape(strategy_id)}]\n"
        f"Symbol: <b>{html.escape(str(trade['symbol']))}</b> · TF {html.escape(str(trade['timeframe']))}\n"
        f"Exit: {float(trade['exit_price']):.8g} · Entry: {float(trade['entry_price']):.8g}\n"
        f"PnL: ${float(trade['pnl_usdt']):+.4f} ({float(trade['net_return_pct']):+.2f}%) · "
        f"Reason: {html.escape(str(trade['exit_reason']))}"
    )


def _delivery_key(strategy_id: str, symbol: str, event: str, bar_ms: int) -> str:
    return hashlib.sha256(
        f"{strategy_id}|{symbol}|{event}|{bar_ms}".encode("utf-8")
    ).hexdigest()


def run_cycle(
    *,
    root: Path,
    now: datetime | None = None,
    registry_path: Path | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    from plugins import PLUGINS
    from screener_v33.client import BinancePublicClient
    from screener_v33.spot_v4.canonical_signal_dev_paper_v1 import (
        MARKET_BUY_TAKER_FEE_RATE,
        MARKET_SELL_TAKER_FEE_RATE,
        _net_return_pct,
    )
    from screener_v33.spot_v4.multi_strategy_paper import normalize_price_to_tick

    root = Path(root)
    registry = _load_registry(registry_path or (root / "registry.json"))
    settings = registry["settings"]
    now = now or datetime.now(UTC)
    cycle_errors: list[str] = []
    strategies_cfg = [
        dict(row) for row in registry["strategies"]
        if isinstance(row, Mapping) and row.get("strategy_id")
    ]
    enabled = [row for row in strategies_cfg if bool(row.get("enabled"))]
    state_dir = root / str(settings.get("state_dir") or "states")
    trades_path = root / str(settings.get("trades_file") or "trades.jsonl")
    summary_path = root / str(settings.get("summary_file") or "multi_strategy_summary.json")

    client = BinancePublicClient()
    notifier = TelegramNotifier(
        enabled=bool(settings.get("telegram_enabled", True)) and not dry_run,
        route_path=Path(str(settings.get("telegram_route"))),
    )

    # Load prior states to know open-position symbols before reading feed.
    states: dict[str, dict[str, Any]] = {}
    for cfg in enabled:
        sid = str(cfg["strategy_id"])
        state_path = state_dir / f"{sid}.json"
        if state_path.is_file():
            loaded = json.loads(state_path.read_text(encoding="utf-8"))
            states[sid] = loaded if isinstance(loaded, dict) else _new_strategy_state(cfg)
        else:
            states[sid] = _new_strategy_state(cfg)

    # Gate: when every enabled strategy already evaluated the latest closed bar
    # for its timeframe, skip network fetch for this minute.
    now_ms = int(now.timestamp() * 1000)
    pending_strategies = []
    for cfg in enabled:
        sid = str(cfg["strategy_id"])
        tf_ms = _timeframe_ms(str(cfg["timeframe"]))
        boundary_ms = (now_ms // tf_ms) * tf_ms
        if int(states[sid].get("last_evaluated_boundary_ms") or 0) < boundary_ms:
            pending_strategies.append(cfg)
    if enabled and not pending_strategies:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "SKIP_NO_NEW_BAR",
            "generated_at": _iso(now),
            "strategies": [],
            "cycle_errors": cycle_errors,
        }

    open_symbols: set[str] = set()
    for state in states.values():
        open_symbols.update(str(s).upper() for s in (state.get("positions") or {}).keys())

    symbols, candidate_meta = _load_candidates(
        Path(str(settings.get("ready_feed"))),
        now=now,
        lookback_hours=float(settings.get("candidate_lookback_hours") or 24),
        open_symbols=open_symbols,
        watch_all=bool(settings.get("watch_all_feed_symbols")),
    )
    tick_sizes = _load_tick_sizes(
        client,
        symbols,
        cycle_errors,
        cache_path=state_dir / "market_meta.json",
        now=now,
        dry_run=dry_run,
    )
    as_of = now
    frame_cache: dict[tuple[str, str, int], Any] = {}

    def get_frame(symbol: str, interval: str, limit: int | None = None):
        limit = int(limit or KLINE_LIMIT.get(interval, 200))
        key = (symbol, interval, limit)
        if key in frame_cache:
            return frame_cache[key]
        try:
            frame = client.get_klines(symbol, interval, limit, as_of=as_of)
        except Exception as exc:  # noqa: BLE001
            cycle_errors.append(f"KLINES_FAILED:{symbol}:{interval}:{type(exc).__name__}:{exc}")
            frame = None
        frame_cache[key] = frame
        return frame

    summary_strategies: list[dict[str, Any]] = []
    for cfg in enabled:
        sid = str(cfg["strategy_id"])
        state = states[sid]
        plugin_cls = PLUGINS.get(sid)
        if plugin_cls is None:
            cycle_errors.append(f"PLUGIN_NOT_FOUND:{sid}")
            continue
        plugin = plugin_cls(sid, cfg)
        timeframe = str(cfg["timeframe"])
        intervals = sorted({timeframe, *plugin.REQUIRED_TIMEFRAMES})
        plugin_limits = dict(getattr(plugin, "KLINE_LIMIT", {}) or {})
        strategy_errors: list[str] = []
        events_this_cycle = 0
        latest_boundary_ms = 0
        # Optional shared regime frames (e.g. BTCUSDT 1h for the BTC regime gate).
        regime_symbol = str(getattr(plugin, "REGIME_SYMBOL", "") or "")
        regime_limits = dict(getattr(plugin, "REGIME_KLINE_LIMIT", {}) or {})
        regime_frames: dict[str, Any] = {}
        if regime_symbol:
            for interval, regime_limit in regime_limits.items():
                frame = get_frame(regime_symbol, str(interval), int(regime_limit))
                if frame is not None and not getattr(frame, "empty", False):
                    regime_frames[str(interval)] = frame

        for symbol in symbols:
            frames: dict[str, Any] = {}
            for interval in intervals:
                interval_limit = plugin_limits.get(interval)
                frame = get_frame(symbol, interval, int(interval_limit) if interval_limit else None)
                if frame is None or getattr(frame, "empty", False):
                    continue
                frames[interval] = frame
            if regime_symbol:
                frames["__regime__"] = regime_frames
            if timeframe not in frames:
                strategy_errors.append(f"NO_EXEC_FRAME:{symbol}")
                continue
            bundle = plugin.prepare_symbol(symbol, frames, tick_sizes.get(symbol))
            if not bundle:
                continue
            exec_open_ms = bundle["exec"]["open_time_ms"]
            latest_boundary_ms = max(
                latest_boundary_ms, int(bundle["exec"]["close_time_ms"][-1]) + 1
            )
            symbol_state = state["symbols"].setdefault(symbol, {})
            last_ms = symbol_state.get("last_processed_bar_open_time_ms")
            if last_ms is None:
                # Forward-only start: anchor to the latest closed bar, no history replay.
                latest_ms = int(exec_open_ms[-1])
                symbol_state["last_processed_bar_open_time_ms"] = latest_ms
                symbol_state["last_processed_bar_close_time"] = _iso(
                    datetime.fromtimestamp(
                        int(bundle["exec"]["close_time_ms"][-1]) / 1000.0, tz=UTC
                    )
                )
                symbol_state["initialized_at"] = _iso(now)
                continue
            new_indices = [i for i in range(len(exec_open_ms)) if int(exec_open_ms[i]) > int(last_ms)]
            for i in new_indices:
                bundle["next_bar_index"] = i
                bar_close_iso = _iso(
                    datetime.fromtimestamp(int(bundle["exec"]["close_time_ms"][i]) / 1000.0, tz=UTC)
                )
                position = state["positions"].get(symbol)
                if position is not None:
                    position["last_price"] = float(bundle["exec"]["close"][i])
                    exit_sig = plugin.evaluate_exit(symbol, position, bundle, state["symbols"])
                    if exit_sig is not None:
                        fee = float(cfg["fee_pct"])
                        alloc = float(cfg["alloc_per_trade"])
                        entry_px = float(position["entry_price"])
                        exit_px = float(exit_sig.exit_price)
                        slip = float(cfg.get("slippage_pct") or 0.0)
                        if slip:
                            exit_px *= (1.0 - slip)
                        tick = tick_sizes.get(symbol)
                        if tick:
                            exit_px = normalize_price_to_tick(exit_px, tick, role="ENTRY")
                        net_pct = _net_return_pct(
                            entry_price=entry_px,
                            exit_price=exit_px,
                            buy_fee_rate=fee,
                            sell_fee_rate=fee,
                        )
                        pnl = alloc * net_pct / 100.0
                        wallet = state["wallet"]
                        wallet["realized_pnl"] = float(wallet.get("realized_pnl") or 0.0) + pnl
                        stats = state["stats"]
                        stats["trades"] = int(stats.get("trades") or 0) + 1
                        pnl_round = round(pnl, 6)
                        if pnl_round > 0:
                            stats["wins"] = int(stats.get("wins") or 0) + 1
                            stats["gross_profit"] = float(stats.get("gross_profit") or 0.0) + pnl_round
                        else:
                            stats["losses"] = int(stats.get("losses") or 0) + 1
                            stats["gross_loss"] = float(stats.get("gross_loss") or 0.0) + pnl_round
                        stats["net_pnl"] = round(
                            float(stats.get("gross_profit") or 0.0)
                            + float(stats.get("gross_loss") or 0.0),
                            6,
                        )
                        trade = {
                            "trade_id": hashlib.sha256(
                                f"{sid}|{symbol}|{position['entry_bar_open_time']}".encode()
                            ).hexdigest()[:24],
                            "strategy_id": sid,
                            "timeframe": timeframe,
                            "symbol": symbol,
                            "side": "LONG",
                            "status": "CLOSED",
                            "entry_at": position.get("entry_at"),
                            "entry_bar_open_time": int(position["entry_bar_open_time"]),
                            "entry_price": entry_px,
                            "entry_reason": position.get("reason"),
                            "exit_at": bar_close_iso,
                            "exit_bar_open_time": int(exec_open_ms[i]),
                            "exit_price": exit_px,
                            "exit_reason": exit_sig.reason,
                            "stop_price_final": float(position["stop_price"]),
                            "alloc_usdt": alloc,
                            "qty": round(alloc / entry_px, 12),
                            "fee_pct": fee,
                            "net_return_pct": round(net_pct, 6),
                            "pnl_usdt": pnl_round,
                            "wallet_equity_after": _wallet_view(state)["equity"],
                        }
                        state["positions"].pop(symbol, None)
                        if not dry_run:
                            _append_jsonl(trades_path, trade)
                            notifier.send(
                                _telegram_sell_text(sid, trade),
                                delivery_key=_delivery_key(sid, symbol, "SELL", int(exec_open_ms[i])),
                            )
                        events_this_cycle += 1
                else:
                    entry_sig = plugin.evaluate_entry(symbol, bundle, state["symbols"])
                    if entry_sig is not None:
                        alloc = float(cfg["alloc_per_trade"])
                        wallet_view = _wallet_view(state)
                        can_enter = (
                            len(state["positions"]) < int(cfg["max_positions"])
                            and wallet_view["cash"] + 1e-9 >= alloc
                        )
                        if can_enter:
                            # Normalize entry to tick (ENTRY = nearest) if metadata exists.
                            entry_px = float(entry_sig.entry_price)
                            slip = float(cfg.get("slippage_pct") or 0.0)
                            if slip:
                                entry_px *= (1.0 + slip)
                            tick = tick_sizes.get(symbol)
                            if tick:
                                entry_px = normalize_price_to_tick(entry_px, tick, role="ENTRY")
                            state["positions"][symbol] = {
                                "symbol": symbol,
                                "entry_price": entry_px,
                                "stop_price": float(entry_sig.stop_price),
                                "init_risk": max(entry_px - float(entry_sig.stop_price), 1e-12),
                                "highest_price": float(bundle["exec"]["high"][i]),
                                "entry_bar_open_time": int(exec_open_ms[i]),
                                "entry_at": bar_close_iso,
                                "reason": entry_sig.reason,
                                "risk_pct": float(entry_sig.risk_pct),
                                "last_price": entry_px,
                            }
                            if not dry_run:
                                notifier.send(
                                    _telegram_buy_text(sid, symbol, timeframe, entry_sig, cfg),
                                    delivery_key=_delivery_key(
                                        sid, symbol, "BUY", int(exec_open_ms[i])
                                    ),
                                )
                            events_this_cycle += 1
                symbol_state["last_processed_bar_open_time_ms"] = int(exec_open_ms[i])
                symbol_state["last_processed_bar_close_time"] = bar_close_iso
        if symbols and not strategy_errors and latest_boundary_ms > 0:
            state["last_evaluated_boundary_ms"] = max(
                int(state.get("last_evaluated_boundary_ms") or 0), latest_boundary_ms
            )
        state["last_cycle"] = {
            "at": _iso(now),
            "candidate_symbols": len(symbols),
            "events": events_this_cycle,
            "errors": strategy_errors[-20:],
            "last_evaluated_boundary_ms": state.get("last_evaluated_boundary_ms"),
        }
        if not dry_run:
            _atomic_json(state_dir / f"{sid}.json", state)
        view = _wallet_view(state)
        stats = state["stats"]
        trades_n = int(stats.get("trades") or 0)
        wins = int(stats.get("wins") or 0)
        losses = int(stats.get("losses") or 0)
        profit_factor = None
        if float(stats.get("gross_loss") or 0.0) < 0:
            profit_factor = round(
                float(stats.get("gross_profit") or 0.0) / abs(float(stats["gross_loss"])), 6
            )
        summary_strategies.append({
            "strategy_id": sid,
            "enabled": True,
            "timeframe": timeframe,
            "watched_symbols": sum(1 for s in symbols if s in state["symbols"]),
            "open_positions": len(state["positions"]),
            "open_position_symbols": sorted(state["positions"].keys()),
            "trades": trades_n,
            "wins": wins,
            "losses": losses,
            "win_rate_pct": round(wins / trades_n * 100.0, 2) if trades_n else None,
            "profit_factor": profit_factor,
            "net_pnl_usdt": round(float(stats.get("net_pnl") or 0.0), 6),
            "wallet": view,
            "last_cycle": state["last_cycle"],
        })

    for sid, state in states.items():
        if not any(row["strategy_id"] == sid for row in summary_strategies):
            summary_strategies.append({
                "strategy_id": sid,
                "enabled": False,
                "open_positions": len(state.get("positions") or {}),
                "wallet": _wallet_view(state),
            })

    total_initial = sum(float(row.get("initial_capital") or 0.0) for row in enabled)
    total_equity = sum(
        float((row.get("wallet") or {}).get("equity") or 0.0)
        for row in summary_strategies
        if row.get("enabled")
    )
    summary = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "generated_at": _iso(now),
        "forward_only": True,
        "dry_run": bool(dry_run),
        "candidates": candidate_meta,
        "internal_modules_reused": [
            "screener_v33.client.BinancePublicClient (get_klines/get_spot_exchange_info via UDS)",
            "screener_v33.spot_v4.s8_public_market_uds_client_v1.get_public_market_json",
            "screener_v33.spot_v4.s8_telegram_uds_client_v1.candidate_notify",
            "screener_v33.spot_v4.canonical_signal_dev_paper_v1._net_return_pct",
            "screener_v33.spot_v4.multi_strategy_paper (helpers)",
        ],
        "totals": {
            "initial_capital": round(total_initial, 6),
            "equity": round(total_equity, 6),
            "net_pnl_usdt": round(total_equity - total_initial, 6),
            "return_pct": round((total_equity / total_initial - 1.0) * 100.0, 6)
            if total_initial else None,
            "open_positions": sum(int(row.get("open_positions") or 0) for row in summary_strategies),
            "trades": sum(int(row.get("trades") or 0) for row in summary_strategies),
        },
        "cycle_errors": cycle_errors[-30:],
        "telegram_errors": notifier.errors[-20:],
        "strategies": summary_strategies,
    }
    if not dry_run:
        _atomic_json(summary_path, summary)
    return summary


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--registry", type=Path, default=None)
    parser.add_argument("--now", type=str, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    now = _parse_dt(args.now) if args.now else datetime.now(UTC)
    with _cycle_lock(args.root) as locked:
        if not locked:
            print(json.dumps({"status": "SKIP_OVERLAP", "at": _iso(now)}))
            return 0
        try:
            summary = run_cycle(
                root=args.root,
                now=now,
                registry_path=args.registry,
                dry_run=args.dry_run,
            )
        except Exception as exc:  # noqa: BLE001
            print(
                json.dumps({
                    "status": "FAILED",
                    "at": _iso(now),
                    "error_type": type(exc).__name__,
                    "error": str(exc),
                }),
                file=sys.stderr,
            )
            return 2
    print(json.dumps({
        "status": summary.get("status") or "PASS",
        "at": _iso(now),
        "strategies": [
            {
                "strategy_id": row["strategy_id"],
                "watched_symbols": row.get("watched_symbols"),
                "open_positions": row.get("open_positions"),
                "trades": row.get("trades"),
                "equity": (row.get("wallet") or {}).get("equity"),
            }
            for row in summary["strategies"]
        ],
        "cycle_errors": summary["cycle_errors"],
    }))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
