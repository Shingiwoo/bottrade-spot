from __future__ import annotations

"""P6 Account Performance V2 local period aggregation + NAV freshness read model."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation, localcontext
import json
from pathlib import Path
from typing import Any, Mapping
from zoneinfo import ZoneInfo

from .binance_account_performance_v2_store import AccountPerformanceV2Store

MODEL = "SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_READ_MODEL"
SCHEMA_VERSION = "2.0.0"
WIB = ZoneInfo("Asia/Jakarta")
NAV_FRESH_MS = 5 * 60 * 1000
NAV_DEGRADED_MS = 15 * 60 * 1000\nPERIOD_PARITY_ABS_TOLERANCE_USDT = Decimal("1E-24")

SAFETY = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "order_create": "FORBIDDEN",
    "order_cancel": "FORBIDDEN",
    "transfer_create": "FORBIDDEN",
    "withdraw_create": "FORBIDDEN",
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
}


class ReadModelError(RuntimeError):
    pass


def _d(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ReadModelError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite():
        raise ReadModelError(f"NONFINITE_DECIMAL:{field}")
    return out


def _fmt(value: Decimal) -> str:
    return "0" if value == 0 else format(value.normalize(), "f")


def _date_from_ms(ms: int):
    return datetime.fromtimestamp(ms / 1000, tz=UTC).astimezone(WIB).date()


def _period_stats(rows: list[Mapping[str, Any]], label: str) -> dict[str, Any]:
    with localcontext() as ctx:
        ctx.prec = 80
        gp = sum((_d(r["gross_realized_profit_usdt"], field="gp") for r in rows), Decimal(0))
        gl = sum((_d(r["gross_realized_loss_usdt"], field="gl") for r in rows), Decimal(0))
        net = sum((_d(r["net_realized_trading_result_usdt"], field="net") for r in rows), Decimal(0))
        fees = sum((_d(r["trading_fees_usdt"], field="fees") for r in rows), Decimal(0))
        dep = sum((_d(r["external_deposit_usdt"], field="dep") for r in rows), Decimal(0))
        wd = sum((_d(r["external_withdrawal_usdt"], field="wd") for r in rows), Decimal(0))
        fiat = sum((_d(r["fiat_cash_out_usdt"], field="fiat") for r in rows), Decimal(0))
        pos = sum(int(r["positive_decisive_count"]) for r in rows)
        neg = sum(int(r["negative_decisive_count"]) for r in rows)
        sells = sum(int(r["realized_sell_fill_count"]) for r in rows)
        decisive = pos + neg
        loss_abs = -gl if gl < 0 else gl
    if loss_abs > 0:
        with localcontext() as pf_ctx:
            pf_ctx.prec = 28
            pf = _fmt(gp / loss_abs)
    else:
        pf = "INF" if gp > 0 else None
    return {
        "label": label,
        "trading": {
            "gross_realized_profit_usdt": _fmt(gp),
            "gross_realized_loss_usdt": _fmt(gl),
            "net_realized_trading_result_usdt": _fmt(net),
            "trading_fees_usdt": _fmt(fees),
            "positive_realized_sell_fill_count": pos,
            "negative_realized_sell_fill_count": neg,
            "flat_realized_sell_fill_count": sells - decisive,
            "realized_sell_fill_count": sells,
            "win_rate_pct": round(pos / decisive * 100, 4) if decisive else None,
            "profit_factor": pf,
            "scope_status": "LOCAL_DAILY_PRIMITIVES",
        },
        "cashflow": {
            "direct_usdt_deposit_amount": _fmt(dep),
            "direct_usdt_withdrawal_amount": _fmt(wd),
            "fiat_sell_usdt_cash_out": _fmt(fiat),
            "total_usdt_cash_out_including_fiat_sell": _fmt(wd + fiat),
            "economic_treatment": {
                "deposit": "EXTERNAL_CAPITAL_IN_NOT_TRADING_PROFIT",
                "withdrawal": "EXTERNAL_CAPITAL_OUT_NOT_TRADING_LOSS",
                "fiat_sell": "CASH_OUT_NOT_TRADING_LOSS",
            },
        },
    }


def ingest_nav_snapshot(store: AccountPerformanceV2Store, snapshot: Mapping[str, Any]) -> dict[str, Any]:
    if snapshot.get("status") != "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV":
        raise ReadModelError("A2_NAV_NOT_PASS")
    evaluated = str(snapshot.get("evaluated_at") or "")
    try:
        ts = datetime.fromisoformat(evaluated.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ReadModelError("A2_EVALUATED_AT_INVALID") from exc
    if ts.tzinfo is None:
        raise ReadModelError("A2_EVALUATED_AT_NAIVE")
    ms = int(ts.astimezone(UTC).timestamp() * 1000)
    valuation = snapshot.get("valuation")
    if not isinstance(valuation, Mapping):
        raise ReadModelError("A2_VALUATION_NOT_OBJECT")
    nav_dec = _d(valuation.get("account_nav_usdt"), field="account_nav")
    cash_dec = _d(valuation.get("available_cash_usdt"), field="available_cash")
    raw_held = valuation.get("held_asset_value_usdt")
    held_dec = (
        _d(raw_held, field="held_asset")
        if raw_held is not None
        else nav_dec - cash_dec
    )
    if held_dec < 0:
        raise ReadModelError("A2_HELD_ASSET_NEGATIVE")
    nav = _fmt(nav_dec)
    cash = _fmt(cash_dec)
    held = _fmt(held_dec)
    now = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    with store.transaction() as conn:
        prior = conn.execute(
            "SELECT account_nav_usdt,available_cash_usdt,held_asset_value_usdt,source "
            "FROM nav_snapshots WHERE snapshot_at_ms=?",
            (ms,),
        ).fetchone()
        values = (nav, cash, held, str(snapshot.get("model") or "A2"))
        if prior is not None:
            if tuple(prior) != values:
                raise ReadModelError("NAV_SNAPSHOT_CONFLICT")
            inserted = False
        else:
            conn.execute(
                """INSERT INTO nav_snapshots(
                    snapshot_at_ms,snapshot_at_wib,account_nav_usdt,
                    available_cash_usdt,held_asset_value_usdt,source,ingested_at
                ) VALUES (?,?,?,?,?,?,?)""",
                (
                    ms,
                    ts.astimezone(WIB).isoformat(),
                    nav,
                    cash,
                    held,
                    values[3],
                    now,
                ),
            )
            inserted = True
    return {"inserted": inserted, "snapshot_at_ms": ms}


def nav_freshness(snapshot_at_ms: int | None, as_of_ms: int) -> dict[str, Any]:
    if snapshot_at_ms is None:
        return {"status": "STALE", "age_seconds": None, "reason": "NAV_MISSING"}
    age_ms = max(0, int(as_of_ms) - int(snapshot_at_ms))
    if age_ms <= NAV_FRESH_MS:
        status = "FRESH"
    elif age_ms <= NAV_DEGRADED_MS:
        status = "DEGRADED"
    else:
        status = "STALE"
    return {"status": status, "age_seconds": round(age_ms / 1000, 3), "reason": None}


def build_read_model(store: AccountPerformanceV2Store, *, as_of_ms: int) -> dict[str, Any]:
    rows = [dict(r) for r in store.connection.execute(
        "SELECT * FROM daily_summary ORDER BY date_wib"
    ).fetchall()]
    current = _date_from_ms(as_of_ms)
    current_s = current.isoformat()
    monday = current - timedelta(days=current.weekday())
    month_start = current.replace(day=1)
    daily_rows = [r for r in rows if r["date_wib"] <= current_s]
    current_rows = [r for r in daily_rows if r["date_wib"] == current_s]
    weekly_rows = [r for r in daily_rows if monday.isoformat() <= r["date_wib"] <= current_s]
    monthly_rows = [r for r in daily_rows if month_start.isoformat() <= r["date_wib"] <= current_s]

    nav = store.connection.execute(
        "SELECT * FROM nav_snapshots WHERE snapshot_at_ms<=? ORDER BY snapshot_at_ms DESC LIMIT 1",
        (as_of_ms,),
    ).fetchone()
    nav_dict = dict(nav) if nav is not None else {}
    freshness = nav_freshness(nav_dict.get("snapshot_at_ms"), as_of_ms)

    daily = _period_stats(current_rows, current_s)
    weekly = _period_stats(weekly_rows, f"{monday.isoformat()}..{current_s}")
    monthly = _period_stats(monthly_rows, f"{month_start.isoformat()}..{current_s}")

    blocked = [dict(r) for r in store.connection.execute(
        "SELECT symbol,reason AS blocker FROM accounting_blocks ORDER BY symbol"
    ).fetchall()]
    included = [
        str(r["symbol"]) for r in store.connection.execute(
            "SELECT DISTINCT symbol FROM realized_pnl_events ORDER BY symbol"
        ).fetchall()
    ]
    sell_count = sum(int(r["realized_sell_fill_count"]) for r in daily_rows)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_ACCOUNT_PERFORMANCE_V2_READ_MODEL",
        "source": "LOCAL_SQLITE_DAILY_PRIMITIVES",
        "history_query_used": False,
        "report_end_ms": as_of_ms,
        "report_end_wib": datetime.fromtimestamp(as_of_ms/1000, tz=UTC).astimezone(WIB).isoformat(),
        "account_snapshot": {
            "account_nav_usdt": nav_dict.get("account_nav_usdt"),
            "available_cash_usdt": nav_dict.get("available_cash_usdt"),
            "held_asset_value_usdt": nav_dict.get("held_asset_value_usdt"),
            "snapshot_at_ms": nav_dict.get("snapshot_at_ms"),
            "snapshot_at_wib": nav_dict.get("snapshot_at_wib"),
            "freshness": freshness,
        },
        "periods": {"daily": daily, "weekly": weekly, "monthly": monthly},
        "daily_trade_series": rows,
        "included_realized_pnl_symbols": included,
        "blocked_realized_pnl_symbols": blocked,
        "trade_scope": {
            "report_symbol_count": len(included) + len(blocked),
            "included_realized_pnl_symbol_count": len(included),
            "blocked_realized_pnl_symbol_count": len(blocked),
            "report_sell_fill_count_in_a3_2": sell_count,
            "low_price_report_symbol_count": None,
            "high_price_report_symbol_count": None,
        },
        "result_scope": {
            "realized_trading_result": "LOCAL_INCREMENTAL_ACCOUNTING",
            "account_total_return": "NOT_COMPUTED",
            "unrealized_pnl": "NOT_INCLUDED_IN_REALIZED_TRADING_RESULT",
        },
        "ui": {
            "status": freshness["status"],
            "nav_age_seconds": freshness["age_seconds"],
            "timezone": "Asia/Jakarta",
            "presentation_only": True,
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        },
        **SAFETY,
    }


def write_read_model(path: Path, payload: Mapping[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(payload, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)


def period_amount_within_parity_tolerance(expected: Any, actual: Any) -> bool:
    """Acceptance-only parity helper; stored/report values are not rounded."""
    return abs(
        _d(expected, field="parity_expected")
        - _d(actual, field="parity_actual")
    ) <= PERIOD_PARITY_ABS_TOLERANCE_USDT
