from __future__ import annotations

"""P6/A3.1 read-only Binance cash-flow ledger.

Scope:
- external deposits
- external withdrawals
- Spot-adjacent universal/internal transfers

No trade/fill ingestion is performed in A3.1. Every live run re-checks A1
strict read-only permissions before reading account history.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence
from zoneinfo import ZoneInfo

from .binance_account_current_snapshot_v1 import (
    AccountSnapshotError,
    BinanceAccountReadOnlyClient,
)
from .binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
    evaluate_permission_payload,
)

MODEL = "SPOT_V4_BINANCE_ACCOUNT_CASHFLOW_LEDGER_V1"
SCHEMA_VERSION = "1.0.0"
WIB = ZoneInfo("Asia/Jakarta")

DEPOSIT_PATH = "/sapi/v1/capital/deposit/hisrec"
WITHDRAW_PATH = "/sapi/v1/capital/withdraw/history"
TRANSFER_PATH = "/sapi/v1/asset/transfer"

MAX_WINDOW_MS = 90 * 24 * 60 * 60 * 1000
DEPOSIT_WITHDRAW_PAGE_SIZE = 1000
TRANSFER_PAGE_SIZE = 100
MAX_PAGES = 50

# Current Binance universal-transfer types that cross the Spot ("MAIN") wallet
# boundary. Non-Spot-only transfer types are intentionally excluded in A3.1.
SPOT_TRANSFER_TYPES = (
    "MAIN_UMFUTURE",
    "MAIN_CMFUTURE",
    "MAIN_MARGIN",
    "UMFUTURE_MAIN",
    "CMFUTURE_MAIN",
    "MARGIN_MAIN",
    "MAIN_FUNDING",
    "FUNDING_MAIN",
    "MAIN_OPTION",
    "OPTION_MAIN",
    "MAIN_PORTFOLIO_MARGIN",
    "PORTFOLIO_MARGIN_MAIN",
)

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
    "trade_history_ingestion_enabled": False,
}


class CashflowLedgerError(RuntimeError):
    pass


def _decimal(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise CashflowLedgerError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite() or out < 0:
        raise CashflowLedgerError(f"INVALID_NONNEGATIVE_DECIMAL:{field}")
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
        raise CashflowLedgerError(f"INVALID_TIMESTAMP:{field}") from exc
    if ms < 0:
        raise CashflowLedgerError(f"INVALID_TIMESTAMP:{field}")
    return {
        "event_time_ms": ms,
        "event_time_utc": _utc_iso_from_ms(ms),
        "event_time_wib": _wib_iso_from_ms(ms),
        "event_date_wib": _wib_iso_from_ms(ms)[:10],
        "time_basis": "BINANCE_EPOCH_MS",
    }


def _validate_window(start_ms: int, end_ms: int) -> None:
    if start_ms < 0 or end_ms < 0 or end_ms < start_ms:
        raise CashflowLedgerError("INVALID_TIME_WINDOW")
    if end_ms - start_ms >= MAX_WINDOW_MS:
        raise CashflowLedgerError("WINDOW_MUST_BE_LT_90_DAYS")


def parse_deposits(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        source_id = str(row.get("id") or "").strip()
        asset = str(row.get("coin") or "").strip().upper()
        if not source_id or not asset:
            raise CashflowLedgerError("DEPOSIT_IDENTITY_MISSING")
        amount = _decimal(row.get("amount"), field=f"deposit:{source_id}:amount")
        status = int(row.get("status"))
        time_fields = _event_time_fields(row.get("insertTime"), field=f"deposit:{source_id}:insertTime")
        out.append({
            "event_id": f"DEPOSIT:{source_id}",
            "event_type": "DEPOSIT",
            "flow_scope": "EXTERNAL",
            "spot_direction": "IN",
            "effective_for_external_flow": status == 1,
            "asset": asset,
            "amount": _fmt(amount),
            "fee_asset": None,
            "fee_amount": "0",
            "status": status,
            "network": row.get("network"),
            "wallet_type": row.get("walletType"),
            "source_id": source_id,
            "source_complete_time": row.get("completeTime"),
            **time_fields,
        })
    return out


def parse_withdrawals(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        source_id = str(row.get("id") or "").strip()
        asset = str(row.get("coin") or "").strip().upper()
        if not source_id or not asset:
            raise CashflowLedgerError("WITHDRAW_IDENTITY_MISSING")
        amount = _decimal(row.get("amount"), field=f"withdraw:{source_id}:amount")
        fee = _decimal(row.get("transactionFee", 0), field=f"withdraw:{source_id}:fee")
        status = int(row.get("status"))
        out.append({
            "event_id": f"WITHDRAWAL:{source_id}",
            "event_type": "WITHDRAWAL",
            "flow_scope": "EXTERNAL",
            "spot_direction": "OUT",
            "effective_for_external_flow": status == 6,
            "asset": asset,
            "amount": _fmt(amount),
            "fee_asset": asset,
            "fee_amount": _fmt(fee),
            "status": status,
            "network": row.get("network"),
            "wallet_type": row.get("walletType"),
            "transfer_type": row.get("transferType"),
            "source_id": source_id,
            "source_apply_time": row.get("applyTime"),
            "source_complete_time": row.get("completeTime"),
            "event_time_ms": None,
            "event_time_utc": None,
            "event_time_wib": None,
            "event_date_wib": None,
            "time_basis": "BINANCE_STRING_TIME_TZ_UNSPECIFIED",
        })
    return out


def parse_transfers(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    out = []
    for row in rows:
        tran_id = str(row.get("tranId") or "").strip()
        transfer_type = str(row.get("type") or "").strip().upper()
        asset = str(row.get("asset") or "").strip().upper()
        if not tran_id or not transfer_type or not asset:
            raise CashflowLedgerError("TRANSFER_IDENTITY_MISSING")
        if transfer_type not in SPOT_TRANSFER_TYPES:
            raise CashflowLedgerError(f"UNEXPECTED_TRANSFER_TYPE:{transfer_type}")
        amount = _decimal(row.get("amount"), field=f"transfer:{tran_id}:amount")
        status = str(row.get("status") or "").strip().upper()
        if transfer_type.startswith("MAIN_"):
            direction = "OUT"
        elif transfer_type.endswith("_MAIN"):
            direction = "IN"
        else:
            raise CashflowLedgerError(f"TRANSFER_NOT_SPOT_ADJACENT:{transfer_type}")
        time_fields = _event_time_fields(row.get("timestamp"), field=f"transfer:{tran_id}:timestamp")
        out.append({
            "event_id": f"INTERNAL_TRANSFER:{tran_id}:{transfer_type}",
            "event_type": "INTERNAL_TRANSFER",
            "flow_scope": "INTERNAL",
            "spot_direction": direction,
            "effective_for_external_flow": False,
            "asset": asset,
            "amount": _fmt(amount),
            "fee_asset": None,
            "fee_amount": "0",
            "status": status,
            "transfer_type": transfer_type,
            "source_id": tran_id,
            **time_fields,
        })
    return out


def dedupe_events(events: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    for row in events:
        event_id = str(row.get("event_id") or "")
        if not event_id:
            raise CashflowLedgerError("EVENT_ID_MISSING")
        normalized = dict(row)
        prior = by_id.get(event_id)
        if prior is None:
            by_id[event_id] = normalized
            continue
        if prior != normalized:
            raise CashflowLedgerError(f"EVENT_ID_CONFLICT:{event_id}")
    return sorted(
        by_id.values(),
        key=lambda item: (
            item.get("event_time_ms") is None,
            item.get("event_time_ms") or 0,
            item["event_id"],
        ),
    )


def merge_ledgers(
    existing_events: Sequence[Mapping[str, Any]],
    new_events: Sequence[Mapping[str, Any]],
) -> list[dict[str, Any]]:
    return dedupe_events([*existing_events, *new_events])


@dataclass(slots=True)
class BinanceCashflowReadOnlyClient(BinanceAccountReadOnlyClient):
    def _paged_rows(
        self,
        path: str,
        *,
        start_ms: int,
        end_ms: int,
        page_size: int,
    ) -> list[Mapping[str, Any]]:
        rows: list[Mapping[str, Any]] = []
        offset = 0
        for _ in range(MAX_PAGES):
            body = self._signed_get(
                path,
                (
                    ("startTime", str(start_ms)),
                    ("endTime", str(end_ms)),
                    ("offset", str(offset)),
                    ("limit", str(page_size)),
                ),
            )
            if not isinstance(body, list):
                raise CashflowLedgerError(f"EXPECTED_LIST:{path}")
            rows.extend(body)
            if len(body) < page_size:
                return rows
            offset += page_size
        raise CashflowLedgerError(f"PAGE_LIMIT_EXCEEDED:{path}")

    def deposit_rows(self, start_ms: int, end_ms: int) -> list[Mapping[str, Any]]:
        return self._paged_rows(
            DEPOSIT_PATH,
            start_ms=start_ms,
            end_ms=end_ms,
            page_size=DEPOSIT_WITHDRAW_PAGE_SIZE,
        )

    def withdrawal_rows(self, start_ms: int, end_ms: int) -> list[Mapping[str, Any]]:
        return self._paged_rows(
            WITHDRAW_PATH,
            start_ms=start_ms,
            end_ms=end_ms,
            page_size=DEPOSIT_WITHDRAW_PAGE_SIZE,
        )

    def transfer_rows(
        self,
        transfer_type: str,
        start_ms: int,
        end_ms: int,
    ) -> list[Mapping[str, Any]]:
        rows: list[Mapping[str, Any]] = []
        current = 1
        for _ in range(MAX_PAGES):
            body = self._signed_get(
                TRANSFER_PATH,
                (
                    ("type", transfer_type),
                    ("startTime", str(start_ms)),
                    ("endTime", str(end_ms)),
                    ("current", str(current)),
                    ("size", str(TRANSFER_PAGE_SIZE)),
                ),
            )
            if not isinstance(body, Mapping):
                raise CashflowLedgerError("TRANSFER_RESPONSE_NOT_OBJECT")
            page_rows = body.get("rows")
            try:
                total = int(body.get("total"))
            except (TypeError, ValueError) as exc:
                raise CashflowLedgerError("TRANSFER_TOTAL_INVALID") from exc
            if page_rows is None and total == 0:
                page_rows = []
            elif not isinstance(page_rows, list):
                raise CashflowLedgerError("TRANSFER_ROWS_NOT_LIST")
            rows.extend(page_rows)
            if current * TRANSFER_PAGE_SIZE >= total:
                return rows
            current += 1
        raise CashflowLedgerError(f"TRANSFER_PAGE_LIMIT_EXCEEDED:{transfer_type}")


def build_cashflow_ledger(
    credentials: AccountIntelligenceCredentials,
    *,
    start_ms: int,
    end_ms: int,
    client: BinanceCashflowReadOnlyClient | Any | None = None,
    existing_events: Sequence[Mapping[str, Any]] = (),
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    _validate_window(start_ms, end_ms)
    active = client or BinanceCashflowReadOnlyClient(credentials)

    permission = evaluate_permission_payload(active.permission_payload())
    if not permission["accepted"]:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "FAIL_A3_1_A1_PERMISSION_RECHECK",
            "permission_contract": permission,
            "history_ingestion_enabled": False,
            **SAFETY,
        }

    deposit_rows = active.deposit_rows(start_ms, end_ms)
    withdrawal_rows = active.withdrawal_rows(start_ms, end_ms)

    transfer_rows: list[Mapping[str, Any]] = []
    transfer_counts: dict[str, int] = {}
    for transfer_type in SPOT_TRANSFER_TYPES:
        rows = active.transfer_rows(transfer_type, start_ms, end_ms)
        transfer_counts[transfer_type] = len(rows)
        transfer_rows.extend(rows)

    new_events = [
        *parse_deposits(deposit_rows),
        *parse_withdrawals(withdrawal_rows),
        *parse_transfers(transfer_rows),
    ]
    merged = merge_ledgers(existing_events, new_events)

    evaluated = evaluated_at or datetime.now(UTC)
    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": "PASS_A3_1_CASHFLOW_LEDGER",
        "evaluated_at": evaluated.astimezone(UTC).isoformat().replace("+00:00", "Z"),
        "window": {
            "start_ms": start_ms,
            "end_ms": end_ms,
            "start_utc": _utc_iso_from_ms(start_ms),
            "end_utc": _utc_iso_from_ms(end_ms),
            "max_window_lt_days": 90,
        },
        "permission_contract": permission,
        "coverage": {
            "deposits": "ACCOUNT_WIDE",
            "withdrawals": "ACCOUNT_WIDE",
            "internal_transfers": "SPOT_ADJACENT_UNIVERSAL_TRANSFER_TYPES",
            "trade_fills": "NOT_INCLUDED_A3_1",
            "withdraw_time_wib": "PENDING_SOURCE_TIMEZONE_VERIFICATION",
        },
        "source_counts": {
            "deposits": len(deposit_rows),
            "withdrawals": len(withdrawal_rows),
            "transfers": len(transfer_rows),
            "transfers_by_type": transfer_counts,
        },
        "event_count": len(merged),
        "events": merged,
        "history_ingestion_enabled": True,
        **SAFETY,
    }


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "SPOT_TRANSFER_TYPES",
    "CashflowLedgerError",
    "BinanceCashflowReadOnlyClient",
    "parse_deposits",
    "parse_withdrawals",
    "parse_transfers",
    "dedupe_events",
    "merge_ledgers",
    "build_cashflow_ledger",
]
