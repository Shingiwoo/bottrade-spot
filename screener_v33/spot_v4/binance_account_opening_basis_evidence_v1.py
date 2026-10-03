from __future__ import annotations

"""P6/A4.1 read-only opening-basis and non-trade-flow evidence collector.

Older Spot fills are primary opening-inventory evidence. Flexible Earn
subscription/redemption rows are provenance-only because A2 combines Spot and
Flexible Earn into one economic quantity. Flexible rewards can be economic
quantity inflow evidence. This stage never computes final realized PnL.
"""

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any, Mapping, Sequence

from .binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
    evaluate_permission_payload,
)
from .binance_account_trade_fill_ledger_v1 import (
    BinanceTradeFillReadOnlyClient,
    TRADE_LIMIT,
    parse_exchange_info,
    parse_trade_rows,
)

MODEL = "SPOT_V4_BINANCE_ACCOUNT_OPENING_BASIS_EVIDENCE_V1"
SCHEMA_VERSION = "1.1.0"
PASS_STATUS = "PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE"
PASS_A40 = "PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE"
PASS_A32 = "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER"

FLEX_SUB_PATH = "/sapi/v1/simple-earn/flexible/history/subscriptionRecord"
FLEX_REDEEM_PATH = "/sapi/v1/simple-earn/flexible/history/redemptionRecord"
FLEX_REWARD_PATH = "/sapi/v1/simple-earn/flexible/history/rewardsRecord"
EARN_PAGE_SIZE = 100
MAX_EARN_PAGES_PER_ENDPOINT = 20
MAX_TRADE_REQUESTS = 120
MAX_TARGET_SYMBOLS = 60
MAX_PREFIX_PAGES_PER_SYMBOL = 10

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
    "realized_pnl_computation_enabled": False,
}


class OpeningBasisEvidenceError(RuntimeError):
    pass


def utc_iso(value: datetime | None = None) -> str:
    current = value or datetime.now(UTC)
    if current.tzinfo is None:
        current = current.replace(tzinfo=UTC)
    return current.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _decimal(value: Any, *, field: str) -> Decimal:
    try:
        out = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise OpeningBasisEvidenceError(f"INVALID_DECIMAL:{field}") from exc
    if not out.is_finite():
        raise OpeningBasisEvidenceError(f"NONFINITE_DECIMAL:{field}")
    return out


def _fmt(value: Decimal) -> str:
    if value == 0:
        return "0"
    return format(value.normalize(), "f")


def _time_ms(row: Mapping[str, Any]) -> int | None:
    for key in ("time", "createTime", "updateTime", "purchaseTime", "redeemTime"):
        if row.get(key) is None:
            continue
        try:
            return int(row[key])
        except (TypeError, ValueError):
            continue
    return None


@dataclass(slots=True)
class BinanceOpeningBasisReadOnlyClient(BinanceTradeFillReadOnlyClient):
    max_trade_requests: int = MAX_TRADE_REQUESTS
    earn_request_count: int = field(default=0, init=False)

    def deterministic_prefix_trade_rows(
        self,
        symbol: str,
        *,
        window_start_ms: int,
    ) -> tuple[list[Mapping[str, Any]], dict[str, Any]]:
        before = self.trade_request_count
        from_id = 0
        pages = 0
        all_rows: list[Mapping[str, Any]] = []
        seen_ids: set[int] = set()
        coverage_complete = False
        coverage_reason = "UNKNOWN"

        while pages < MAX_PREFIX_PAGES_PER_SYMBOL:
            rows = self._request_trade_rows(
                symbol,
                (("fromId", str(from_id)),),
            )
            pages += 1

            if not rows:
                coverage_complete = True
                coverage_reason = "FROM_ID_ZERO_EXHAUSTED"
                break

            validated: list[tuple[int, int, Mapping[str, Any]]] = []
            for row in rows:
                try:
                    trade_id = int(row.get("id"))
                    event_ms = int(row.get("time"))
                except (TypeError, ValueError) as exc:
                    raise OpeningBasisEvidenceError(
                        f"PREFIX_TRADE_ID_OR_TIME_INVALID:{symbol}"
                    ) from exc
                if trade_id < from_id:
                    raise OpeningBasisEvidenceError(
                        f"PREFIX_FROM_ID_REGRESSION:{symbol}:{trade_id}<{from_id}"
                    )
                if trade_id in seen_ids:
                    raise OpeningBasisEvidenceError(
                        f"PREFIX_DUPLICATE_TRADE_ID:{symbol}:{trade_id}"
                    )
                seen_ids.add(trade_id)
                validated.append((trade_id, event_ms, row))

            validated.sort(key=lambda item: item[0])
            all_rows.extend(item[2] for item in validated)

            if any(event_ms >= window_start_ms for _, event_ms, _ in validated):
                coverage_complete = True
                coverage_reason = "WINDOW_START_REACHED"
                break

            if len(rows) < TRADE_LIMIT:
                coverage_complete = True
                coverage_reason = "FROM_ID_ZERO_EXHAUSTED"
                break

            next_from_id = max(trade_id for trade_id, _, _ in validated) + 1
            if next_from_id <= from_id:
                raise OpeningBasisEvidenceError(
                    f"PREFIX_FROM_ID_NOT_ADVANCING:{symbol}"
                )
            from_id = next_from_id
        else:
            coverage_reason = "PER_SYMBOL_PREFIX_PAGE_BUDGET_EXCEEDED"

        return all_rows, {
            "coverage_mode": "FROM_ID_ZERO_PREFIX_TO_WINDOW_START",
            "prefix_coverage_to_window_start": coverage_complete,
            "coverage_reason": coverage_reason,
            "prefix_pages": pages,
            "prefix_rows": len(all_rows),
            "requests_used": self.trade_request_count - before,
            "first_trade_id": min(seen_ids) if seen_ids else None,
            "last_trade_id": max(seen_ids) if seen_ids else None,
        }

    def flexible_history_rows(
        self,
        path: str,
        *,
        start_ms: int,
        end_ms: int,
        reward_type: str | None = None,
    ) -> tuple[list[Mapping[str, Any]], dict[str, Any]]:
        all_rows: list[Mapping[str, Any]] = []
        reported_total: int | None = None
        page = 1
        while page <= MAX_EARN_PAGES_PER_ENDPOINT:
            params: list[tuple[str, str]] = [
                ("startTime", str(start_ms)),
                ("endTime", str(end_ms)),
                ("current", str(page)),
                ("size", str(EARN_PAGE_SIZE)),
            ]
            if reward_type:
                params.append(("type", reward_type))
            body = self._signed_get(path, tuple(params))
            self.earn_request_count += 1
            if not isinstance(body, Mapping):
                raise OpeningBasisEvidenceError(f"EARN_RESPONSE_NOT_OBJECT:{path}")
            rows = body.get("rows")
            if not isinstance(rows, list):
                raise OpeningBasisEvidenceError(f"EARN_ROWS_NOT_LIST:{path}")
            for row in rows:
                if not isinstance(row, Mapping):
                    raise OpeningBasisEvidenceError(f"EARN_ROW_NOT_OBJECT:{path}")
                all_rows.append(dict(row))
            raw_total = body.get("total")
            if raw_total is not None:
                try:
                    reported_total = int(raw_total)
                except (TypeError, ValueError):
                    pass
            if len(rows) < EARN_PAGE_SIZE:
                break
            if reported_total is not None and len(all_rows) >= reported_total:
                break
            page += 1
        else:
            raise OpeningBasisEvidenceError(f"EARN_PAGE_BUDGET_EXCEEDED:{path}")
        return all_rows, {
            "path": path,
            "rows": len(all_rows),
            "pages": page,
            "reported_total": reported_total,
        }


def _validate_inputs(
    a40_payload: Mapping[str, Any],
    a32_payload: Mapping[str, Any],
) -> tuple[int, int]:
    if a40_payload.get("status") != PASS_A40:
        raise OpeningBasisEvidenceError("A4_0_DEPENDENCY_NOT_PASS")
    if a32_payload.get("status") != PASS_A32:
        raise OpeningBasisEvidenceError("A3_2_DEPENDENCY_NOT_PASS")
    coverage = a32_payload.get("coverage")
    if not isinstance(coverage, Mapping) or coverage.get(
        "candidate_symbol_trade_history_complete"
    ) is not True:
        raise OpeningBasisEvidenceError("A3_2_CANDIDATE_COVERAGE_NOT_COMPLETE")
    window = a32_payload.get("window")
    if not isinstance(window, Mapping):
        raise OpeningBasisEvidenceError("A3_2_WINDOW_NOT_OBJECT")
    try:
        start_ms = int(window["start_ms"])
        end_ms = int(window["end_ms"])
    except (KeyError, TypeError, ValueError) as exc:
        raise OpeningBasisEvidenceError("A3_2_WINDOW_INVALID") from exc
    if end_ms <= start_ms:
        raise OpeningBasisEvidenceError("A3_2_WINDOW_ORDER_INVALID")
    return start_ms, end_ms


def _target_asset_classes(a40_payload: Mapping[str, Any]) -> dict[str, str]:
    rows = a40_payload.get("assets")
    if not isinstance(rows, list):
        raise OpeningBasisEvidenceError("A4_0_ASSETS_NOT_LIST")
    out: dict[str, str] = {}
    for row in rows:
        if not isinstance(row, Mapping):
            raise OpeningBasisEvidenceError("A4_0_ASSET_ROW_NOT_OBJECT")
        asset = str(row.get("asset") or "").strip().upper()
        classification = str(row.get("classification") or "").strip().upper()
        if not asset or not classification:
            raise OpeningBasisEvidenceError("A4_0_ASSET_ROW_INVALID")
        if classification != "SELF_CONTAINED_ZERO_OPENING":
            out[asset] = classification
    return out


def _symbols_by_base(a32_payload: Mapping[str, Any]) -> dict[str, list[str]]:
    out: dict[str, set[str]] = defaultdict(set)
    events = a32_payload.get("events")
    if not isinstance(events, list):
        raise OpeningBasisEvidenceError("A3_2_EVENTS_NOT_LIST")
    for row in events:
        if not isinstance(row, Mapping):
            raise OpeningBasisEvidenceError("A3_2_EVENT_NOT_OBJECT")
        base = str(row.get("base_asset") or "").strip().upper()
        symbol = str(row.get("symbol") or "").strip().upper()
        if base and symbol:
            out[base].add(symbol)
    return {asset: sorted(symbols) for asset, symbols in out.items()}


def _trade_derived_basis(events: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    qty = Decimal(0)
    carrying_cost = Decimal(0)
    blocker: str | None = None
    for row in sorted(events, key=lambda x: (int(x["event_time_ms"]), x["event_id"])):
        trade_qty = _decimal(row["qty"], field=f"{row['event_id']}:qty")
        quote_qty = _decimal(row["quote_qty"], field=f"{row['event_id']}:quote_qty")
        fee = _decimal(row.get("commission", 0), field=f"{row['event_id']}:fee")
        base = row["base_asset"]
        quote = row["quote_asset"]
        fee_asset = row.get("commission_asset")
        if fee and fee_asset not in (base, quote):
            blocker = "THIRD_ASSET_FEE_IN_PREWINDOW_HISTORY"
            break

        if row["side"] == "BUY":
            base_received = trade_qty - (fee if fee_asset == base else Decimal(0))
            quote_cost = quote_qty + (fee if fee_asset == quote else Decimal(0))
            if base_received <= 0:
                blocker = "NONPOSITIVE_BASE_RECEIVED"
                break
            qty += base_received
            carrying_cost += quote_cost
        elif row["side"] == "SELL":
            base_disposed = trade_qty + (fee if fee_asset == base else Decimal(0))
            if qty <= 0 or base_disposed > qty:
                blocker = "TRADE_HISTORY_ALONE_REQUIRES_PRIOR_OR_NONTRADE_INVENTORY"
                break
            avg = carrying_cost / qty
            qty -= base_disposed
            carrying_cost -= avg * base_disposed
            if qty == 0:
                carrying_cost = Decimal(0)
        else:
            blocker = "INVALID_SIDE"
            break

    return {
        "trade_derived_opening_quantity": _fmt(qty),
        "trade_derived_opening_carrying_cost_usdt": _fmt(carrying_cost),
        "trade_derived_average_cost_usdt": _fmt(carrying_cost / qty) if qty > 0 else None,
        "trade_derived_basis_status": "COMPUTED_FROM_DETERMINISTIC_PREFIX" if blocker is None else "BLOCKED",
        "trade_derived_basis_blocker": blocker,
    }


def _parse_reward_rows(
    rows: Sequence[Mapping[str, Any]],
) -> tuple[list[dict[str, Any]], int]:
    parsed: list[dict[str, Any]] = []
    unparsed = 0
    for row in rows:
        asset = str(row.get("asset") or "").strip().upper()
        raw_amount = None
        amount_key = None
        for key in ("rewards", "rewardAmount", "rewardsAmount", "amount"):
            if row.get(key) is not None:
                raw_amount = row.get(key)
                amount_key = key
                break
        if not asset or raw_amount is None:
            unparsed += 1
            continue
        try:
            amount = _decimal(raw_amount, field=f"EARN_REWARD:{asset}")
        except OpeningBasisEvidenceError:
            unparsed += 1
            continue
        if amount < 0:
            unparsed += 1
            continue
        parsed.append({
            "asset": asset,
            "amount": _fmt(amount),
            "amount_source_field": amount_key,
            "time_ms": _time_ms(row),
            "type": row.get("type"),
            "product_id": row.get("productId"),
        })
    return parsed, unparsed


def build_opening_basis_evidence(
    credentials: AccountIntelligenceCredentials,
    *,
    a40_payload: Mapping[str, Any],
    a32_payload: Mapping[str, Any],
    client: BinanceOpeningBasisReadOnlyClient | Any | None = None,
    evaluated_at: datetime | None = None,
) -> dict[str, Any]:
    start_ms, end_ms = _validate_inputs(a40_payload, a32_payload)
    target_classes = _target_asset_classes(a40_payload)
    by_base = _symbols_by_base(a32_payload)
    target_symbols = sorted({
        symbol
        for asset in target_classes
        for symbol in by_base.get(asset, [])
    })
    if len(target_symbols) > MAX_TARGET_SYMBOLS:
        raise OpeningBasisEvidenceError(
            f"TARGET_SYMBOL_BUDGET_EXCEEDED:{len(target_symbols)}>{MAX_TARGET_SYMBOLS}"
        )

    active = client or BinanceOpeningBasisReadOnlyClient(credentials)
    permission = evaluate_permission_payload(active.permission_payload())
    if not permission["accepted"]:
        return {
            "model": MODEL,
            "schema_version": SCHEMA_VERSION,
            "status": "FAIL_A4_1_A1_PERMISSION_RECHECK",
            "permission_contract": permission,
            **SAFETY,
        }

    exchange_symbols = parse_exchange_info(active.exchange_info_payload())
    older_events: list[dict[str, Any]] = []
    symbol_coverage: dict[str, dict[str, Any]] = {}
    prefix_complete_symbols = 0

    for symbol in target_symbols:
        raw, prefix_meta = active.deterministic_prefix_trade_rows(
            symbol,
            window_start_ms=start_ms,
        )
        parsed = parse_trade_rows(
            symbol,
            raw,
            exchange_symbols=exchange_symbols,
            quote_assets=("USDT",),
        )
        pre = [row for row in parsed if int(row["event_time_ms"]) < start_ms]
        complete = prefix_meta["prefix_coverage_to_window_start"] is True
        if complete:
            prefix_complete_symbols += 1
        older_events.extend(pre)
        symbol_coverage[symbol] = {
            **prefix_meta,
            "prewindow_fill_rows": len(pre),
            "oldest_prefix_time_ms": min(
                (int(x["event_time_ms"]) for x in parsed),
                default=None,
            ),
            "newest_prefix_time_ms": max(
                (int(x["event_time_ms"]) for x in parsed),
                default=None,
            ),
        }

    sub_rows, sub_meta = active.flexible_history_rows(
        FLEX_SUB_PATH, start_ms=start_ms, end_ms=end_ms
    )
    redemption_rows, redemption_meta = active.flexible_history_rows(
        FLEX_REDEEM_PATH, start_ms=start_ms, end_ms=end_ms
    )
    reward_raw, reward_meta = active.flexible_history_rows(
        FLEX_REWARD_PATH, start_ms=start_ms, end_ms=end_ms, reward_type="ALL"
    )
    reward_rows, reward_unparsed = _parse_reward_rows(reward_raw)

    older_by_asset: dict[str, list[Mapping[str, Any]]] = defaultdict(list)
    for row in older_events:
        older_by_asset[str(row["base_asset"])].append(row)

    asset_rows: list[dict[str, Any]] = []
    status_counts = Counter()
    for asset, prior_class in sorted(target_classes.items()):
        symbols = by_base.get(asset, [])
        history_complete = bool(symbols) and all(
            symbol_coverage.get(symbol, {}).get(
                "prefix_coverage_to_window_start"
            ) is True
            for symbol in symbols
        )
        pre_events = older_by_asset.get(asset, [])
        if history_complete:
            basis = _trade_derived_basis(pre_events)
        else:
            basis = {
                "trade_derived_opening_quantity": None,
                "trade_derived_opening_carrying_cost_usdt": None,
                "trade_derived_average_cost_usdt": None,
                "trade_derived_basis_status": "BLOCKED",
                "trade_derived_basis_blocker": "DETERMINISTIC_PREFIX_COVERAGE_INCOMPLETE",
            }

        reward_amount = sum(
            (
                _decimal(row["amount"], field=f"EARN_REWARD:{asset}")
                for row in reward_rows
                if row["asset"] == asset
            ),
            Decimal(0),
        )

        if not history_complete:
            evidence_status = "OLDER_TRADE_HISTORY_INCOMPLETE"
        elif basis["trade_derived_basis_status"] == "BLOCKED":
            evidence_status = "PRIOR_OR_NONTRADE_INVENTORY_STILL_REQUIRED"
        elif not pre_events:
            evidence_status = "NO_PREWINDOW_TRADE_EVIDENCE"
        else:
            evidence_status = "TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING"
        status_counts[evidence_status] += 1

        asset_rows.append({
            "asset": asset,
            "a4_0_classification": prior_class,
            "symbols": symbols,
            "prewindow_fill_count": len(pre_events),
            "older_trade_history_complete": history_complete,
            **basis,
            "in_window_flexible_reward_amount": _fmt(reward_amount),
            "evidence_status": evidence_status,
            "realized_pnl_ready": False,
            "realized_pnl": None,
        })

    return {
        "model": MODEL,
        "schema_version": SCHEMA_VERSION,
        "status": PASS_STATUS,
        "evaluated_at": utc_iso(evaluated_at),
        "window": {"start_ms": start_ms, "end_ms": end_ms},
        "target_asset_count": len(target_classes),
        "target_symbol_count": len(target_symbols),
        "older_trade_event_count": len(older_events),
        "trade_request_count": active.trade_request_count,
                "prefix_coverage_complete_symbol_count": prefix_complete_symbols,
        "prefix_coverage_incomplete_symbol_count": (
            len(target_symbols) - prefix_complete_symbols
        ),
        "symbol_coverage": symbol_coverage,
        "older_trade_events": sorted(
            older_events,
            key=lambda row: (int(row["event_time_ms"]), row["event_id"]),
        ),
        "simple_earn_evidence": {
            "economic_treatment": {
                "subscription": "PROVENANCE_ONLY_INTERNAL_BETWEEN_SPOT_AND_FLEXIBLE",
                "redemption": "PROVENANCE_ONLY_INTERNAL_BETWEEN_SPOT_AND_FLEXIBLE",
                "reward": "POTENTIAL_ECONOMIC_QUANTITY_INFLOW",
            },
            "subscription_rows": [dict(row) for row in sub_rows],
            "redemption_rows": [dict(row) for row in redemption_rows],
            "reward_rows_raw": [dict(row) for row in reward_raw],
            "reward_rows_parsed": reward_rows,
            "reward_rows_unparsed": reward_unparsed,
            "request_meta": {
                "subscription": sub_meta,
                "redemption": redemption_meta,
                "reward": reward_meta,
                "earn_request_count": active.earn_request_count,
            },
        },
        "asset_evidence": asset_rows,
        "evidence_status_counts": dict(sorted(status_counts.items())),
        "overall_completeness": "PARTIAL",
        "realized_pnl_ready": False,
        "realized_pnl_ready_asset_count": 0,
        "realized_pnl": None,
        "realized_pnl_method": "DEFERRED_UNTIL_A4_RECONCILIATION_COMPLETE",
        "next_gate": {
            "phase": "P6_A4_2_BASIS_RECONCILIATION",
            "required": True,
            "realized_pnl_claim_allowed": False,
        },
        "permission_contract": permission,
        **SAFETY,
    }
