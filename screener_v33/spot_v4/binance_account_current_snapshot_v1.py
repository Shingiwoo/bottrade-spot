from __future__ import annotations

"""P6/A2 read-only Binance Spot + Flexible Earn current NAV snapshot.

Every live snapshot re-verifies the A1 read-only permission contract before
reading balances. LD-prefixed non-tradable Spot receipt rows are never priced
heuristically; they are reconciled only when Binance Simple Earn reports the
corresponding underlying flexible position.
"""

from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
import hashlib
import hmac
from typing import Any, Mapping, Sequence
from urllib.parse import urlencode

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from .binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
    BASE_URL,
    DEFAULT_RECV_WINDOW_MS,
    PERMISSION_PATH,
    SERVER_TIME_PATH,
    TIMEOUT_SECONDS,
    evaluate_permission_payload,
)

MODEL = "SPOT_V4_BINANCE_ACCOUNT_CURRENT_SNAPSHOT_V1"
SCHEMA_VERSION = "1.1.0"
ACCOUNT_PATH = "/api/v3/account"
PRICE_PATH = "/api/v3/ticker/price"
FLEXIBLE_POSITION_PATH = "/sapi/v1/simple-earn/flexible/position"
QUOTE_ASSET = "USDT"
MAX_FLEXIBLE_POSITION_PAGES = 10
FLEXIBLE_POSITION_PAGE_SIZE = 100

SAFETY = {
    "decision_authority": "NONE",
    "execution_effect": "NONE",
    "order_create": "FORBIDDEN",
    "order_cancel": "FORBIDDEN",
    "transfer": "FORBIDDEN",
    "withdraw": "FORBIDDEN",
    "ready_mutation": False,
    "paper_mutation": False,
    "telegram_mutation": False,
    "be_mutation": False,
    "live_order_change": False,
    "history_ingestion_enabled": False,
}


class AccountSnapshotError(RuntimeError):
    pass


def utc_iso(value: datetime | None = None) -> str:
    current = value or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return current.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _decimal(value: Any, *, field: str) -> Decimal:
    try:
        result = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError) as exc:
        raise AccountSnapshotError(f"INVALID_DECIMAL:{field}") from exc
    if not result.is_finite() or result < 0:
        raise AccountSnapshotError(f"INVALID_NONNEGATIVE_DECIMAL:{field}")
    return result


def _fmt(value: Decimal) -> str:
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def parse_nonzero_balances(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    account_type = str(payload.get("accountType") or "").strip().upper()
    if account_type != "SPOT":
        raise AccountSnapshotError(f"UNEXPECTED_ACCOUNT_TYPE:{account_type or 'MISSING'}")

    balances = payload.get("balances")
    if not isinstance(balances, list):
        raise AccountSnapshotError("BALANCES_NOT_LIST")

    seen: set[str] = set()
    parsed: list[dict[str, Any]] = []
    for row in balances:
        if not isinstance(row, Mapping):
            raise AccountSnapshotError("BALANCE_ROW_NOT_OBJECT")
        asset = str(row.get("asset") or "").strip().upper()
        if not asset:
            raise AccountSnapshotError("BALANCE_ASSET_MISSING")
        if asset in seen:
            raise AccountSnapshotError(f"DUPLICATE_BALANCE_ASSET:{asset}")
        seen.add(asset)
        free = _decimal(row.get("free"), field=f"{asset}.free")
        locked = _decimal(row.get("locked"), field=f"{asset}.locked")
        total = free + locked
        if total == 0:
            continue
        parsed.append({
            "asset": asset,
            "free": _fmt(free),
            "locked": _fmt(locked),
            "total": _fmt(total),
        })
    return sorted(parsed, key=lambda item: item["asset"])


def parse_flexible_positions(payloads: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    seen_products: set[str] = set()
    for payload in payloads:
        rows = payload.get("rows")
        if not isinstance(rows, list):
            raise AccountSnapshotError("FLEXIBLE_POSITION_ROWS_NOT_LIST")
        for row in rows:
            if not isinstance(row, Mapping):
                raise AccountSnapshotError("FLEXIBLE_POSITION_ROW_NOT_OBJECT")
            asset = str(row.get("asset") or "").strip().upper()
            product_id = str(row.get("productId") or "").strip()
            if not asset or not product_id:
                raise AccountSnapshotError("FLEXIBLE_POSITION_IDENTITY_MISSING")
            if product_id in seen_products:
                raise AccountSnapshotError(f"DUPLICATE_FLEXIBLE_PRODUCT:{product_id}")
            seen_products.add(product_id)
            total = _decimal(row.get("totalAmount"), field=f"{product_id}.totalAmount")
            if total == 0:
                continue
            parsed.append({
                "asset": asset,
                "product_id": product_id,
                "total_amount": _fmt(total),
                "can_redeem": bool(row.get("canRedeem")),
                "auto_subscribe": bool(row.get("autoSubscribe")),
                "collateral_amount": (
                    _fmt(_decimal(row.get("collateralAmount"), field=f"{product_id}.collateralAmount"))
                    if row.get("collateralAmount") not in (None, "")
                    else None
                ),
            })
    return sorted(parsed, key=lambda item: (item["asset"], item["product_id"]))


def aggregate_flexible_positions(
    positions: Sequence[Mapping[str, Any]],
) -> dict[str, Decimal]:
    aggregated: dict[str, Decimal] = {}
    for row in positions:
        asset = str(row["asset"]).upper()
        amount = _decimal(row["total_amount"], field=f"{asset}.earn_total")
        aggregated[asset] = aggregated.get(asset, Decimal("0")) + amount
    return aggregated


def build_price_map(payload: Any) -> dict[str, Decimal]:
    rows = payload if isinstance(payload, list) else [payload]
    result: dict[str, Decimal] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            continue
        symbol = str(row.get("symbol") or "").strip().upper()
        if not symbol:
            continue
        price = _decimal(row.get("price"), field=f"{symbol}.price")
        if price <= 0:
            continue
        result[symbol] = price
    if not result:
        raise AccountSnapshotError("PRICE_MAP_EMPTY")
    return result


def _asset_mark_usdt(
    asset: str,
    price_map: Mapping[str, Decimal],
) -> tuple[Decimal, str] | None:
    asset = asset.upper()
    if asset == QUOTE_ASSET:
        return Decimal("1"), "USDT_PAR"
    direct = price_map.get(f"{asset}{QUOTE_ASSET}")
    if direct is not None:
        return direct, f"{asset}USDT"
    via_btc = price_map.get(f"{asset}BTC")
    btc_usdt = price_map.get("BTCUSDT")
    if via_btc is not None and btc_usdt is not None:
        return via_btc * btc_usdt, f"{asset}BTC->BTCUSDT"
    return None


def value_current_account_usdt(
    balances: Sequence[Mapping[str, Any]],
    flexible_positions: Sequence[Mapping[str, Any]],
    price_map: Mapping[str, Decimal],
) -> dict[str, Any]:
    flexible_by_asset = aggregate_flexible_positions(flexible_positions)

    spot_rows: list[dict[str, Any]] = []
    receipt_rows: list[dict[str, Any]] = []
    spot_unvalued: list[str] = []
    spot_nav = Decimal("0")
    available_cash = Decimal("0")
    locked_cash = Decimal("0")

    for row in balances:
        asset = str(row["asset"]).upper()
        free = _decimal(row["free"], field=f"{asset}.free")
        locked = _decimal(row["locked"], field=f"{asset}.locked")
        total = free + locked
        mark = _asset_mark_usdt(asset, price_map)

        # LD rows are classified as Earn receipts only when:
        # 1) they have no real Spot mark, and
        # 2) Binance Simple Earn reports the underlying asset.
        underlying = asset[2:] if asset.startswith("LD") and len(asset) > 2 else None
        if mark is None and underlying and underlying in flexible_by_asset:
            earn_total = flexible_by_asset[underlying]
            receipt_rows.append({
                **dict(row),
                "classification": "SIMPLE_EARN_FLEXIBLE_RECEIPT",
                "underlying_asset": underlying,
                "receipt_total": _fmt(total),
                "flexible_position_total": _fmt(earn_total),
                "receipt_minus_flexible_position": _fmt(total - earn_total),
                "economic_value_source": "SIMPLE_EARN_FLEXIBLE_POSITION",
                "included_in_spot_nav": False,
            })
            continue

        if mark is None:
            spot_unvalued.append(asset)
            spot_rows.append({
                **dict(row),
                "classification": "SPOT_BALANCE",
                "valuation_status": "UNVALUED",
                "valuation_path": None,
                "valuation_price_usdt": None,
                "value_usdt": None,
            })
            continue

        price, path = mark
        value = total * price
        if asset == QUOTE_ASSET:
            available_cash = free
            locked_cash = locked
        spot_nav += value
        spot_rows.append({
            **dict(row),
            "classification": "SPOT_BALANCE",
            "valuation_status": "VALUED",
            "valuation_path": path,
            "valuation_price_usdt": _fmt(price),
            "value_usdt": _fmt(value),
        })

    flexible_rows: list[dict[str, Any]] = []
    flexible_unvalued: list[str] = []
    flexible_nav = Decimal("0")
    for row in flexible_positions:
        asset = str(row["asset"]).upper()
        amount = _decimal(row["total_amount"], field=f"{asset}.earn_total")
        mark = _asset_mark_usdt(asset, price_map)
        if mark is None:
            flexible_unvalued.append(asset)
            flexible_rows.append({
                **dict(row),
                "valuation_status": "UNVALUED",
                "valuation_path": None,
                "valuation_price_usdt": None,
                "value_usdt": None,
            })
            continue
        price, path = mark
        value = amount * price
        flexible_nav += value
        flexible_rows.append({
            **dict(row),
            "valuation_status": "VALUED",
            "valuation_path": path,
            "valuation_price_usdt": _fmt(price),
            "value_usdt": _fmt(value),
        })

    account_nav = spot_nav + flexible_nav
    complete = not spot_unvalued and not flexible_unvalued

    return {
        "available_cash_usdt": _fmt(available_cash),
        "locked_usdt": _fmt(locked_cash),
        "spot_nav_usdt": _fmt(spot_nav),
        "flexible_earn_nav_usdt": _fmt(flexible_nav),
        "account_nav_usdt": _fmt(account_nav),
        "nav_usdt": _fmt(account_nav),
        "valuation_complete": complete,
        "spot": {
            "balances": spot_rows,
            "balance_count_economic": len(spot_rows),
            "unvalued_assets": sorted(set(spot_unvalued)),
        },
        "simple_earn_flexible": {
            "positions": flexible_rows,
            "position_count": len(flexible_rows),
            "unvalued_assets": sorted(set(flexible_unvalued)),
        },
        "ld_receipt_reconciliation": {
            "receipts": receipt_rows,
            "receipt_count": len(receipt_rows),
            "receipt_assets": sorted(row["asset"] for row in receipt_rows),
            "rule": "EXCLUDE_RECEIPT_FROM_SPOT_NAV_VALUE_UNDERLYING_FROM_SIMPLE_EARN",
        },
    }


@dataclass(slots=True)
class BinanceAccountReadOnlyClient:
    credentials: AccountIntelligenceCredentials
    base_url: str = BASE_URL
    recv_window_ms: int = DEFAULT_RECV_WINDOW_MS
    session: requests.Session | None = None

    def __post_init__(self) -> None:
        if self.recv_window_ms <= 0 or self.recv_window_ms > 60_000:
            raise ValueError("recv_window_ms must be 1..60000")
        self.base_url = self.base_url.rstrip("/")
        if self.session is None:
            session = requests.Session()
            retry = Retry(
                total=2,
                connect=2,
                read=2,
                status=2,
                backoff_factor=0.5,
                status_forcelist=(429, 500, 502, 503, 504),
                allowed_methods=frozenset({"GET"}),
                respect_retry_after_header=True,
                raise_on_status=False,
            )
            session.mount("https://", HTTPAdapter(max_retries=retry))
            session.headers.update({
                "User-Agent": "bottrade-spot-account-intelligence-a2/1.1",
            })
            self.session = session

    def _json(self, response: requests.Response, *, operation: str) -> Any:
        if response.status_code != 200:
            code = None
            try:
                body = response.json()
                if isinstance(body, Mapping):
                    code = body.get("code")
            except Exception:
                code = None
            suffix = f":CODE={code}" if code is not None else ""
            raise AccountSnapshotError(
                f"{operation}_HTTP_{response.status_code}{suffix}"
            )
        try:
            return response.json()
        except Exception as exc:
            raise AccountSnapshotError(f"{operation}_INVALID_JSON") from exc

    def server_time_ms(self) -> int:
        try:
            response = self.session.get(
                f"{self.base_url}{SERVER_TIME_PATH}",
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise AccountSnapshotError("SERVER_TIME_REQUEST_FAILED") from exc
        body = self._json(response, operation="SERVER_TIME")
        if not isinstance(body, Mapping):
            raise AccountSnapshotError("SERVER_TIME_NON_OBJECT")
        try:
            return int(body["serverTime"])
        except (KeyError, TypeError, ValueError) as exc:
            raise AccountSnapshotError("SERVER_TIME_VALUE_INVALID") from exc

    def _signed_get(self, path: str, extra: Sequence[tuple[str, str]] = ()) -> Any:
        timestamp_ms = self.server_time_ms()
        params = list(extra) + [
            ("recvWindow", str(self.recv_window_ms)),
            ("timestamp", str(timestamp_ms)),
        ]
        payload = urlencode(params)
        signature = hmac.new(
            self.credentials.secret_key.encode("utf-8"),
            payload.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        signed = params + [("signature", signature)]
        try:
            response = self.session.get(
                f"{self.base_url}{path}",
                params=signed,
                headers={"X-MBX-APIKEY": self.credentials.api_key},
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise AccountSnapshotError(f"REQUEST_FAILED:{path}") from exc
        return self._json(response, operation=path)

    def permission_payload(self) -> Mapping[str, Any]:
        body = self._signed_get(PERMISSION_PATH)
        if not isinstance(body, Mapping):
            raise AccountSnapshotError("PERMISSION_NON_OBJECT")
        return body

    def account_payload(self) -> Mapping[str, Any]:
        body = self._signed_get(
            ACCOUNT_PATH,
            (("omitZeroBalances", "true"),),
        )
        if not isinstance(body, Mapping):
            raise AccountSnapshotError("ACCOUNT_NON_OBJECT")
        return body

    def flexible_position_payloads(self) -> list[Mapping[str, Any]]:
        payloads: list[Mapping[str, Any]] = []
        current = 1
        while current <= MAX_FLEXIBLE_POSITION_PAGES:
            body = self._signed_get(
                FLEXIBLE_POSITION_PATH,
                (
                    ("current", str(current)),
                    ("size", str(FLEXIBLE_POSITION_PAGE_SIZE)),
                ),
            )
            if not isinstance(body, Mapping):
                raise AccountSnapshotError("FLEXIBLE_POSITION_NON_OBJECT")
            payloads.append(body)
            rows = body.get("rows")
            total = body.get("total")
            if not isinstance(rows, list):
                raise AccountSnapshotError("FLEXIBLE_POSITION_ROWS_NOT_LIST")
            try:
                total_i = int(total)
            except (TypeError, ValueError) as exc:
                raise AccountSnapshotError("FLEXIBLE_POSITION_TOTAL_INVALID") from exc
            if current * FLEXIBLE_POSITION_PAGE_SIZE >= total_i:
                return payloads
            current += 1
        raise AccountSnapshotError("FLEXIBLE_POSITION_PAGE_LIMIT_EXCEEDED")

    def all_prices_payload(self) -> Any:
        try:
            response = self.session.get(
                f"{self.base_url}{PRICE_PATH}",
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise AccountSnapshotError("PRICE_REQUEST_FAILED") from exc
        return self._json(response, operation="PRICE")


def build_current_snapshot(
    credentials: AccountIntelligenceCredentials,
    *,
    client: BinanceAccountReadOnlyClient | Any | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    active = client or BinanceAccountReadOnlyClient(credentials)
    result: dict[str, Any] = {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "evaluated_at": utc_iso(evaluated_at),
        "credential_contract": {
            "api_key_fingerprint_sha256_12": credentials.fingerprint,
            "secret_value_exposed": False,
        },
        "account_scope": "BINANCE_SPOT_PLUS_SIMPLE_EARN_FLEXIBLE",
        "quote_asset": QUOTE_ASSET,
        "balance_ingestion_enabled": True,
        **SAFETY,
    }

    permission = evaluate_permission_payload(active.permission_payload())
    result["permission_contract"] = permission
    if not permission["accepted"]:
        result["status"] = "FAIL_A2_A1_PERMISSION_RECHECK"
        result["balance_ingestion_enabled"] = False
        return result

    account = active.account_payload()
    balances = parse_nonzero_balances(account)
    flexible_payloads = active.flexible_position_payloads()
    flexible_positions = parse_flexible_positions(flexible_payloads)
    prices = build_price_map(active.all_prices_payload())
    valuation = value_current_account_usdt(
        balances,
        flexible_positions,
        prices,
    )

    result["account"] = {
        "account_type": str(account.get("accountType") or ""),
        "can_trade_account_capability": bool(account.get("canTrade")),
        "can_deposit_account_capability": bool(account.get("canDeposit")),
        "can_withdraw_account_capability": bool(account.get("canWithdraw")),
        "permissions": list(account.get("permissions") or []),
        "account_update_time_ms": account.get("updateTime"),
        "balance_count_nonzero_raw": len(balances),
        "simple_earn_flexible_position_count": len(flexible_positions),
    }
    result["valuation"] = valuation
    result["status"] = (
        "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV"
        if valuation["valuation_complete"]
        else "PARTIAL_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV"
    )
    result["history_ingestion_enabled"] = False
    return result


__all__ = [
    "MODEL",
    "SCHEMA_VERSION",
    "AccountSnapshotError",
    "BinanceAccountReadOnlyClient",
    "parse_nonzero_balances",
    "parse_flexible_positions",
    "aggregate_flexible_positions",
    "build_price_map",
    "value_current_account_usdt",
    "build_current_snapshot",
]
