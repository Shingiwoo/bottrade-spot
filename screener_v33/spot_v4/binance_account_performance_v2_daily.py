from __future__ import annotations

"""P6 Account Performance V2 daily WIB primitives and rollover."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal, InvalidOperation
import hashlib
import json
from typing import Any, Mapping
from zoneinfo import ZoneInfo

from .binance_account_performance_v2_store import AccountPerformanceV2Store

MODEL = "SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_DAILY"
SCHEMA_VERSION = "2.2.0"
WIB = ZoneInfo("Asia/Jakarta")
QUOTE_ASSET = "USDT"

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


class DailySummaryError(RuntimeError):
    pass


def _d(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise DailySummaryError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite():
        raise DailySummaryError(f"NONFINITE_DECIMAL:{field}")
    return out


def _fmt(value: Decimal) -> str:
    return "0" if value == 0 else format(value.normalize(), "f")


def _date_wib(ms: int) -> str:
    return datetime.fromtimestamp(ms / 1000, tz=UTC).astimezone(WIB).date().isoformat()


def _bounds_ms(date_wib: str) -> tuple[int, int]:
    start = datetime.fromisoformat(date_wib).replace(tzinfo=WIB)
    end = start + timedelta(days=1) - timedelta(milliseconds=1)
    return (
        int(start.astimezone(UTC).timestamp() * 1000),
        int(end.astimezone(UTC).timestamp() * 1000),
    )


def _zero_base() -> dict[str, Any]:
    return {
        "gross_realized_profit_usdt": "0",
        "gross_realized_loss_usdt": "0",
        "net_realized_trading_result_usdt": "0",
        "positive_decisive_count": 0,
        "negative_decisive_count": 0,
        "realized_sell_fill_count": 0,
    }


def _baseline_snapshot(store: AccountPerformanceV2Store, date_wib: str) -> dict[str, Any]:
    cached = store.get_sync_state("daily_baseline", date_wib)
    if cached is not None:
        payload = json.loads(cached)
        if not isinstance(payload, dict):
            raise DailySummaryError(f"DAILY_BASELINE_NOT_OBJECT:{date_wib}")
        return payload
    row = store.connection.execute(
        "SELECT * FROM daily_summary WHERE date_wib=?", (date_wib,)
    ).fetchone()
    if row is None:
        payload = _zero_base()
    else:
        payload = {
            "gross_realized_profit_usdt": str(row["gross_realized_profit_usdt"]),
            "gross_realized_loss_usdt": str(row["gross_realized_loss_usdt"]),
            "net_realized_trading_result_usdt": str(row["net_realized_trading_result_usdt"]),
            "positive_decisive_count": int(row["positive_decisive_count"]),
            "negative_decisive_count": int(row["negative_decisive_count"]),
            "realized_sell_fill_count": int(row["realized_sell_fill_count"]),
        }
    with store.transaction() as conn:
        store._set_sync_state_locked(
            conn,
            "daily_baseline",
            date_wib,
            json.dumps(payload, sort_keys=True, separators=(",", ":")),
            updated_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
        )
    return payload


def _realized_delta(
    store: AccountPerformanceV2Store,
    *,
    start_ms: int,
    end_ms: int,
) -> dict[str, Any]:
    rows = store.connection.execute(
        "SELECT realized_pnl_usdt,event_time_ms FROM realized_pnl_events "
        "WHERE event_time_ms>=? AND event_time_ms<=? ORDER BY event_time_ms,symbol,trade_id",
        (start_ms, end_ms),
    ).fetchall()
    pnls = [_d(r["realized_pnl_usdt"], field="realized_pnl") for r in rows]
    gp = sum((p for p in pnls if p > 0), Decimal(0))
    gl = sum((p for p in pnls if p < 0), Decimal(0))
    net = sum(pnls, Decimal(0))
    return {
        "gross_realized_profit_usdt": gp,
        "gross_realized_loss_usdt": gl,
        "net_realized_trading_result_usdt": net,
        "positive_decisive_count": sum(1 for p in pnls if p > 0),
        "negative_decisive_count": sum(1 for p in pnls if p < 0),
        "realized_sell_fill_count": len(rows),
    }


def _fee_total_usdt(
    store: AccountPerformanceV2Store,
    *,
    start_ms: int,
    end_ms: int,
) -> Decimal:
    total = Decimal(0)
    rows = store.connection.execute(
        "SELECT symbol,price,commission,commission_asset,trade_id "
        "FROM trade_events WHERE event_time_ms>=? AND event_time_ms<=?",
        (start_ms, end_ms),
    ).fetchall()
    for row in rows:
        fee = _d(row["commission"], field=f"{row['symbol']}:{row['trade_id']}:fee")
        if fee == 0:
            continue
        symbol = str(row["symbol"]).upper()
        asset = str(row["commission_asset"] or "").upper()
        if asset == QUOTE_ASSET:
            total += fee
        elif symbol.endswith(QUOTE_ASSET) and asset == symbol[:-len(QUOTE_ASSET)]:
            total += fee * _d(row["price"], field=f"{symbol}:{row['trade_id']}:price")
        else:
            raise DailySummaryError(
                f"THIRD_ASSET_FEE_REQUIRES_HISTORICAL_VALUATION:{symbol}:{row['trade_id']}:{asset}"
            )
    return total


def _cashflow_totals(
    store: AccountPerformanceV2Store,
    *,
    start_ms: int,
    end_ms: int,
) -> tuple[Decimal, Decimal, Decimal]:
    deposit = Decimal(0)
    withdrawal = Decimal(0)
    fiat = Decimal(0)
    rows = store.connection.execute(
        "SELECT event_type,asset,amount,fee_amount,payload_json "
        "FROM cashflow_events WHERE event_time_ms IS NOT NULL "
        "AND event_time_ms>=? AND event_time_ms<=?",
        (start_ms, end_ms),
    ).fetchall()
    for row in rows:
        if str(row["asset"]).upper() != QUOTE_ASSET:
            continue
        try:
            payload = json.loads(row["payload_json"])
        except json.JSONDecodeError as exc:
            raise DailySummaryError("CASHFLOW_PAYLOAD_INVALID_JSON") from exc
        if payload.get("effective_for_external_flow") is False:
            continue
        event_type = str(row["event_type"]).upper()
        amount = _d(row["amount"], field=f"cashflow:{event_type}:amount")
        fee = _d(row["fee_amount"], field=f"cashflow:{event_type}:fee")
        if event_type == "DEPOSIT":
            deposit += amount
        elif event_type == "WITHDRAWAL":
            withdrawal += amount + fee
        elif event_type in {"FIAT_SELL", "FIAT_CASH_OUT"}:
            fiat += amount
    return deposit, withdrawal, fiat


def _event_bounds(
    store: AccountPerformanceV2Store,
    *,
    start_ms: int,
    end_ms: int,
) -> tuple[int | None, int | None]:
    values: list[int] = []
    for table in ("trade_events", "cashflow_events", "realized_pnl_events"):
        rows = store.connection.execute(
            f"SELECT event_time_ms FROM {table} "
            "WHERE event_time_ms IS NOT NULL AND event_time_ms>=? AND event_time_ms<=?",
            (start_ms, end_ms),
        ).fetchall()
        values.extend(int(r["event_time_ms"]) for r in rows)
    return (min(values), max(values)) if values else (None, None)


def _dates_with_events(
    store: AccountPerformanceV2Store,
    as_of_ms: int,
    *,
    bootstrap_ms: int | None,
) -> set[str]:
    out = {
        str(r["date_wib"])
        for r in store.connection.execute("SELECT date_wib FROM daily_summary").fetchall()
    }
    lower_bound = bootstrap_ms + 1 if bootstrap_ms is not None else 0
    for table in ("trade_events", "cashflow_events", "realized_pnl_events"):
        for row in store.connection.execute(
            f"SELECT event_time_ms FROM {table} "
            "WHERE event_time_ms IS NOT NULL AND event_time_ms>=? AND event_time_ms<=?",
            (lower_bound, as_of_ms),
        ).fetchall():
            out.add(_date_wib(int(row["event_time_ms"])))
    out.add(_date_wib(as_of_ms))
    return out


def refresh_daily_summary(
    store: AccountPerformanceV2Store,
    *,
    as_of_ms: int,
) -> dict[str, Any]:
    current_date = _date_wib(as_of_ms)
    bootstrap_text = store.get_sync_state("bootstrap", "bootstrap_end_ms")
    bootstrap_ms = int(bootstrap_text) if bootstrap_text is not None else None
    bootstrap_date = _date_wib(bootstrap_ms) if bootstrap_ms is not None else None
    changed = 0

    for date_wib in sorted(
        d for d in _dates_with_events(
            store, as_of_ms, bootstrap_ms=bootstrap_ms
        )
        if d <= current_date
    ):
        day_start, day_end = _bounds_ms(date_wib)
        effective_end = min(day_end, as_of_ms)

        if bootstrap_date is not None and date_wib <= bootstrap_date:
            base = _baseline_snapshot(store, date_wib)
            if date_wib < bootstrap_date:
                delta_start = effective_end + 1
            else:
                delta_start = max(day_start, bootstrap_ms + 1)
        else:
            base = _zero_base()
            delta_start = day_start

        delta = (
            _realized_delta(store, start_ms=delta_start, end_ms=effective_end)
            if delta_start <= effective_end
            else {
                "gross_realized_profit_usdt": Decimal(0),
                "gross_realized_loss_usdt": Decimal(0),
                "net_realized_trading_result_usdt": Decimal(0),
                "positive_decisive_count": 0,
                "negative_decisive_count": 0,
                "realized_sell_fill_count": 0,
            }
        )

        gp = _d(base["gross_realized_profit_usdt"], field=f"{date_wib}:base_gp") + delta["gross_realized_profit_usdt"]
        gl = _d(base["gross_realized_loss_usdt"], field=f"{date_wib}:base_gl") + delta["gross_realized_loss_usdt"]
        net = _d(base["net_realized_trading_result_usdt"], field=f"{date_wib}:base_net") + delta["net_realized_trading_result_usdt"]
        pos = int(base["positive_decisive_count"]) + int(delta["positive_decisive_count"])
        neg = int(base["negative_decisive_count"]) + int(delta["negative_decisive_count"])
        sells = int(base["realized_sell_fill_count"]) + int(delta["realized_sell_fill_count"])

        fees = _fee_total_usdt(store, start_ms=day_start, end_ms=effective_end)
        dep, wd, fiat = _cashflow_totals(store, start_ms=day_start, end_ms=effective_end)
        first_ms, last_ms = _event_bounds(store, start_ms=day_start, end_ms=effective_end)
        is_final = 0 if date_wib == current_date else 1
        source_payload = {
            "date_wib": date_wib,
            "as_of_ms": effective_end,
            "bootstrap_ms": bootstrap_ms,
            "gp": _fmt(gp),
            "gl": _fmt(gl),
            "net": _fmt(net),
            "pos": pos,
            "neg": neg,
            "sells": sells,
            "fees": _fmt(fees),
            "dep": _fmt(dep),
            "wd": _fmt(wd),
            "fiat": _fmt(fiat),
            "first": first_ms,
            "last": last_ms,
            "final": is_final,
        }
        source_hash = hashlib.sha256(
            json.dumps(source_payload, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
        now = datetime.now(UTC).isoformat().replace("+00:00", "Z")

        with store.transaction() as conn:
            prior = conn.execute(
                "SELECT source_hash FROM daily_summary WHERE date_wib=?", (date_wib,)
            ).fetchone()
            conn.execute(
                """
                INSERT INTO daily_summary(
                    date_wib,gross_realized_profit_usdt,gross_realized_loss_usdt,
                    trading_fees_usdt,net_realized_trading_result_usdt,
                    positive_decisive_count,negative_decisive_count,
                    realized_sell_fill_count,external_deposit_usdt,
                    external_withdrawal_usdt,fiat_cash_out_usdt,
                    first_event_ms,last_event_ms,summary_updated_at,is_final,source_hash
                ) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
                ON CONFLICT(date_wib) DO UPDATE SET
                    gross_realized_profit_usdt=excluded.gross_realized_profit_usdt,
                    gross_realized_loss_usdt=excluded.gross_realized_loss_usdt,
                    trading_fees_usdt=excluded.trading_fees_usdt,
                    net_realized_trading_result_usdt=excluded.net_realized_trading_result_usdt,
                    positive_decisive_count=excluded.positive_decisive_count,
                    negative_decisive_count=excluded.negative_decisive_count,
                    realized_sell_fill_count=excluded.realized_sell_fill_count,
                    external_deposit_usdt=excluded.external_deposit_usdt,
                    external_withdrawal_usdt=excluded.external_withdrawal_usdt,
                    fiat_cash_out_usdt=excluded.fiat_cash_out_usdt,
                    first_event_ms=excluded.first_event_ms,
                    last_event_ms=excluded.last_event_ms,
                    summary_updated_at=excluded.summary_updated_at,
                    is_final=excluded.is_final,
                    source_hash=excluded.source_hash
                """,
                (
                    date_wib, _fmt(gp), _fmt(gl), _fmt(fees), _fmt(net),
                    pos, neg, sells, _fmt(dep), _fmt(wd), _fmt(fiat),
                    first_ms, last_ms, now, is_final, source_hash,
                ),
            )
        if prior is None or prior["source_hash"] != source_hash:
            changed += 1

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_P5_DAILY_WIB",
        "as_of_ms": as_of_ms,
        "as_of_wib": datetime.fromtimestamp(as_of_ms/1000, tz=UTC).astimezone(WIB).isoformat(),
        "current_date_wib": current_date,
        "bootstrap_date_wib": bootstrap_date,
        "rows_changed": changed,
        "rows": daily_report_rows(store),
        **SAFETY,
    }


def daily_report_rows(store: AccountPerformanceV2Store) -> list[dict[str, Any]]:
    out = []
    for row in store.connection.execute(
        "SELECT * FROM daily_summary ORDER BY date_wib"
    ).fetchall():
        gp = _d(row["gross_realized_profit_usdt"], field="daily_gp")
        gl = _d(row["gross_realized_loss_usdt"], field="daily_gl")
        pos = int(row["positive_decisive_count"])
        neg = int(row["negative_decisive_count"])
        decisive = pos + neg
        loss_abs = -gl if gl < 0 else gl
        out.append({
            **dict(row),
            "win_rate_pct": round(pos / decisive * 100, 4) if decisive else None,
            "profit_factor": (
                _fmt(gp / loss_abs) if loss_abs > 0
                else ("INF" if gp > 0 else None)
            ),
            "flat_realized_sell_fill_count": int(row["realized_sell_fill_count"]) - decisive,
            "status": "FINAL" if int(row["is_final"]) else "PROVISIONAL",
        })
    return out
