"""Read-only, fail-safe projection for the Multi-Strategy Paper panel.

Source root (read-only):
  /mnt/spot/research/multi_strategy_paper/
    multi_strategy_summary.json
    trades.jsonl
    states/*.json
    registry.json

This module never writes, mutates, or starts any trading process. Missing or
malformed files degrade to empty sections so the page still renders cleanly.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
import json
import os
from pathlib import Path
from typing import Any, Mapping

MODEL = "SPOT_V4_WEB_MULTI_STRATEGY_PANEL_V1"
ROOT_ENV = "SPOT_V4_MULTI_STRATEGY_ROOT"
DEFAULT_ROOT = Path("/mnt/spot/research/multi_strategy_paper")
RECENT_TRADES_LIMIT = 30


def _root(root: Path | None = None) -> Path:
    if root is not None:
        return Path(root)
    return Path(os.environ.get(ROOT_ENV, str(DEFAULT_ROOT)))


def _float(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if number == number and abs(number) != float("inf") else None


def _int(value: Any) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0


def _read_json(path: Path) -> tuple[dict[str, Any] | None, str | None]:
    try:
        if not path.is_file():
            return None, "MISSING"
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, Mapping):
            return None, "INVALID_OBJECT"
        return dict(raw), None
    except (OSError, ValueError, TypeError):
        return None, "INVALID_JSON"


def _read_trades(path: Path) -> tuple[list[dict[str, Any]], int]:
    trades: list[dict[str, Any]] = []
    bad = 0
    try:
        if not path.is_file():
            return trades, 0
        with path.open("r", encoding="utf-8", errors="replace") as handle:
            for line in handle:
                line = line.strip()
                if not line:
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    bad += 1
                    continue
                if isinstance(row, Mapping):
                    trades.append(dict(row))
                else:
                    bad += 1
    except OSError:
        return [], 0
    return trades, bad


def _health_badge(
    *,
    net_pnl: float,
    trades: int,
    win_rate_pct: float | None,
    profit_factor: float | None,
    profit_factor_infinite: bool = False,
) -> dict[str, Any]:
    if trades <= 0:
        return {"status": "NETRAL", "label": "Belum ada trade", "tone": "gray"}
    if net_pnl > 0:
        if profit_factor is not None and profit_factor < 1.0 and not profit_factor_infinite:
            return {"status": "WASPADA", "label": "Waspada", "tone": "yellow"}
        return {"status": "SEHAT", "label": "Sehat", "tone": "green"}
    if net_pnl == 0:
        return {"status": "NETRAL", "label": "Netral", "tone": "gray"}
    weak_pf = trades >= 3 and profit_factor is not None and profit_factor < 0.6
    weak_wr = trades >= 5 and (win_rate_pct or 0.0) < 30.0
    if weak_pf or weak_wr:
        return {"status": "KRITIS", "label": "Kritis", "tone": "red"}
    return {"status": "WASPADA", "label": "Waspada", "tone": "yellow"}


def _metrics_from_trades(trades: list[Mapping[str, Any]]) -> dict[str, Any]:
    pnls = [_float(t.get("pnl_usdt")) or 0.0 for t in trades]
    wins = sum(1 for p in pnls if p > 0)
    losses = sum(1 for p in pnls if p <= 0)
    gross_profit = sum(p for p in pnls if p > 0)
    gross_loss = sum(p for p in pnls if p < 0)
    net = sum(pnls)
    count = len(pnls)
    win_rate = (wins / count * 100.0) if count else None
    profit_factor = None
    profit_factor_infinite = False
    if gross_loss < 0:
        profit_factor = round(gross_profit / abs(gross_loss), 4)
    elif gross_profit > 0:
        profit_factor_infinite = True
    return {
        "trades": count,
        "wins": wins,
        "losses": losses,
        "win_rate_pct": round(win_rate, 2) if win_rate is not None else None,
        "profit_factor": profit_factor,
        "profit_factor_infinite": profit_factor_infinite,
        "net_pnl_usd": round(net, 6),
        "gross_profit_usd": round(gross_profit, 6),
        "gross_loss_usd": round(gross_loss, 6),
    }


def _trade_row(trade: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "trade_id": trade.get("trade_id"),
        "strategy_id": trade.get("strategy_id"),
        "symbol": trade.get("symbol"),
        "timeframe": trade.get("timeframe"),
        "entry_at": trade.get("entry_at"),
        "exit_at": trade.get("exit_at"),
        "entry_price": _float(trade.get("entry_price")),
        "exit_price": _float(trade.get("exit_price")),
        "net_return_pct": _float(trade.get("net_return_pct")),
        "pnl_usdt": _float(trade.get("pnl_usdt")),
        "exit_reason": trade.get("exit_reason"),
    }


WIB = timezone(timedelta(hours=7))


def _month_key(value: Any) -> str:
    text = str(value or "").strip()
    if not text:
        return "TANPA_TANGGAL"
    try:
        stamp = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return text[:7] if len(text) >= 7 and text[4] == "-" else "TANPA_TANGGAL"
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=UTC)
    return stamp.astimezone(WIB).strftime("%Y-%m")


def _equity_curve(
    trades: list[Mapping[str, Any]],
    *,
    initial_capital: float,
    fallback_time: str | None,
) -> tuple[list[dict[str, Any]], float]:
    ordered = sorted(
        enumerate(trades),
        key=lambda pair: (str(pair[1].get("exit_at") or ""), pair[0]),
    )
    points: list[dict[str, Any]] = []
    start_time = str(fallback_time or "")
    if trades:
        earliest = min(trades, key=lambda t: str(t.get("exit_at") or ""))
        start_time = str(earliest.get("entry_at") or earliest.get("exit_at") or start_time)
    points.append({"t": start_time, "equity": round(initial_capital, 6), "kind": "START"})
    equity = initial_capital
    peak = initial_capital
    max_dd_pct = 0.0
    for _, trade in ordered:
        equity += _float(trade.get("pnl_usdt")) or 0.0
        if equity > peak:
            peak = equity
        dd = ((peak - equity) / peak * 100.0) if peak > 0 else 0.0
        if dd > max_dd_pct:
            max_dd_pct = dd
        points.append({
            "t": str(trade.get("exit_at") or ""),
            "equity": round(equity, 6),
            "kind": "TRADE_CLOSE",
            "symbol": trade.get("symbol"),
            "strategy_id": trade.get("strategy_id"),
        })
    return points, round(max_dd_pct, 4)


def _empty_payload(root: Path, warnings: list[str]) -> dict[str, Any]:
    return {
        "model": MODEL,
        "schema_version": "1.0.0",
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "source_root": str(root),
        "read_only": True,
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "status": "EMPTY" if warnings else "OK",
        "warnings": warnings,
        "data_quality": {
            "summary_exists": False,
            "trades_exists": False,
            "trades_bad_lines": 0,
            "state_files": 0,
        },
        "totals": {
            "initial_capital_usd": 0.0,
            "equity_usd": 0.0,
            "net_pnl_usd": 0.0,
            "net_pnl_pct": 0.0,
            "active_positions": 0,
            "closed_trades": 0,
        },
        "strategies": [],
        "monthly_evaluation": [],
        "open_positions": [],
        "recent_trades": [],
    }


def build_multi_strategy_panel(root: Path | None = None) -> dict[str, Any]:
    base = _root(root)
    warnings: list[str] = []

    summary, summary_err = _read_json(base / "multi_strategy_summary.json")
    if summary_err == "MISSING":
        warnings.append("multi_strategy_summary.json belum tersedia; memakai registry dan trades.")
    elif summary_err:
        warnings.append(f"multi_strategy_summary.json tidak valid ({summary_err}); memakai fallback.")
    if summary is None:
        summary = {}

    registry, registry_err = _read_json(base / "registry.json")
    if registry is None:
        registry = {}
    registry_rows: dict[str, dict[str, Any]] = {}
    for row in (registry.get("strategies") or []) if isinstance(registry, Mapping) else []:
        if isinstance(row, Mapping) and row.get("strategy_id"):
            registry_rows[str(row["strategy_id"])] = dict(row)

    trades, bad_lines = _read_trades(base / "trades.jsonl")
    trades_exists = (base / "trades.jsonl").is_file()

    state_rows: dict[str, dict[str, Any]] = {}
    state_files = 0
    states_dir = base / "states"
    try:
        paths = sorted(states_dir.glob("*.json")) if states_dir.is_dir() else []
    except OSError:
        paths = []
    for path in paths:
        if path.name == "market_meta.json":
            continue
        raw, err = _read_json(path)
        if raw is None or not raw.get("strategy_id"):
            if err:
                warnings.append(f"{path.name}: {err}")
            continue
        state_files += 1
        state_rows[str(raw["strategy_id"])] = raw

    summary_rows: dict[str, dict[str, Any]] = {}
    for row in (summary.get("strategies") or []) if isinstance(summary, Mapping) else []:
        if isinstance(row, Mapping) and row.get("strategy_id"):
            summary_rows[str(row["strategy_id"])] = dict(row)

    by_strategy_trades: dict[str, list[dict[str, Any]]] = {}
    for trade in trades:
        sid = str(trade.get("strategy_id") or "UNKNOWN")
        by_strategy_trades.setdefault(sid, []).append(trade)

    strategy_ids: list[str] = []
    for source in (registry_rows.keys(), summary_rows.keys(), state_rows.keys(), by_strategy_trades.keys()):
        for sid in source:
            if sid not in strategy_ids:
                strategy_ids.append(sid)
    if not strategy_ids:
        return _empty_payload(base, warnings or ["Sumber multi-strategy belum tersedia."])

    strategies: list[dict[str, Any]] = []
    monthly_rows: list[dict[str, Any]] = []
    open_positions_flat: list[dict[str, Any]] = []
    totals_initial = 0.0
    totals_equity = 0.0
    totals_positions = 0
    totals_trades = 0

    for sid in strategy_ids:
        reg = registry_rows.get(sid, {})
        sum_row = summary_rows.get(sid, {})
        state = state_rows.get(sid, {})
        st_trades = by_strategy_trades.get(sid, [])
        stats = _metrics_from_trades(st_trades)

        initial = _float((sum_row.get("wallet") or {}).get("initial_capital"))
        if initial is None:
            initial = _float((state.get("wallet") or {}).get("initial_capital"))
        if initial is None:
            initial = _float(reg.get("initial_capital"))
        if initial is None:
            initial = 1000.0

        wallet = sum_row.get("wallet") if isinstance(sum_row.get("wallet"), Mapping) else {}
        equity = _float(wallet.get("equity"))
        if equity is None:
            equity = round(initial + stats["net_pnl_usd"], 6)
        realized = _float(wallet.get("realized_pnl")) or 0.0
        unrealized = _float(wallet.get("unrealized_pnl")) or 0.0
        net_pnl = round(equity - initial, 6)
        net_pnl_pct = round((net_pnl / initial * 100.0), 4) if initial else 0.0

        state_positions = state.get("positions") if isinstance(state.get("positions"), Mapping) else {}
        for symbol, pos in state_positions.items():
            if not isinstance(pos, Mapping):
                continue
            entry_price = _float(pos.get("entry_price"))
            last_price = _float(pos.get("last_price")) or entry_price
            unreal_pct = (
                round((last_price / entry_price - 1.0) * 100.0, 4)
                if entry_price and last_price else None
            )
            open_positions_flat.append({
                "strategy_id": sid,
                "symbol": str(pos.get("symbol") or symbol),
                "timeframe": str(reg.get("timeframe") or state.get("timeframe") or sum_row.get("timeframe") or ""),
                "entry_at": pos.get("entry_at"),
                "entry_price": entry_price,
                "stop_price": _float(pos.get("stop_price")),
                "highest_price": _float(pos.get("highest_price")),
                "last_price": last_price,
                "unrealized_pct": unreal_pct,
                "risk_pct": _float(pos.get("risk_pct")),
                "reason": pos.get("reason"),
                "alloc_usdt": _float(reg.get("alloc_per_trade")) or 100.0,
            })

        state_pos_count = len([p for p in state_positions.values() if isinstance(p, Mapping)])
        active_positions = _int(sum_row.get("open_positions")) or state_pos_count

        curve, max_dd_pct = _equity_curve(
            st_trades,
            initial_capital=initial,
            fallback_time=str(summary.get("generated_at") or ""),
        )

        win_rate = _float(sum_row.get("win_rate_pct"))
        if win_rate is None:
            win_rate = stats["win_rate_pct"]
        pf = _float(sum_row.get("profit_factor"))
        pf_infinite = bool(stats["profit_factor_infinite"]) if pf is None else False
        if pf is None:
            pf = stats["profit_factor"]
        closed_trades = _int(stats["trades"])
        if closed_trades == 0:
            closed_trades = _int(sum_row.get("trades"))
        if win_rate is None and closed_trades == 0:
            win_rate = None

        # Monthly evaluation from closed trades ledger.
        month_groups: dict[str, list[dict[str, Any]]] = {}
        for trade in st_trades:
            month_groups.setdefault(_month_key(trade.get("exit_at")), []).append(trade)
        strategy_monthly: list[dict[str, Any]] = []
        if not month_groups:
            # Keep active strategies visible in the monthly table even before a trade closes.
            month_groups[datetime.now(WIB).strftime("%Y-%m")] = []
        state_last_cycle = state.get("last_cycle") if isinstance(state.get("last_cycle"), Mapping) else {}
        sum_last_cycle = sum_row.get("last_cycle") if isinstance(sum_row.get("last_cycle"), Mapping) else {}
        state_last_update = state_last_cycle.get("at") or sum_last_cycle.get("at")
        for month in sorted(month_groups.keys(), reverse=True):
            rows = month_groups[month]
            m = _metrics_from_trades(rows)
            last_update_at = max((str(t.get("exit_at") or "") for t in rows), default="") or state_last_update
            badge = _health_badge(
                net_pnl=m["net_pnl_usd"],
                trades=m["trades"],
                win_rate_pct=m["win_rate_pct"],
                profit_factor=m["profit_factor"],
                profit_factor_infinite=m["profit_factor_infinite"],
            )
            entry_row = {
                "strategy_id": sid,
                "month": month,
                "net_pnl_usd": m["net_pnl_usd"],
                "win_rate_pct": m["win_rate_pct"],
                "profit_factor": m["profit_factor"],
                "profit_factor_infinite": m["profit_factor_infinite"],
                "total_trades": m["trades"],
                "last_update_at": last_update_at,
                "health": badge,
            }
            strategy_monthly.append(entry_row)
            monthly_rows.append(entry_row)

        overall_badge = _health_badge(
            net_pnl=net_pnl,
            trades=closed_trades,
            win_rate_pct=win_rate,
            profit_factor=pf,
            profit_factor_infinite=pf_infinite,
        )
        forward_times = [
            str(sym.get("initialized_at"))
            for sym in (state.get("symbols") or {}).values()
            if isinstance(sym, Mapping) and sym.get("initialized_at")
        ]
        forward_started_at = min(forward_times) if forward_times else None
        reg_params = reg.get("params") if isinstance(reg.get("params"), Mapping) else {}
        last_cycle = sum_row.get("last_cycle")
        if not isinstance(last_cycle, Mapping):
            last_cycle = state.get("last_cycle") if isinstance(state.get("last_cycle"), Mapping) else {}
        strategies.append({
            "strategy_id": sid,
            "timeframe": str(sum_row.get("timeframe") or reg.get("timeframe") or state.get("timeframe") or ""),
            "enabled": bool(reg.get("enabled", sum_row.get("enabled", True))),
            "initial_capital_usd": round(initial, 6),
            "equity_usd": round(equity, 6),
            "net_pnl_usd": round(net_pnl, 6),
            "net_pnl_pct": net_pnl_pct,
            "realized_pnl_usd": round(realized, 6),
            "unrealized_pnl_usd": round(unrealized, 6),
            "win_rate_pct": win_rate,
            "profit_factor": pf,
            "profit_factor_infinite": pf_infinite,
            "max_drawdown_pct": max_dd_pct,
            "active_positions": active_positions,
            "closed_trades": closed_trades,
            "watched_symbols": _int(sum_row.get("watched_symbols")),
            "health": overall_badge,
            "monthly": strategy_monthly,
            "equity_curve": curve,
            "params": dict(reg_params),
            "forward_started_at": forward_started_at,
            "last_cycle": {
                "at": last_cycle.get("at"),
                "candidate_symbols": _int(last_cycle.get("candidate_symbols")),
                "events": _int(last_cycle.get("events")),
                "errors": list(last_cycle.get("errors") or [])[:5] if isinstance(last_cycle.get("errors"), list) else [],
            },
            "recent_trades": [_trade_row(trade) for trade in reversed(st_trades[-RECENT_TRADES_LIMIT:])],
        })
        totals_initial += initial
        totals_equity += equity
        totals_positions += active_positions
        totals_trades += closed_trades

    monthly_rows.sort(key=lambda row: (str(row["month"]), str(row["strategy_id"])), reverse=True)

    recent = [_trade_row(trade) for trade in reversed(trades[-RECENT_TRADES_LIMIT:])]

    net_total = totals_equity - totals_initial
    return {
        "model": MODEL,
        "schema_version": "1.0.0",
        "generated_at": datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        "source_summary_generated_at": summary.get("generated_at") if summary else None,
        "source_root": str(base),
        "read_only": True,
        "execution_effect": "NONE",
        "decision_authority": "NONE",
        "status": "OK" if summary else "PARTIAL",
        "warnings": warnings,
        "data_quality": {
            "summary_exists": bool(summary),
            "summary_error": summary_err,
            "trades_exists": trades_exists,
            "trades_total_rows": len(trades),
            "trades_bad_lines": bad_lines,
            "state_files": state_files,
            "registry_error": registry_err,
        },
        "totals": {
            "initial_capital_usd": round(totals_initial, 6),
            "equity_usd": round(totals_equity, 6),
            "net_pnl_usd": round(net_total, 6),
            "net_pnl_pct": round((net_total / totals_initial * 100.0), 4) if totals_initial else 0.0,
            "active_positions": totals_positions,
            "closed_trades": totals_trades,
        },
        "strategies": strategies,
        "monthly_evaluation": monthly_rows,
        "open_positions": sorted(open_positions_flat, key=lambda row: (row["strategy_id"], row["symbol"])),
        "recent_trades": recent,
    }

