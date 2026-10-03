from __future__ import annotations

"""P6/A3.2 read-only Binance Spot trade/fill ledger.

This component is intentionally bounded. Binance Spot myTrades requires a
symbol, so A3.2 discovers a finite symbol set from account evidence instead of
sweeping the entire exchange.

No realized PnL/cost-basis accounting is performed here. A4 owns accounting
reconciliation after fill/cashflow ingestion is complete.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import math
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

import requests

from .binance_account_current_snapshot_v1 import (
    AccountSnapshotError,
    BinanceAccountReadOnlyClient,
)
from .binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
    TIMEOUT_SECONDS,
    evaluate_permission_payload,
)

MODEL = "SPOT_V4_BINANCE_ACCOUNT_TRADE_FILL_LEDGER_V1"
SCHEMA_VERSION = "1.0.0"
WIB = ZoneInfo("Asia/Jakarta")

DAILY_SNAPSHOT_PATH = "/sapi/v1/accountSnapshot"
OPEN_ORDERS_PATH = "/api/v3/openOrders"
EXCHANGE_INFO_PATH = "/api/v3/exchangeInfo"
MY_TRADES_PATH = "/api/v3/myTrades"

MAX_WINDOW_MS = 29 * 24 * 60 * 60 * 1000
DAY_MS = 24 * 60 * 60 * 1000
MIN_SPLIT_WINDOW_MS = 60 * 1000
TRADE_LIMIT = 1000
MAX_DISCOVERED_SYMBOLS = 200
MAX_SYMBOLS_PER_RUN = 40
MAX_TRADE_REQUESTS = 80
DEFAULT_QUOTE_ASSETS = ("USDT",)

PASS_A2 = "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV"
PASS_A31 = "PASS_A3_1_CASHFLOW_LEDGER"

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
    "history_ingestion_enabled": True,
    "trade_history_ingestion_enabled": True,
    "realized_pnl_computation_enabled": False,
}

COVERAGE_LIMITATIONS = (
    "ACCOUNT_WIDE_TRADE_HISTORY_NOT_PROVABLE_FROM_MYTRADES_WITHOUT_SYMBOLS",
    "INTRADAY_ROUND_TRIP_SYMBOL_CAN_BE_MISSED_IF_NO_OTHER_DISCOVERY_EVIDENCE",
    "DELISTED_SYMBOL_CAN_BE_MISSED_UNLESS_EXPLICIT_OR_ALREADY_IN_LEDGER",
    "NON_DEFAULT_QUOTE_PAIR_CAN_BE_MISSED_UNLESS_EXPLICIT_OR_DISCOVERED_BY_OPEN_ORDER",
)


class TradeFillLedgerError(RuntimeError):
    pass


def _decimal(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise TradeFillLedgerError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite() or out < 0:
        raise TradeFillLedgerError(f"INVALID_NONNEGATIVE_DECIMAL:{field}")
    return out


def _fmt(value: Decimal) -> str:
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def _utc_iso_from_ms(value: int) -> str:
    return datetime.fromtimestamp(value / 1000, tz=UTC).isoformat().replace("+00:00", "Z")


def _wib_iso_from_ms(value: int) -> str:
    return datetime.fromtimestamp(value / 1000, tz=UTC).astimezone(WIB).isoformat()


def _event_time_fields(value: Any, *, field: str) -> dict[str, Any]:
    try:
        ms = int(value)
    except (TypeError, ValueError) as exc:
        raise TradeFillLedgerError(f"INVALID_TIMESTAMP:{field}") from exc
    if ms < 0:
        raise TradeFillLedgerError(f"INVALID_TIMESTAMP:{field}")
    wib = _wib_iso_from_ms(ms)
    return {
        "event_time_ms": ms,
        "event_time_utc": _utc_iso_from_ms(ms),
        "event_time_wib": wib,
        "event_date_wib": wib[:10],
        "time_basis": "BINANCE_EPOCH_MS",
    }


def _validate_window(start_ms: int, end_ms: int) -> None:
    if start_ms < 0 or end_ms < 0 or end_ms < start_ms:
        raise TradeFillLedgerError("INVALID_TIME_WINDOW")
    if end_ms - start_ms > MAX_WINDOW_MS:
        raise TradeFillLedgerError("WINDOW_MUST_BE_LE_29_DAYS")


def _normalize_asset(value: Any) -> str | None:
    asset = str(value or "").strip().upper()
    if not asset:
        return None
    if asset.startswith("LD") and len(asset) > 2:
        return asset[2:]
    return asset


def _is_valid_symbol_text(value: Any) -> bool:
    symbol = str(value or "").strip().upper()
    return 2 <= len(symbol) <= 30 and symbol.isalnum()


def _normalize_symbol(value: Any) -> str:
    symbol = str(value or "").strip().upper()
    if not _is_valid_symbol_text(symbol):
        raise TradeFillLedgerError(f"INVALID_SYMBOL:{symbol or 'MISSING'}")
    return symbol


def _direct_symbol_from_valuation_path(value: Any) -> str | None:
    path = str(value or "").strip().upper()
    if not path or path.endswith("_PAR"):
        return None
    first = path.split("->", 1)[0]
    if _is_valid_symbol_text(first):
        return first
    return None


def extract_a2_seed_context(payload: Mapping[str, Any]) -> dict[str, Any]:
    if payload.get("status") != PASS_A2:
        raise TradeFillLedgerError("A2_DEPENDENCY_NOT_PASS")
    valuation = payload.get("valuation")
    if not isinstance(valuation, Mapping):
        raise TradeFillLedgerError("A2_VALUATION_NOT_OBJECT")

    assets: set[str] = set()
    symbols: set[str] = set()

    spot = valuation.get("spot")
    if isinstance(spot, Mapping):
        balances = spot.get("balances")
        if not isinstance(balances, list):
            raise TradeFillLedgerError("A2_SPOT_BALANCES_NOT_LIST")
        for row in balances:
            if not isinstance(row, Mapping):
                raise TradeFillLedgerError("A2_SPOT_BALANCE_ROW_NOT_OBJECT")
            asset = _normalize_asset(row.get("asset"))
            if asset:
                assets.add(asset)
            symbol = _direct_symbol_from_valuation_path(row.get("valuation_path"))
            if symbol:
                symbols.add(symbol)

    flexible = valuation.get("simple_earn_flexible")
    if isinstance(flexible, Mapping):
        positions = flexible.get("positions")
        if not isinstance(positions, list):
            raise TradeFillLedgerError("A2_FLEXIBLE_POSITIONS_NOT_LIST")
        for row in positions:
            if not isinstance(row, Mapping):
                raise TradeFillLedgerError("A2_FLEXIBLE_POSITION_ROW_NOT_OBJECT")
            asset = _normalize_asset(row.get("asset"))
            if asset:
                assets.add(asset)
            symbol = _direct_symbol_from_valuation_path(row.get("valuation_path"))
            if symbol:
                symbols.add(symbol)

    return {
        "assets": sorted(assets),
        "symbols": sorted(symbols),
    }


def extract_a31_seed_assets(payload: Mapping[str, Any]) -> list[str]:
    if payload.get("status") != PASS_A31:
        raise TradeFillLedgerError("A3_1_DEPENDENCY_NOT_PASS")
    events = payload.get("events")
    if not isinstance(events, list):
        raise TradeFillLedgerError("A3_1_EVENTS_NOT_LIST")
    assets: set[str] = set()
    for row in events:
        if not isinstance(row, Mapping):
            raise TradeFillLedgerError("A3_1_EVENT_NOT_OBJECT")
        asset = _normalize_asset(row.get("asset"))
        if asset:
            assets.add(asset)
    return sorted(assets)


def parse_daily_snapshot_assets(payload: Mapping[str, Any]) -> dict[str, Any]:
    try:
        code = int(payload.get("code"))
    except (TypeError, ValueError) as exc:
        raise TradeFillLedgerError("DAILY_SNAPSHOT_CODE_INVALID") from exc
    if code != 200:
        raise TradeFillLedgerError(f"DAILY_SNAPSHOT_CODE_NOT_200:{code}")
    snapshots = payload.get("snapshotVos")
    if not isinstance(snapshots, list):
        raise TradeFillLedgerError("DAILY_SNAPSHOT_ROWS_NOT_LIST")

    assets: set[str] = set()
    update_times: list[int] = []
    for snapshot in snapshots:
        if not isinstance(snapshot, Mapping):
            raise TradeFillLedgerError("DAILY_SNAPSHOT_ROW_NOT_OBJECT")
        try:
            update_times.append(int(snapshot.get("updateTime")))
        except (TypeError, ValueError) as exc:
            raise TradeFillLedgerError("DAILY_SNAPSHOT_UPDATE_TIME_INVALID") from exc
        data = snapshot.get("data")
        if not isinstance(data, Mapping):
            raise TradeFillLedgerError("DAILY_SNAPSHOT_DATA_NOT_OBJECT")
        balances = data.get("balances")
        if not isinstance(balances, list):
            raise TradeFillLedgerError("DAILY_SNAPSHOT_BALANCES_NOT_LIST")
        for row in balances:
            if not isinstance(row, Mapping):
                raise TradeFillLedgerError("DAILY_SNAPSHOT_BALANCE_ROW_NOT_OBJECT")
            asset = _normalize_asset(row.get("asset"))
            if not asset:
                raise TradeFillLedgerError("DAILY_SNAPSHOT_ASSET_MISSING")
            free = _decimal(row.get("free", 0), field=f"snapshot:{asset}:free")
            locked = _decimal(row.get("locked", 0), field=f"snapshot:{asset}:locked")
            if free + locked > 0:
                assets.add(asset)

    return {
        "assets": sorted(assets),
        "snapshot_count": len(snapshots),
        "first_update_time_ms": min(update_times) if update_times else None,
        "last_update_time_ms": max(update_times) if update_times else None,
    }


def parse_open_order_symbols(rows: Sequence[Mapping[str, Any]]) -> list[str]:
    symbols: set[str] = set()
    for row in rows:
        if not isinstance(row, Mapping):
            raise TradeFillLedgerError("OPEN_ORDER_ROW_NOT_OBJECT")
        symbols.add(_normalize_symbol(row.get("symbol")))
    return sorted(symbols)


def parse_exchange_info(payload: Mapping[str, Any]) -> dict[str, dict[str, Any]]:
    rows = payload.get("symbols")
    if not isinstance(rows, list):
        raise TradeFillLedgerError("EXCHANGE_INFO_SYMBOLS_NOT_LIST")
    out: dict[str, dict[str, Any]] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").strip().upper()
        base = str(row.get("baseAsset") or "").strip().upper()
        quote = str(row.get("quoteAsset") or "").strip().upper()
        status = str(row.get("status") or "").strip().upper()
        if not symbol or not base or not quote:
            continue
        spot_allowed = row.get("isSpotTradingAllowed")
        if status != "TRADING" or spot_allowed is False:
            continue
        out[symbol] = {
            "symbol": symbol,
            "base_asset": base,
            "quote_asset": quote,
            "status": status,
        }
    if not out:
        raise TradeFillLedgerError("EXCHANGE_INFO_SPOT_MAP_EMPTY")
    return out


def discover_candidate_symbols(
    *,
    seed_assets: Sequence[str],
    exact_symbols: Mapping[str, Sequence[str]],
    exchange_symbols: Mapping[str, Mapping[str, Any]],
    quote_assets: Sequence[str] = DEFAULT_QUOTE_ASSETS,
    max_symbols: int = MAX_DISCOVERED_SYMBOLS,
) -> dict[str, Any]:
    normalized_quotes = [
        _normalize_asset(q)
        for q in quote_assets
        if _normalize_asset(q)
    ]
    quotes = tuple(dict.fromkeys(normalized_quotes))
    if not quotes:
        raise TradeFillLedgerError("QUOTE_ASSET_SET_EMPTY")

    symbol_sources: dict[str, set[str]] = {}
    for source, symbols in exact_symbols.items():
        for raw in symbols:
            symbol = _normalize_symbol(raw)
            symbol_sources.setdefault(symbol, set()).add(source)

    unmapped_assets: list[str] = []
    for raw_asset in seed_assets:
        asset = _normalize_asset(raw_asset)
        if not asset or asset in quotes:
            continue
        mapped = False
        for quote in quotes:
            symbol = f"{asset}{quote}"
            if symbol in exchange_symbols:
                symbol_sources.setdefault(symbol, set()).add("DISCOVERED_ASSET_QUOTE_PAIR")
                mapped = True
        if not mapped:
            unmapped_assets.append(asset)

    if len(symbol_sources) > max_symbols:
        raise TradeFillLedgerError(
            f"SYMBOL_BUDGET_EXCEEDED:{len(symbol_sources)}>{max_symbols}"
        )

    return {
        "candidate_symbols": sorted(symbol_sources),
        "symbol_sources": {
            symbol: sorted(sources)
            for symbol, sources in sorted(symbol_sources.items())
        },
        "quote_assets": list(quotes),
        "unmapped_assets": sorted(set(unmapped_assets)),
        "max_symbols": max_symbols,
    }


def _symbol_meta(
    symbol: str,
    exchange_symbols: Mapping[str, Mapping[str, Any]],
    quote_assets: Sequence[str],
) -> tuple[str | None, str | None]:
    known = exchange_symbols.get(symbol)
    if known is not None:
        return (
            str(known.get("base_asset") or "") or None,
            str(known.get("quote_asset") or "") or None,
        )
    quotes = {
        _normalize_asset(q)
        for q in quote_assets
        if _normalize_asset(q)
    }
    for quote in sorted((q for q in quotes if q), key=len, reverse=True):
        if symbol.endswith(quote) and len(symbol) > len(quote):
            return symbol[: -len(quote)], quote
    return None, None


def parse_trade_rows(
    symbol: str,
    rows: Sequence[Mapping[str, Any]],
    *,
    exchange_symbols: Mapping[str, Mapping[str, Any]],
    quote_assets: Sequence[str],
) -> list[dict[str, Any]]:
    symbol = _normalize_symbol(symbol)
    base_asset, quote_asset = _symbol_meta(symbol, exchange_symbols, quote_assets)
    parsed: list[dict[str, Any]] = []
    for row in rows:
        if not isinstance(row, Mapping):
            raise TradeFillLedgerError("TRADE_ROW_NOT_OBJECT")
        row_symbol = _normalize_symbol(row.get("symbol") or symbol)
        if row_symbol != symbol:
            raise TradeFillLedgerError(
                f"TRADE_SYMBOL_MISMATCH:{symbol}:{row_symbol}"
            )
        try:
            trade_id = int(row.get("id"))
            order_id = int(row.get("orderId"))
            order_list_id = int(row.get("orderListId", -1))
        except (TypeError, ValueError) as exc:
            raise TradeFillLedgerError(f"TRADE_IDENTITY_INVALID:{symbol}") from exc

        is_buyer = row.get("isBuyer")
        is_maker = row.get("isMaker")
        is_best_match = row.get("isBestMatch")
        if not isinstance(is_buyer, bool):
            raise TradeFillLedgerError(f"TRADE_IS_BUYER_INVALID:{symbol}:{trade_id}")
        if not isinstance(is_maker, bool):
            raise TradeFillLedgerError(f"TRADE_IS_MAKER_INVALID:{symbol}:{trade_id}")
        if not isinstance(is_best_match, bool):
            raise TradeFillLedgerError(f"TRADE_BEST_MATCH_INVALID:{symbol}:{trade_id}")

        price = _decimal(row.get("price"), field=f"{symbol}:{trade_id}:price")
        qty = _decimal(row.get("qty"), field=f"{symbol}:{trade_id}:qty")
        quote_qty = _decimal(
            row.get("quoteQty"),
            field=f"{symbol}:{trade_id}:quoteQty",
        )
        commission = _decimal(
            row.get("commission", 0),
            field=f"{symbol}:{trade_id}:commission",
        )
        if price <= 0 or qty <= 0:
            raise TradeFillLedgerError(f"TRADE_PRICE_OR_QTY_NONPOSITIVE:{symbol}:{trade_id}")

        commission_asset = str(row.get("commissionAsset") or "").strip().upper()
        if commission > 0 and not commission_asset:
            raise TradeFillLedgerError(
                f"TRADE_COMMISSION_ASSET_MISSING:{symbol}:{trade_id}"
            )

        side = "BUY" if is_buyer else "SELL"
        parsed.append({
            "event_id": f"SPOT_TRADE:{symbol}:{trade_id}",
            "event_type": f"TRADE_FILL_{side}",
            "flow_scope": "TRADE",
            "effective_for_external_flow": False,
            "source": "BINANCE_SPOT_MY_TRADES",
            "symbol": symbol,
            "base_asset": base_asset,
            "quote_asset": quote_asset,
            "trade_id": trade_id,
            "order_id": order_id,
            "order_list_id": order_list_id,
            "side": side,
            "price": _fmt(price),
            "qty": _fmt(qty),
            "quote_qty": _fmt(quote_qty),
            "commission": _fmt(commission),
            "commission_asset": commission_asset or None,
            "is_maker": is_maker,
            "is_best_match": is_best_match,
            "realized_pnl": None,
            "realized_pnl_method": "DEFERRED_TO_P6_A4_ACCOUNTING_RECONCILIATION",
            **_event_time_fields(
                row.get("time"),
                field=f"{symbol}:{trade_id}:time",
            ),
        })
    return parsed


def dedupe_trade_events(
    events: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for row in events:
        event_id = str(row.get("event_id") or "")
        if not event_id:
            raise TradeFillLedgerError("EVENT_ID_MISSING")
        normalized = dict(row)
        prior = by_id.get(event_id)
        if prior is None:
            by_id[event_id] = normalized
            continue
        if prior != normalized:
            raise TradeFillLedgerError(f"EVENT_ID_CONFLICT:{event_id}")
    return sorted(
        by_id.values(),
        key=lambda item: (
            item.get("event_time_ms") is None,
            item.get("event_time_ms") or 0,
            item["event_id"],
        ),
    )


def merge_trade_ledgers(
    existing_events: Sequence[Mapping[str, Any]],
    new_events: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    return dedupe_trade_events([*existing_events, *new_events])


@dataclass(slots=True)
class BinanceTradeFillReadOnlyClient(BinanceAccountReadOnlyClient):
    max_trade_requests: int = MAX_TRADE_REQUESTS
    trade_request_count: int = field(default=0, init=False)

    def daily_spot_snapshot_payload(
        self,
        start_ms: int,
        end_ms: int,
        *,
        limit: int,
    ) -> Mapping[str, Any]:
        body = self._signed_get(
            DAILY_SNAPSHOT_PATH,
            (
                ("type", "SPOT"),
                ("startTime", str(start_ms)),
                ("endTime", str(end_ms)),
                ("limit", str(limit)),
            ),
        )
        if not isinstance(body, Mapping):
            raise TradeFillLedgerError("DAILY_SNAPSHOT_RESPONSE_NOT_OBJECT")
        return body

    def open_order_rows(self) -> list[Mapping[str, Any]]:
        body = self._signed_get(OPEN_ORDERS_PATH)
        if not isinstance(body, list):
            raise TradeFillLedgerError("OPEN_ORDERS_RESPONSE_NOT_LIST")
        return body

    def exchange_info_payload(self) -> Mapping[str, Any]:
        try:
            response = self.session.get(
                f"{self.base_url}{EXCHANGE_INFO_PATH}",
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise TradeFillLedgerError("EXCHANGE_INFO_REQUEST_FAILED") from exc
        body = self._json(response, operation=EXCHANGE_INFO_PATH)
        if not isinstance(body, Mapping):
            raise TradeFillLedgerError("EXCHANGE_INFO_RESPONSE_NOT_OBJECT")
        return body

    def _request_trade_rows(
        self,
        symbol: str,
        extra: Sequence[tuple[str, str]] = (),
    ) -> list[Mapping[str, Any]]:
        if self.trade_request_count >= self.max_trade_requests:
            raise TradeFillLedgerError(
                f"TRADE_REQUEST_BUDGET_EXCEEDED:{self.max_trade_requests}"
            )
        self.trade_request_count += 1
        body = self._signed_get(
            MY_TRADES_PATH,
            (
                ("symbol", symbol),
                *extra,
                ("limit", str(TRADE_LIMIT)),
            ),
        )
        if not isinstance(body, list):
            raise TradeFillLedgerError(f"MY_TRADES_RESPONSE_NOT_LIST:{symbol}")
        return body

    def _complete_time_window_rows(
        self,
        symbol: str,
        start_ms: int,
        end_ms: int,
    ) -> list[Mapping[str, Any]]:
        if end_ms < start_ms:
            return []
        if end_ms - start_ms >= DAY_MS:
            raise TradeFillLedgerError(
                f"MY_TRADES_WINDOW_GT_24H:{symbol}:{start_ms}:{end_ms}"
            )
        rows = self._request_trade_rows(
            symbol,
            (
                ("startTime", str(start_ms)),
                ("endTime", str(end_ms)),
            ),
        )
        if len(rows) < TRADE_LIMIT:
            return rows
        if end_ms - start_ms <= MIN_SPLIT_WINDOW_MS:
            raise TradeFillLedgerError(
                f"TRADE_WINDOW_SATURATED:{symbol}:{start_ms}:{end_ms}"
            )
        midpoint = start_ms + (end_ms - start_ms) // 2
        left = self._complete_time_window_rows(
            symbol,
            start_ms,
            midpoint,
        )
        right = self._complete_time_window_rows(
            symbol,
            midpoint + 1,
            end_ms,
        )
        return [*left, *right]

    def trade_rows_for_window(
        self,
        symbol: str,
        start_ms: int,
        end_ms: int,
    ) -> tuple[list[Mapping[str, Any]], dict[str, Any]]:
        before = self.trade_request_count
        recent = self._request_trade_rows(symbol)
        recent_times: list[int] = []
        for row in recent:
            try:
                recent_times.append(int(row.get("time")))
            except (TypeError, ValueError) as exc:
                raise TradeFillLedgerError(
                    f"TRADE_TIME_INVALID:{symbol}"
                ) from exc

        complete_from_recent = (
            len(recent) < TRADE_LIMIT
            or (
                len(recent) == TRADE_LIMIT
                and recent_times
                and min(recent_times) <= start_ms
                and max(recent_times) <= end_ms
            )
        )
        if complete_from_recent:
            selected = [
                row
                for row in recent
                if start_ms <= int(row.get("time")) <= end_ms
            ]
            return selected, {
                "mode": "RECENT_PROBE_COMPLETE",
                "recent_probe_rows": len(recent),
                "window_rows": len(selected),
                "requests_used": self.trade_request_count - before,
                "coverage_complete": True,
            }

        rows: list[Mapping[str, Any]] = []
        cursor = start_ms
        while cursor <= end_ms:
            chunk_end = min(cursor + DAY_MS - 1, end_ms)
            rows.extend(
                self._complete_time_window_rows(
                    symbol,
                    cursor,
                    chunk_end,
                )
            )
            cursor = chunk_end + 1
        return rows, {
            "mode": "WINDOW_SPLIT_FALLBACK",
            "recent_probe_rows": len(recent),
            "window_rows": len(rows),
            "requests_used": self.trade_request_count - before,
            "coverage_complete": True,
        }


def build_trade_fill_ledger(
    credentials: AccountIntelligenceCredentials,
    *,
    start_ms: int,
    end_ms: int,
    a2_payload: Mapping[str, Any],
    a31_payload: Mapping[str, Any],
    explicit_symbols: Sequence[str] = (),
    quote_assets: Sequence[str] = DEFAULT_QUOTE_ASSETS,
    existing_events: Sequence[Mapping[str, Any]] = (),
    existing_symbol_coverage: Mapping[str, Mapping[str, Any]] | None = None,
    completed_symbols: Sequence[str] = (),
    max_symbols_per_run: int = MAX_SYMBOLS_PER_RUN,
    client: BinanceTradeFillReadOnlyClient | Any | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    _validate_window(start_ms, end_ms)
    if max_symbols_per_run < 1 or max_symbols_per_run > MAX_DISCOVERED_SYMBOLS:
        raise TradeFillLedgerError(
            f"INVALID_SYMBOL_BATCH_SIZE:{max_symbols_per_run}"
        )
    active = client or BinanceTradeFillReadOnlyClient(credentials)

    permission = evaluate_permission_payload(active.permission_payload())
    if not permission["accepted"]:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "FAIL_A3_2_A1_PERMISSION_RECHECK",
            "permission_contract": permission,
            "history_ingestion_enabled": False,
            "trade_history_ingestion_enabled": False,
            **{k: v for k, v in SAFETY.items() if k not in {
                "history_ingestion_enabled",
                "trade_history_ingestion_enabled",
            }},
        }

    a2_seed = extract_a2_seed_context(a2_payload)
    a31_assets = extract_a31_seed_assets(a31_payload)

    snapshot_days = max(
        7,
        min(
            30,
            int(math.ceil((end_ms - start_ms + 1) / DAY_MS)) + 1,
        ),
    )
    snapshot_payload = active.daily_spot_snapshot_payload(
        start_ms,
        end_ms,
        limit=snapshot_days,
    )
    snapshot_seed = parse_daily_snapshot_assets(snapshot_payload)

    open_orders = active.open_order_rows()
    open_order_symbols = parse_open_order_symbols(open_orders)

    exchange_payload = active.exchange_info_payload()
    exchange_symbols = parse_exchange_info(exchange_payload)

    existing_symbols = sorted({
        _normalize_symbol(row.get("symbol"))
        for row in existing_events
        if row.get("symbol")
    })
    seed_assets = sorted(set([
        *a2_seed["assets"],
        *a31_assets,
        *snapshot_seed["assets"],
    ]))
    symbol_discovery = discover_candidate_symbols(
        seed_assets=seed_assets,
        exact_symbols={
            "A2_VALUATION_PATH": a2_seed["symbols"],
            "CURRENT_OPEN_ORDER": open_order_symbols,
            "EXISTING_LEDGER": existing_symbols,
            "PRIOR_COMPLETED": completed_symbols,
            "OPERATOR_EXPLICIT": explicit_symbols,
        },
        exchange_symbols=exchange_symbols,
        quote_assets=quote_assets,
    )

    candidate_symbols = symbol_discovery["candidate_symbols"]
    candidate_set = set(candidate_symbols)
    completed_before = {
        _normalize_symbol(symbol)
        for symbol in completed_symbols
    }
    completed_before &= candidate_set
    pending_before = [
        symbol for symbol in candidate_symbols
        if symbol not in completed_before
    ]
    selected_this_run = pending_before[:max_symbols_per_run]

    all_new_events: list[dict[str, Any]] = []
    symbol_coverage: dict[str, dict[str, Any]] = {
        str(symbol): dict(value)
        for symbol, value in (existing_symbol_coverage or {}).items()
        if isinstance(value, Mapping)
    }
    completed_after = set(completed_before)
    request_budget_stop_reason = None
    for symbol in selected_this_run:
        try:
            rows, coverage = active.trade_rows_for_window(
                symbol,
                start_ms,
                end_ms,
            )
        except TradeFillLedgerError as exc:
            if str(exc).startswith("TRADE_REQUEST_BUDGET_EXCEEDED:"):
                request_budget_stop_reason = str(exc)
                break
            raise
        parsed = parse_trade_rows(
            symbol,
            rows,
            exchange_symbols=exchange_symbols,
            quote_assets=quote_assets,
        )
        all_new_events.extend(parsed)
        symbol_coverage[symbol] = {
            **coverage,
            "fill_count": len(parsed),
            "sources": symbol_discovery["symbol_sources"].get(symbol, []),
        }
        completed_after.add(symbol)

    remaining_symbols = [
        symbol for symbol in candidate_symbols
        if symbol not in completed_after
    ]
    candidate_complete = not remaining_symbols
    status = (
        "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER"
        if candidate_complete
        else "PARTIAL_A3_2_SYMBOL_BACKLOG"
    )

    merged = merge_trade_ledgers(existing_events, all_new_events)
    buy_count = sum(1 for row in merged if row.get("side") == "BUY")
    sell_count = sum(1 for row in merged if row.get("side") == "SELL")
    fee_assets = sorted({
        str(row.get("commission_asset"))
        for row in merged
        if row.get("commission_asset")
    })

    now = evaluated_at or datetime.now(UTC)
    if now.tzinfo is None:
        now = now.replace(tzinfo=UTC)

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": status,
        "evaluated_at": now.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "window": {
            "start_ms": start_ms,
            "end_ms": end_ms,
            "start_utc": _utc_iso_from_ms(start_ms),
            "end_utc": _utc_iso_from_ms(end_ms),
            "max_window_days": 29,
        },
        "permission_contract": permission,
        "coverage": {
            "candidate_symbol_trade_history_complete": candidate_complete,
            "account_wide_trade_history_complete": False,
            "symbol_discovery_mode": "BOUNDED_ACCOUNT_EVIDENCE",
            "default_quote_assets": symbol_discovery["quote_assets"],
            "limitations": list(COVERAGE_LIMITATIONS),
        },
        "symbol_discovery": {
            "a2_seed_asset_count": len(a2_seed["assets"]),
            "a2_exact_symbol_count": len(a2_seed["symbols"]),
            "a3_1_seed_asset_count": len(a31_assets),
            "daily_snapshot_asset_count": len(snapshot_seed["assets"]),
            "daily_snapshot_count": snapshot_seed["snapshot_count"],
            "open_order_symbol_count": len(open_order_symbols),
            "existing_ledger_symbol_count": len(existing_symbols),
            "explicit_symbol_count": len(set(map(_normalize_symbol, explicit_symbols))),
            "candidate_symbol_count": len(candidate_symbols),
            "candidate_symbols": candidate_symbols,
            "symbol_sources": symbol_discovery["symbol_sources"],
            "unmapped_assets": symbol_discovery["unmapped_assets"],
            "max_discovered_symbols": symbol_discovery["max_symbols"],
            "max_symbols_per_run": max_symbols_per_run,
        },
        "symbol_progress": {
            "completed_before_count": len(completed_before),
            "selected_this_run_count": len(selected_this_run),
            "completed_after_count": len(completed_after),
            "remaining_count": len(remaining_symbols),
            "completed_symbols": sorted(completed_after),
            "selected_this_run": selected_this_run,
            "remaining_symbols": remaining_symbols,
            "request_budget_stop_reason": request_budget_stop_reason,
            "window_frozen_for_resume": True,
        },
        "request_budget": {
            "trade_requests_used": getattr(active, "trade_request_count", None),
            "trade_request_limit": getattr(active, "max_trade_requests", MAX_TRADE_REQUESTS),
        },
        "symbol_coverage": symbol_coverage,
        "fill_count": len(merged),
        "buy_fill_count": buy_count,
        "sell_fill_count": sell_count,
        "fee_asset_count": len(fee_assets),
        "fee_assets": fee_assets,
        "events": merged,
        "realized_pnl": {
            "status": "NOT_COMPUTED_A3_2",
            "owner": "P6_A4_ACCOUNTING_RECONCILIATION",
        },
        **SAFETY,
    }
