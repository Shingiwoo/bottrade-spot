from __future__ import annotations

"""P6 Account Performance V2 bounded incremental REST ingestion."""

from dataclasses import dataclass, field
import hashlib
from datetime import UTC, datetime
from typing import Any, Mapping, Sequence

from .binance_account_cashflow_ledger_v1 import (
    BinanceCashflowReadOnlyClient,
    SPOT_TRANSFER_TYPES,
    parse_deposits,
    parse_transfers,
    parse_withdrawals,
)
from .binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
    evaluate_permission_payload,
)
from .binance_account_performance_v2_store import AccountPerformanceV2Store
from .binance_account_trade_fill_ledger_v1 import (
    BinanceTradeFillReadOnlyClient,
    TRADE_LIMIT,
)

MODEL = "SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_INCREMENTAL_REST"
SCHEMA_VERSION = "2.0.0"
NORMAL_MAX_TRADE_REQUESTS = 10
GAP_MAX_TRADE_REQUESTS = 20
MAX_CASHFLOW_SIGNED_REQUESTS = 20
CASHFLOW_OVERLAP_MS = 5 * 60 * 1000
QUOTE_ASSET = "USDT"
FIAT_PAYMENTS_PATH = "/sapi/v1/fiat/payments"
FIAT_PAGE_SIZE = 500
FIAT_SUCCESS_STATUSES = {"COMPLETED", "SUCCESSFUL", "FINISHED"}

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


class IncrementalRestError(RuntimeError):
    pass


def _now_ms() -> int:
    return int(datetime.now(UTC).timestamp() * 1000)


def _trade_cursors(store: AccountPerformanceV2Store) -> dict[str, int]:
    rows = store.connection.execute(
        "SELECT state_key,state_value FROM sync_state "
        "WHERE namespace='trade_cursor' ORDER BY state_key"
    ).fetchall()
    out: dict[str, int] = {}
    for row in rows:
        symbol = str(row["state_key"]).strip().upper()
        try:
            cursor = int(row["state_value"])
        except (TypeError, ValueError) as exc:
            raise IncrementalRestError(
                f"INVALID_TRADE_CURSOR:{symbol}:{row['state_value']}"
            ) from exc
        if cursor < 0:
            raise IncrementalRestError(f"NEGATIVE_TRADE_CURSOR:{symbol}")
        out[symbol] = cursor
    return out


def _set_state(store, namespace, key, value, *, monotonic_int=False):
    with store.transaction() as conn:
        store._set_sync_state_locked(
            conn,
            namespace,
            key,
            value,
            updated_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            monotonic_int=monotonic_int,
        )


def _select_symbols(symbols, *, after_symbol, limit):
    ordered = sorted(dict.fromkeys(
        str(s).strip().upper() for s in symbols if str(s).strip()
    ))
    if not ordered or limit <= 0:
        return []
    if after_symbol in ordered:
        idx = ordered.index(after_symbol) + 1
        ordered = ordered[idx:] + ordered[:idx]
    return ordered[:limit]


def _normalize_my_trade(symbol, row, *, requested_from_id):
    symbol = str(symbol).strip().upper()
    row_symbol = str(row.get("symbol") or symbol).strip().upper()
    if row_symbol != symbol:
        raise IncrementalRestError(f"TRADE_SYMBOL_MISMATCH:{symbol}:{row_symbol}")
    try:
        trade_id = int(row.get("id"))
        order_id = int(row.get("orderId"))
        event_time_ms = int(row.get("time"))
    except (TypeError, ValueError) as exc:
        raise IncrementalRestError(f"TRADE_IDENTITY_INVALID:{symbol}") from exc
    if trade_id < requested_from_id:
        raise IncrementalRestError(
            f"TRADE_ID_BEFORE_CURSOR:{symbol}:{trade_id}<{requested_from_id}"
        )
    is_buyer = row.get("isBuyer")
    if not isinstance(is_buyer, bool):
        raise IncrementalRestError(f"TRADE_IS_BUYER_INVALID:{symbol}:{trade_id}")
    if not symbol.endswith(QUOTE_ASSET) or len(symbol) <= len(QUOTE_ASSET):
        raise IncrementalRestError(f"NON_USDT_SYMBOL_NOT_SUPPORTED_P2:{symbol}")
    return {
        "event_id": f"SPOT_TRADE:{symbol}:{trade_id}",
        "event_type": "TRADE_FILL_BUY" if is_buyer else "TRADE_FILL_SELL",
        "flow_scope": "TRADE",
        "effective_for_external_flow": False,
        "source": "BINANCE_SPOT_MY_TRADES",
        "symbol": symbol,
        "base_asset": symbol[:-len(QUOTE_ASSET)],
        "quote_asset": QUOTE_ASSET,
        "trade_id": trade_id,
        "order_id": order_id,
        "order_list_id": int(row.get("orderListId", -1)),
        "side": "BUY" if is_buyer else "SELL",
        "price": str(row.get("price")),
        "qty": str(row.get("qty")),
        "quote_qty": str(row.get("quoteQty")),
        "commission": str(row.get("commission", "0")),
        "commission_asset": str(row.get("commissionAsset") or "").strip().upper() or None,
        "is_maker": row.get("isMaker"),
        "is_best_match": row.get("isBestMatch"),
        "event_time_ms": event_time_ms,
        "event_time_wib": None,
        "realized_pnl": None,
        "realized_pnl_method": "DEFERRED_TO_P4_ACCOUNTING",
    }


def _validate_permission(client):
    payload = client.permission_payload()
    if not isinstance(payload, Mapping):
        raise IncrementalRestError("PERMISSION_PAYLOAD_NOT_OBJECT")
    result = evaluate_permission_payload(payload)
    if not result["accepted"]:
        raise IncrementalRestError("READ_ONLY_PERMISSION_RECHECK_FAILED")
    return result


def _fiat_order_hash(row: Mapping[str, Any]) -> str:
    existing = str(row.get("order_hash") or "").strip().lower()
    if existing:
        if len(existing) != 64 or any(ch not in "0123456789abcdef" for ch in existing):
            raise IncrementalRestError("FIAT_ORDER_HASH_INVALID")
        return existing
    raw = str(row.get("orderNo") or "").strip()
    if not raw:
        raise IncrementalRestError("FIAT_ORDER_IDENTITY_MISSING")
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def parse_fiat_sell_rows(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    events = []
    for row in rows:
        if not isinstance(row, Mapping):
            raise IncrementalRestError("FIAT_PAYMENT_ROW_NOT_OBJECT")
        order_hash = _fiat_order_hash(row)
        status = str(row.get("status") or "").strip().upper()
        asset = str(row.get("cryptoCurrency") or "").strip().upper()
        fiat_currency = str(row.get("fiatCurrency") or "").strip().upper()
        if not asset or not fiat_currency:
            raise IncrementalRestError("FIAT_PAYMENT_CURRENCY_MISSING")
        try:
            event_time_ms = int(row.get("createTime"))
        except (TypeError, ValueError) as exc:
            raise IncrementalRestError("FIAT_PAYMENT_CREATE_TIME_INVALID") from exc
        if event_time_ms < 0:
            raise IncrementalRestError("FIAT_PAYMENT_CREATE_TIME_INVALID")
        amount = str(row.get("obtainAmount") or "").strip()
        if not amount:
            raise IncrementalRestError("FIAT_PAYMENT_OBTAIN_AMOUNT_MISSING")
        fee = str(row.get("totalFee") or "0").strip()
        events.append({
            "event_id": f"FIAT_SELL:{order_hash}",
            "event_type": "FIAT_SELL",
            "flow_scope": "EXTERNAL",
            "spot_direction": "OUT",
            "effective_for_external_flow": status in FIAT_SUCCESS_STATUSES,
            "source": "BINANCE_FIAT_PAYMENTS",
            "asset": asset,
            "amount": amount,
            "fee_asset": fiat_currency,
            "fee_amount": fee,
            "status": status,
            "source_id_hash": order_hash,
            "source_amount": str(row.get("sourceAmount") or "0"),
            "fiat_currency": fiat_currency,
            "price": str(row.get("price") or "0"),
            "event_time_ms": event_time_ms,
            "event_time_wib": None,
            "time_basis": "BINANCE_CREATE_TIME_EPOCH_MS",
        })
    return events


def run_trade_incremental_cycle(
    store: AccountPerformanceV2Store,
    *,
    client: BinanceTradeFillReadOnlyClient | Any,
    symbols: Sequence[str] | None = None,
    mode: str = "NORMAL",
):
    mode = str(mode).strip().upper()
    request_limit = (
        NORMAL_MAX_TRADE_REQUESTS if mode == "NORMAL"
        else GAP_MAX_TRADE_REQUESTS if mode == "GAP_RECOVERY"
        else None
    )
    if request_limit is None:
        raise IncrementalRestError(f"INVALID_TRADE_MODE:{mode}")

    permission = _validate_permission(client)
    cursors = _trade_cursors(store)
    requested_symbols = sorted(cursors) if symbols is None else sorted(
        dict.fromkeys(str(s).strip().upper() for s in symbols)
    )
    missing = [s for s in requested_symbols if s not in cursors]
    if missing:
        raise IncrementalRestError("UNSEEDED_TRADE_CURSOR:" + ",".join(missing))

    selected = _select_symbols(
        requested_symbols,
        after_symbol=store.get_sync_state("p2", "trade_scan_after_symbol"),
        limit=request_limit,
    )
    if hasattr(client, "max_trade_requests"):
        client.max_trade_requests = request_limit

    inserted = 0
    received = 0
    full_page_symbols = []
    symbol_results = []
    for symbol in selected:
        from_id = cursors[symbol]
        before = int(getattr(client, "trade_request_count", 0))
        rows = client._request_trade_rows(
            symbol, (("fromId", str(from_id)),)
        )
        after = int(getattr(client, "trade_request_count", before + 1))
        if not isinstance(rows, list):
            raise IncrementalRestError(f"MY_TRADES_RESPONSE_NOT_LIST:{symbol}")
        parsed = [
            _normalize_my_trade(symbol, row, requested_from_id=from_id)
            for row in rows
        ]
        ids = [int(x["trade_id"]) for x in parsed]
        if len(ids) != len(set(ids)):
            raise IncrementalRestError(f"DUPLICATE_TRADE_ID_IN_PAGE:{symbol}")
        parsed.sort(key=lambda x: int(x["trade_id"]))
        symbol_inserted = 0
        for event in parsed:
            tid = int(event["trade_id"])
            if store.persist_trade_and_cursor(event, next_from_id=tid + 1):
                inserted += 1
                symbol_inserted += 1
        received += len(parsed)
        if len(parsed) == TRADE_LIMIT:
            full_page_symbols.append(symbol)
        symbol_results.append({
            "symbol": symbol,
            "from_id": from_id,
            "rows_received": len(parsed),
            "rows_inserted": symbol_inserted,
            "requests_used": max(0, after - before),
            "next_from_id": store.get_sync_state("trade_cursor", symbol),
            "continuation_required": len(parsed) == TRADE_LIMIT,
        })

    if selected:
        _set_state(store, "p2", "trade_scan_after_symbol", selected[-1])

    requests_used = int(getattr(client, "trade_request_count", len(selected)))
    if requests_used > request_limit:
        raise IncrementalRestError(
            f"TRADE_REQUEST_BUDGET_EXCEEDED:{requests_used}>{request_limit}"
        )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_P2_TRADE_INCREMENTAL",
        "mode": mode,
        "permission_contract": permission,
        "request_limit": request_limit,
        "requests_used": requests_used,
        "symbols_available": len(requested_symbols),
        "symbols_selected": selected,
        "rows_received": received,
        "rows_inserted": inserted,
        "full_page_symbols": full_page_symbols,
        "historical_replay": False,
        "daily_account_snapshot_used": False,
        "symbol_results": symbol_results,
        **SAFETY,
    }


@dataclass(slots=True)
class BudgetedCashflowReadOnlyClient(BinanceCashflowReadOnlyClient):
    max_signed_requests: int = MAX_CASHFLOW_SIGNED_REQUESTS
    signed_request_count: int = field(default=0, init=False)

    def _signed_get(self, path, extra=()):
        if self.signed_request_count >= self.max_signed_requests:
            raise IncrementalRestError(
                f"CASHFLOW_REQUEST_BUDGET_EXCEEDED:{self.max_signed_requests}"
            )
        self.signed_request_count += 1
        return super()._signed_get(path, extra)

    def fiat_sell_rows(self, start_ms: int, end_ms: int):
        rows = []
        page = 1
        while True:
            body = self._signed_get(
                FIAT_PAYMENTS_PATH,
                (
                    ("transactionType", "1"),
                    ("beginTime", str(start_ms)),
                    ("endTime", str(end_ms)),
                    ("page", str(page)),
                    ("rows", str(FIAT_PAGE_SIZE)),
                ),
            )
            if not isinstance(body, Mapping):
                raise IncrementalRestError("FIAT_PAYMENTS_RESPONSE_NOT_OBJECT")
            if body.get("success") is not True or str(body.get("code") or "") not in {"000000", "0"}:
                raise IncrementalRestError(
                    f"FIAT_PAYMENTS_RESPONSE_NOT_SUCCESS:{body.get('code')}:{body.get('message')}"
                )
            data = body.get("data")
            try:
                total = int(body.get("total") or 0)
            except (TypeError, ValueError) as exc:
                raise IncrementalRestError("FIAT_PAYMENTS_TOTAL_INVALID") from exc
            if data is None and total == 0:
                data = []
            if not isinstance(data, list):
                raise IncrementalRestError("FIAT_PAYMENTS_DATA_NOT_LIST")
            rows.extend(data)
            if len(rows) >= total or len(data) < FIAT_PAGE_SIZE:
                return rows
            page += 1


def run_cashflow_incremental_cycle(
    store: AccountPerformanceV2Store,
    *,
    client: BinanceCashflowReadOnlyClient | Any,
    end_ms: int | None = None,
    overlap_ms: int = CASHFLOW_OVERLAP_MS,
):
    if overlap_ms < 0:
        raise IncrementalRestError("NEGATIVE_CASHFLOW_OVERLAP")
    permission = _validate_permission(client)
    prior_text = store.get_sync_state("cashflow", "last_end_ms")
    if prior_text is None:
        prior_text = store.get_sync_state("bootstrap", "bootstrap_end_ms")
    if prior_text is None:
        raise IncrementalRestError("CASHFLOW_BASELINE_MISSING")
    try:
        prior_end_ms = int(prior_text)
    except ValueError as exc:
        raise IncrementalRestError(
            f"INVALID_CASHFLOW_CHECKPOINT:{prior_text}"
        ) from exc

    target_end_ms = _now_ms() if end_ms is None else int(end_ms)
    if target_end_ms < prior_end_ms:
        raise IncrementalRestError(
            f"CASHFLOW_END_REGRESSION:{target_end_ms}<{prior_end_ms}"
        )
    start_ms = max(0, prior_end_ms - overlap_ms)

    deposit_rows = client.deposit_rows(start_ms, target_end_ms)
    withdrawal_rows = client.withdrawal_rows(start_ms, target_end_ms)
    fiat_rows = client.fiat_sell_rows(start_ms, target_end_ms)
    transfer_rows = []
    transfers_by_type = {}
    for transfer_type in SPOT_TRANSFER_TYPES:
        rows = client.transfer_rows(transfer_type, start_ms, target_end_ms)
        if not isinstance(rows, list):
            raise IncrementalRestError(
                f"TRANSFER_ROWS_NOT_LIST:{transfer_type}"
            )
        transfers_by_type[transfer_type] = len(rows)
        transfer_rows.extend(rows)

    events = [
        *parse_deposits(deposit_rows),
        *parse_withdrawals(withdrawal_rows),
        *parse_transfers(transfer_rows),
        *parse_fiat_sell_rows(fiat_rows),
    ]
    inserted = 0
    now = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    with store.transaction() as conn:
        for event in events:
            if store._insert_cashflow_locked(conn, event, ingested_at=now):
                inserted += 1
        store._set_sync_state_locked(
            conn,
            "cashflow",
            "last_end_ms",
            str(target_end_ms),
            updated_at=now,
            monotonic_int=True,
        )

    requests_used = getattr(client, "signed_request_count", None)
    if requests_used is not None and int(requests_used) > MAX_CASHFLOW_SIGNED_REQUESTS:
        raise IncrementalRestError(
            f"CASHFLOW_REQUEST_BUDGET_EXCEEDED:{requests_used}"
        )
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_P2_CASHFLOW_INCREMENTAL",
        "permission_contract": permission,
        "window": {
            "prior_end_ms": prior_end_ms,
            "start_ms": start_ms,
            "end_ms": target_end_ms,
            "overlap_ms": overlap_ms,
        },
        "source_counts": {
            "deposits": len(deposit_rows),
            "withdrawals": len(withdrawal_rows),
            "fiat_sells": len(fiat_rows),
            "transfers": len(transfer_rows),
            "transfers_by_type": transfers_by_type,
        },
        "rows_received": len(events),
        "rows_inserted": inserted,
        "signed_requests_used": requests_used,
        "signed_request_limit": MAX_CASHFLOW_SIGNED_REQUESTS,
        "checkpoint_committed": True,
        "historical_replay": False,
        "daily_account_snapshot_used": False,
        **SAFETY,
    }


def import_sanitized_fiat_provenance(
    store: AccountPerformanceV2Store,
    payload: Mapping[str, Any],
) -> dict[str, Any]:
    rows = payload.get("rows")
    if not isinstance(rows, list):
        raise IncrementalRestError("FIAT_PROVENANCE_ROWS_NOT_LIST")
    events = parse_fiat_sell_rows(rows)
    inserted = 0
    now = datetime.now(UTC).isoformat().replace("+00:00", "Z")
    with store.transaction() as conn:
        for event in events:
            if store._insert_cashflow_locked(conn, event, ingested_at=now):
                inserted += 1
    return {
        "status": "PASS_P6_FIAT_PROVENANCE_IMPORT",
        "rows_received": len(rows),
        "rows_inserted": inserted,
        "weekly_usdt": str(payload.get("weekly_usdt") or ""),
        "monthly_usdt": str(payload.get("monthly_usdt") or ""),
        "by_wib_date": payload.get("by_wib_date") or {},
        **SAFETY,
    }


def build_live_clients(credentials: AccountIntelligenceCredentials):
    return (
        BinanceTradeFillReadOnlyClient(
            credentials, max_trade_requests=NORMAL_MAX_TRADE_REQUESTS
        ),
        BudgetedCashflowReadOnlyClient(credentials),
    )
