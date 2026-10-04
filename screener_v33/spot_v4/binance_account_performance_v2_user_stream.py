from __future__ import annotations

"""P6 Account Performance V2 Spot User Data Stream ingestion and gap recovery.

P3 consumes Binance Spot WebSocket API User Data Stream events. It persists
execution fills using the same economic identity as REST myTrades, records
account/balance events as evidence, and requires bounded P2 REST recovery after
connectivity gaps. It has no trading/order/transfer authority.
"""

from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import hashlib
import hmac
import json
import time
from typing import Any, Mapping
from urllib.parse import urlencode

from .binance_account_intelligence_security_v1 import AccountIntelligenceCredentials
from .binance_account_performance_v2_incremental_rest import (
    GAP_MAX_TRADE_REQUESTS,
    run_cashflow_incremental_cycle,
    run_trade_incremental_cycle,
)
from .binance_account_performance_v2_store import AccountPerformanceV2Store

MODEL = "SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_USER_STREAM"
SCHEMA_VERSION = "2.1.0"
WS_API_URL = "wss://ws-api.binance.com:443/ws-api/v3?returnRateLimits=false"
SUBSCRIBE_METHOD = "userDataStream.subscribe.signature"
DEFAULT_RECV_WINDOW_MS = 5000
MAX_RECOVERY_STEPS = 10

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


class UserStreamError(RuntimeError):
    pass


def _now_ms() -> int:
    return int(datetime.now(UTC).timestamp() * 1000)


def _decimal(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise UserStreamError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite() or out < 0:
        raise UserStreamError(f"INVALID_DECIMAL:{field}")
    return out


def _set_state(
    store: AccountPerformanceV2Store,
    key: str,
    value: str,
    *,
    monotonic_int: bool = False,
) -> None:
    with store.transaction() as conn:
        store._set_sync_state_locked(
            conn,
            "stream",
            key,
            value,
            updated_at=datetime.now(UTC).isoformat().replace("+00:00", "Z"),
            monotonic_int=monotonic_int,
        )


def _cursor_symbols(store: AccountPerformanceV2Store) -> list[str]:
    rows = store.connection.execute(
        "SELECT state_key FROM sync_state "
        "WHERE namespace='trade_cursor' ORDER BY state_key"
    ).fetchall()
    return [str(row["state_key"]) for row in rows]


def build_signed_subscription_request(
    credentials: AccountIntelligenceCredentials,
    *,
    timestamp_ms: int,
    request_id: str = "account-performance-v2-user-stream",
    recv_window_ms: int = DEFAULT_RECV_WINDOW_MS,
) -> dict[str, Any]:
    if recv_window_ms <= 0 or recv_window_ms > 60_000:
        raise UserStreamError("INVALID_RECV_WINDOW")
    params = {
        "apiKey": credentials.api_key,
        "recvWindow": recv_window_ms,
        "timestamp": int(timestamp_ms),
    }
    payload = urlencode(sorted(params.items()))
    signature = hmac.new(
        credentials.secret_key.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    params["signature"] = signature
    return {
        "id": request_id,
        "method": SUBSCRIBE_METHOD,
        "params": params,
    }


class WebSocketApiUserStreamTransport:
    """Small adapter around websocket-client; imported lazily at runtime."""

    def __init__(
        self,
        credentials: AccountIntelligenceCredentials,
        *,
        url: str = WS_API_URL,
        timeout_seconds: int = 30,
    ) -> None:
        self.credentials = credentials
        self.url = url
        self.timeout_seconds = timeout_seconds
        self.ws: Any | None = None
        self.subscription_id: int | None = None

    def connect(self) -> int:
        try:
            import websocket
        except ImportError as exc:
            raise UserStreamError(
                "WEBSOCKET_CLIENT_DEPENDENCY_MISSING"
            ) from exc
        self.ws = websocket.create_connection(
            self.url,
            timeout=self.timeout_seconds,
        )
        request = build_signed_subscription_request(
            self.credentials,
            timestamp_ms=_now_ms(),
        )
        self.ws.send(json.dumps(request, separators=(",", ":")))
        raw = self.ws.recv()
        try:
            response = json.loads(raw)
        except (TypeError, json.JSONDecodeError) as exc:
            raise UserStreamError("SUBSCRIBE_RESPONSE_INVALID_JSON") from exc
        if not isinstance(response, Mapping) or int(response.get("status", 0)) != 200:
            raise UserStreamError(
                f"SUBSCRIBE_FAILED:{response.get('status') if isinstance(response, Mapping) else 'INVALID'}"
            )
        result = response.get("result")
        if not isinstance(result, Mapping):
            raise UserStreamError("SUBSCRIBE_RESULT_NOT_OBJECT")
        try:
            self.subscription_id = int(result["subscriptionId"])
        except (KeyError, TypeError, ValueError) as exc:
            raise UserStreamError("SUBSCRIPTION_ID_MISSING") from exc
        return self.subscription_id

    def recv_event(self) -> Mapping[str, Any]:
        if self.ws is None:
            raise UserStreamError("STREAM_NOT_CONNECTED")
        raw = self.ws.recv()
        try:
            frame = json.loads(raw)
        except (TypeError, json.JSONDecodeError) as exc:
            raise UserStreamError("STREAM_FRAME_INVALID_JSON") from exc
        if not isinstance(frame, Mapping):
            raise UserStreamError("STREAM_FRAME_NOT_OBJECT")
        event = frame.get("event")
        if not isinstance(event, Mapping):
            raise UserStreamError("STREAM_EVENT_NOT_OBJECT")
        return event

    def close(self) -> None:
        if self.ws is not None:
            try:
                self.ws.close()
            finally:
                self.ws = None


def prepare_gap_recovery(
    store: AccountPerformanceV2Store,
    *,
    reason: str,
    at_ms: int | None = None,
) -> dict[str, Any]:
    symbols = _cursor_symbols(store)
    when = _now_ms() if at_ms is None else int(at_ms)
    _set_state(store, "recovery_required", "1")
    _set_state(store, "gap_symbols_json", json.dumps(symbols, separators=(",", ":")))
    _set_state(store, "cashflow_recovery_pending", "1")
    _set_state(store, "gap_reason", str(reason)[:160])
    _set_state(store, "gap_started_ms", str(when), monotonic_int=True)
    return {
        "status": "GAP_RECOVERY_REQUIRED",
        "symbol_count": len(symbols),
        "reason": str(reason)[:160],
        "at_ms": when,
    }


def mark_stream_disconnected(
    store: AccountPerformanceV2Store,
    *,
    reason: str,
    at_ms: int | None = None,
) -> dict[str, Any]:
    when = _now_ms() if at_ms is None else int(at_ms)
    _set_state(store, "connected", "0")
    _set_state(store, "last_disconnect_ms", str(when), monotonic_int=True)
    return prepare_gap_recovery(store, reason=reason, at_ms=when)


def mark_stream_connected(
    store: AccountPerformanceV2Store,
    *,
    at_ms: int | None = None,
) -> None:
    when = _now_ms() if at_ms is None else int(at_ms)
    _set_state(store, "connected", "1")
    _set_state(store, "last_connect_ms", str(when), monotonic_int=True)


def _trade_from_execution_report(event: Mapping[str, Any]) -> dict[str, Any] | None:
    if str(event.get("e") or "") != "executionReport":
        return None
    if str(event.get("x") or "").upper() != "TRADE":
        return None
    symbol = str(event.get("s") or "").strip().upper()
    side = str(event.get("S") or "").strip().upper()
    if not symbol or side not in {"BUY", "SELL"}:
        raise UserStreamError("EXECUTION_REPORT_IDENTITY_INVALID")
    try:
        trade_id = int(event.get("t"))
        order_id = int(event.get("i"))
        event_time_ms = int(event.get("T", event.get("E")))
    except (TypeError, ValueError) as exc:
        raise UserStreamError("EXECUTION_REPORT_IDS_INVALID") from exc
    if trade_id < 0 or order_id < 0 or event_time_ms < 0:
        raise UserStreamError("EXECUTION_REPORT_IDS_NEGATIVE")

    qty = _decimal(event.get("l"), field="last_executed_qty")
    price = _decimal(event.get("L"), field="last_executed_price")
    if qty <= 0 or price <= 0:
        raise UserStreamError("EXECUTION_REPORT_FILL_NONPOSITIVE")
    raw_quote = event.get("Y")
    quote_qty = (
        price * qty
        if raw_quote in (None, "")
        else _decimal(raw_quote, field="last_quote_qty")
    )
    commission = _decimal(event.get("n", 0), field="commission")
    return {
        "event_id": f"SPOT_TRADE:{symbol}:{trade_id}",
        "source": "BINANCE_SPOT_MY_TRADES",
        "symbol": symbol,
        "trade_id": trade_id,
        "order_id": order_id,
        "side": side,
        "price": str(price),
        "qty": str(qty),
        "quote_qty": str(quote_qty),
        "commission": str(commission),
        "commission_asset": str(event.get("N") or "").strip().upper() or None,
        "event_time_ms": event_time_ms,
        "event_time_wib": None,
    }


def process_stream_event(
    store: AccountPerformanceV2Store,
    frame: Mapping[str, Any],
) -> dict[str, Any]:
    event = frame.get("event") if isinstance(frame.get("event"), Mapping) else frame
    if not isinstance(event, Mapping):
        raise UserStreamError("STREAM_EVENT_NOT_OBJECT")
    event_type = str(event.get("e") or "").strip()
    if not event_type:
        raise UserStreamError("STREAM_EVENT_TYPE_MISSING")

    evidence_inserted = store.insert_stream_event(event)
    try:
        event_time_ms = int(event.get("E"))
    except (TypeError, ValueError) as exc:
        raise UserStreamError("STREAM_EVENT_TIME_INVALID") from exc
    _set_state(store, "last_event_ms", str(event_time_ms), monotonic_int=True)
    _set_state(store, "last_event_type", event_type)

    if event_type in {"eventStreamTerminated", "serverShutdown"}:
        mark_stream_disconnected(
            store,
            reason=event_type,
            at_ms=event_time_ms,
        )
        return {
            "status": "STREAM_TERMINATED",
            "event_type": event_type,
            "evidence_inserted": evidence_inserted,
            **SAFETY,
        }

    trade = _trade_from_execution_report(event)
    trade_inserted = False
    if trade is not None:
        trade_inserted = store.persist_trade_and_cursor(
            trade,
            next_from_id=int(trade["trade_id"]) + 1,
        )

    return {
        "status": "PASS_STREAM_EVENT",
        "event_type": event_type,
        "evidence_inserted": evidence_inserted,
        "trade_fill": trade is not None,
        "trade_inserted": trade_inserted,
        "forward_symbol_captured": (
            trade["symbol"] if trade is not None else None
        ),
        **SAFETY,
    }


def run_gap_recovery_once(
    store: AccountPerformanceV2Store,
    *,
    trade_client: Any,
    cashflow_client: Any,
    cashflow_end_ms: int | None = None,
) -> dict[str, Any]:
    if store.get_sync_state("stream", "recovery_required") != "1":
        return {"status": "NO_RECOVERY_REQUIRED", **SAFETY}

    raw = store.get_sync_state("stream", "gap_symbols_json")
    if raw is None:
        prepare_gap_recovery(store, reason="RECOVERY_STATE_REBUILT")
        raw = store.get_sync_state("stream", "gap_symbols_json") or "[]"
    try:
        remaining = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise UserStreamError("GAP_SYMBOL_STATE_INVALID_JSON") from exc
    if not isinstance(remaining, list) or any(not isinstance(x, str) for x in remaining):
        raise UserStreamError("GAP_SYMBOL_STATE_INVALID")

    batch = remaining[:GAP_MAX_TRADE_REQUESTS]
    trade_result = None
    if batch:
        if hasattr(trade_client, "trade_request_count"):
            trade_client.trade_request_count = 0
        trade_result = run_trade_incremental_cycle(
            store,
            client=trade_client,
            symbols=batch,
            mode="GAP_RECOVERY",
        )
        remaining = remaining[len(batch):]
        _set_state(
            store,
            "gap_symbols_json",
            json.dumps(remaining, separators=(",", ":")),
        )

    cashflow_result = None
    if not remaining and store.get_sync_state(
        "stream", "cashflow_recovery_pending"
    ) == "1":
        if hasattr(cashflow_client, "signed_request_count"):
            cashflow_client.signed_request_count = 0
        cashflow_result = run_cashflow_incremental_cycle(
            store,
            client=cashflow_client,
            end_ms=cashflow_end_ms,
        )
        _set_state(store, "cashflow_recovery_pending", "0")

    complete = (
        not remaining
        and store.get_sync_state("stream", "cashflow_recovery_pending") != "1"
    )
    if complete:
        _set_state(store, "recovery_required", "0")
        _set_state(store, "last_recovery_ms", str(_now_ms()), monotonic_int=True)

    return {
        "status": "PASS_GAP_RECOVERY_COMPLETE" if complete else "PASS_GAP_RECOVERY_CONTINUE",
        "trade_result": trade_result,
        "cashflow_result": cashflow_result,
        "remaining_symbols": len(remaining),
        "recovery_required": not complete,
        **SAFETY,
    }


def run_stream_session(
    store: AccountPerformanceV2Store,
    *,
    transport: Any,
    trade_client: Any,
    cashflow_client: Any,
    max_events: int = 1000,
) -> dict[str, Any]:
    subscription_id = transport.connect()
    mark_stream_connected(store)
    prepare_gap_recovery(store, reason="STREAM_SESSION_START")
    recovery_steps = 0
    while store.get_sync_state("stream", "recovery_required") == "1":
        recovery_steps += 1
        if recovery_steps > MAX_RECOVERY_STEPS:
            mark_stream_disconnected(store, reason="RECOVERY_STEP_LIMIT")
            raise UserStreamError("RECOVERY_STEP_LIMIT")
        run_gap_recovery_once(
            store,
            trade_client=trade_client,
            cashflow_client=cashflow_client,
        )

    processed = 0
    try:
        while processed < max_events:
            event = transport.recv_event()
            result = process_stream_event(store, event)
            processed += 1
            if result["status"] == "STREAM_TERMINATED":
                break
    except Exception:
        mark_stream_disconnected(store, reason="STREAM_EXCEPTION")
        raise
    finally:
        transport.close()

    return {
        "status": "PASS_STREAM_SESSION",
        "subscription_id": subscription_id,
        "events_processed": processed,
        "recovery_steps": recovery_steps,
        "recovery_required": store.get_sync_state("stream", "recovery_required") == "1",
        **SAFETY,
    }
