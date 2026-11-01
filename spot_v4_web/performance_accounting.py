"""Read-only, coverage-aware PAPER accounting by fill-date cohort (WIB).

Consumes M22 persisted paper_position_accounting; never creates fills, leg prices,
allocations, economic closes or end-of-day PnL. No LIVE or portfolio cash balances.
"""
from collections import Counter
from datetime import datetime, timedelta
from math import isclose, isfinite
from zoneinfo import ZoneInfo

from .performance_daily import validate_wib_date, _stamp

MODEL = "SPOT_V4_WEB_PERFORMANCE_ACCOUNTING_COHORT_V1"
ACCOUNTING_MODEL = "NORMALIZED_ORIGINAL_FILLED_QUANTITY_V1"
STANDARD = "STANDARD_60_20_20_REFERENCE_V1"
FULL = "FULL_TP1_V1"
# Reporting-only forward-compatible identifiers. Current M22 emits ONLY STANDARD and FULL.
# Never infer these profiles from TP hits or mutate a producer-owned exit policy.
TP1_TP2_50_50 = "TP1_TP2_50_50_V1"
TP1_TP2_60_40 = "TP1_TP2_60_40_V1"
POLICIES = (STANDARD, FULL, TP1_TP2_50_50, TP1_TP2_60_40)
REPORT_ONLY_POLICIES = (TP1_TP2_50_50, TP1_TP2_60_40)
TWO_TARGET_FRACTIONS = {
    TP1_TP2_50_50: (0.50, 0.50),
    TP1_TP2_60_40: (0.60, 0.40),
}
WIB = ZoneInfo("Asia/Jakarta")


class AccountingQueryError(ValueError):
    pass


def _period(date, period):
    start_utc, _ = validate_wib_date(date)
    local = start_utc.astimezone(WIB)
    if period == "day":
        start = local
        end = start + timedelta(days=1)
    elif period == "week":
        start = local - timedelta(days=local.weekday())
        end = start + timedelta(days=7)
    elif period == "month":
        start = local.replace(day=1)
        end = (start.replace(year=start.year + 1, month=1) if start.month == 12
               else start.replace(month=start.month + 1))
    else:
        raise AccountingQueryError("PERIOD_MUST_BE_DAY_WEEK_MONTH")
    return start, end


def _num(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    f = float(value)
    return f if isfinite(f) else None


def _validate_ledger(row):
    ledger = row.get("paper_position_accounting")
    if not isinstance(ledger, dict):
        return None, "LEDGER_MISSING"
    if ledger.get("accounting_model") != ACCOUNTING_MODEL:
        return None, "ACCOUNTING_MODEL_UNSUPPORTED"
    policy = ledger.get("exit_policy_id")
    if policy not in POLICIES:
        return None, "EXIT_POLICY_UNSUPPORTED"
    if row.get("exit_profile") and row["exit_profile"] != policy:
        return None, "EXIT_POLICY_MISMATCH"
    fill = _num(row.get("fill_price"))
    if fill is None or fill <= 0:
        return None, "FILL_PRICE_INVALID"
    buy, sell = _num(ledger.get("market_buy_fee_rate")), _num(ledger.get("market_sell_fee_rate"))
    # Require the currently documented M22 fee model; never quietly recalculate.
    if buy is None or sell is None or not isclose(buy, 0.001, abs_tol=1e-12) or not isclose(sell, 0.001, abs_tol=1e-12):
        return None, "FEE_MODEL_MISMATCH"
    realized, remaining = _num(ledger.get("realized_fraction")), _num(ledger.get("remaining_fraction"))
    total = _num(ledger.get("realized_net_return_pct_on_initial_notional"))
    legs = ledger.get("legs")
    if (realized is None or remaining is None or total is None or
        not isinstance(legs, list) or realized < -1e-8 or remaining < -1e-8 or
        realized > 1.0 + 1e-8 or remaining > 1.0 + 1e-8 or
        not isclose(realized + remaining, 1.0, abs_tol=1e-8)):
        return None, "FRACTION_OR_TOTAL_INVALID"

    allowed = ({"TP1_FULL_EXIT", "RESIDUAL_CLOSE"} if policy == FULL
               else {"TP1", "TP2", "RESIDUAL_CLOSE"})
    expected_tp1, expected_tp2 = (
        TWO_TARGET_FRACTIONS[policy] if policy in TWO_TARGET_FRACTIONS
        else (0.60, 0.20) if policy == STANDARD else (1.0, 0.0)
    )
    seen = set()
    leg_fraction = 0.0
    leg_contribution = 0.0
    leg_rows = []
    for leg in legs:
        if not isinstance(leg, dict):
            return None, "LEG_INVALID"
        role = leg.get("role")
        if role not in allowed or role in seen:
            return None, "LEG_ROLE_OR_DUPLICATE_INVALID"
        seen.add(role)
        fraction, price, net, contribution = (
            _num(leg.get("fraction_of_original")), _num(leg.get("exit_price")),
            _num(leg.get("net_return_pct")), _num(leg.get("contribution_pct_on_initial_notional"))
        )
        if (fraction is None or price is None or net is None or contribution is None or
            fraction <= 0 or price <= 0 or fraction > 1 + 1e-8):
            return None, "LEG_VALUES_INVALID"
        expected = ((price / fill) * (1 - sell) - 1 - buy) * 100
        if not isclose(expected, net, abs_tol=1e-5) or not isclose(fraction * net, contribution, abs_tol=1e-5):
            return None, "LEG_FEE_OR_CONTRIBUTION_MISMATCH"
        if role == "TP1" and not isclose(fraction, expected_tp1, abs_tol=1e-8):
            return None, "TP1_ALLOCATION_INVALID"
        if role == "TP2" and (not isclose(fraction, expected_tp2, abs_tol=1e-8) or "TP1" not in seen):
            return None, "TP2_ALLOCATION_OR_CAUSAL_ORDER_INVALID"
        if role == "TP1_FULL_EXIT" and not isclose(fraction, 1.0, abs_tol=1e-8):
            return None, "FULL_TP1_ALLOCATION_INVALID"
        leg_fraction += fraction
        leg_contribution += contribution
        role_report = "RUNNER_EXIT" if role == "RESIDUAL_CLOSE" and row.get("economic_position_state") == "CLOSED_RUNNER" else role
        leg_rows.append({
            "role": role_report, "producer_role": role,
            "fraction_of_original": fraction, "exit_price": price,
            "net_return_pct": net, "contribution_pct_on_initial_notional": contribution,
            "exit_reason": leg.get("reason"),
            "exit_time": None,  # Source M22 leg contains no individual execution timestamp.
        })
    if not isclose(realized, leg_fraction, abs_tol=1e-7) or not isclose(total, leg_contribution, abs_tol=1e-5):
        return None, "LEDGER_SUM_MISMATCH"
    if policy == FULL and "TP1_FULL_EXIT" in seen and len(legs) != 1:
        return None, "FULL_TP1_EXTRA_EXIT_INVALID"
    # For 50/50 and 60/40 both TP legs consume the entire original position.
    # A residual close is permitted only BEFORE TP2 (early invalidation),
    # and no synthetic Runner can be inferred from the allocation label.
    if policy in TWO_TARGET_FRACTIONS:
        if "TP2" in seen and ("RESIDUAL_CLOSE" in seen or not isclose(realized, 1.0, abs_tol=1e-8)):
            return None, "TWO_TARGET_POST_TP2_RESIDUAL_INVALID"
        if "TP1" in seen and "TP2" not in seen and "RESIDUAL_CLOSE" in seen:
            residual = next(leg for leg in leg_rows if leg["producer_role"] == "RESIDUAL_CLOSE")
            if not isclose(residual["fraction_of_original"], 1.0 - expected_tp1, abs_tol=1e-8):
                return None, "TWO_TARGET_RESIDUAL_ALLOCATION_INVALID"
    closed = row.get("economic_terminal") is True or str(row.get("economic_position_state") or "").startswith("CLOSED_")
    if closed and not isclose(realized, 1.0, abs_tol=1e-8):
        return None, "CLOSED_BUT_UNREALIZED"
    if not closed and isclose(realized, 1.0, abs_tol=1e-8):
        return None, "OPEN_BUT_FULLY_REALIZED"
    return {
        "policy": policy, "closed": closed,
        "realized_fraction": realized, "remaining_fraction": remaining,
        "realized_net_pct": total, "legs": leg_rows,
    }, None


def _safe_pct(numerator, denominator):
    return round(100 * numerator / denominator, 4) if denominator else None


def _aggregate(records, filled):
    errors = Counter()
    valid, closed = [], []
    by_policy = {policy: {"valid_ledger": 0, "closed": 0, "wins": 0, "losses": 0, "flats": 0,
                          "average_closed_net_return_pct": None} for policy in POLICIES}
    leg_counts = Counter()
    leg_contributions = Counter()
    included = []
    for row in records:
        result, error = _validate_ledger(row)
        if error:
            errors[error] += 1
            continue
        valid.append((row, result))
        stats = by_policy[result["policy"]]
        stats["valid_ledger"] += 1
        for leg in result["legs"]:
            leg_counts[leg["role"]] += 1
            leg_contributions[leg["role"]] += leg["contribution_pct_on_initial_notional"]
        if result["closed"]:
            closed.append(result["realized_net_pct"])
            stats["closed"] += 1
            stats["wins" if result["realized_net_pct"] > 1e-9 else "losses" if result["realized_net_pct"] < -1e-9 else "flats"] += 1
        included.append({
            "signal_id": row.get("signal_id"),
            "symbol": row.get("symbol"),
            "lane": row.get("lane"),
            "fill_at": row.get("fill_at"),
            "exit_policy_id": result["policy"],
            "economic_position_state_current": row.get("economic_position_state"),
            "closed_as_of_snapshot": result["closed"],
            "realized_fraction": result["realized_fraction"],
            "remaining_fraction": result["remaining_fraction"],
            "realized_net_return_pct_on_initial_notional": result["realized_net_pct"],
            "legs": result["legs"],
        })
    wins = [n for n in closed if n > 1e-9]
    losses = [n for n in closed if n < -1e-9]
    flats = len(closed) - len(wins) - len(losses)
    for policy, stats in by_policy.items():
        vals = [result["realized_net_pct"] for _, result in valid if result["policy"] == policy and result["closed"]]
        stats["average_closed_net_return_pct"] = round(sum(vals)/len(vals), 6) if vals else None
    return {
        "filled_count": filled,
        "ledger_valid_count": len(valid),
        "ledger_missing_count": errors["LEDGER_MISSING"],
        "ledger_invalid_count": sum(v for k, v in errors.items() if k != "LEDGER_MISSING"),
        "ledger_coverage_pct": _safe_pct(len(valid), filled),
        "fully_closed_with_valid_ledger": len(closed),
        "partially_open_with_valid_ledger": len(valid) - len(closed),
        "closed_wins": len(wins),
        "closed_losses": len(losses),
        "closed_flat": flats,
        "closed_win_rate_pct": _safe_pct(len(wins), len(closed)),
        "closed_loss_rate_pct": _safe_pct(len(losses), len(closed)),
        "average_closed_net_return_pct": round(sum(closed) / len(closed), 6) if closed else None,
        "profit_factor_equal_notional_closed": (
            round(sum(wins) / abs(sum(losses)), 6) if losses else None
        ),
        "profit_factor_status": "AVAILABLE" if losses else "NO_NEGATIVE_CLOSED_RETURN",
        "whole_cohort_net_return_pct": None,
        "whole_cohort_net_status": "NOT_ESTIMABLE_WITH_INCOMPLETE_LEDGER" if len(valid) != filled else "PORTFOLIO_CAPITAL_NOT_AVAILABLE",
        "accounting_coverage_status": "COMPLETE" if filled and len(valid) == filled else "PARTIAL" if filled else "NO_FILLED_POSITIONS",
        "by_exit_policy": by_policy,
        "by_leg_role": {
            k: {"count": leg_counts[k], "total_contribution_pct_points_equal_notional": round(leg_contributions[k], 8)}
            for k in ("TP1", "TP2", "RUNNER_EXIT", "RESIDUAL_CLOSE", "TP1_FULL_EXIT")
        },
        "excluded_reason_counts": dict(sorted(errors.items())),
        "positions": included,
    }


def build_accounting_report(source, date_wib, *, period="day", lane="all", page=1, page_size=25):
    start, end = _period(date_wib, period)
    if lane not in {"all", "FAST", "MEDIUM", "SWING"}:
        raise AccountingQueryError("INVALID_LANE")
    if not isinstance(source, dict) or not isinstance(source.get("signal_history"), list):
        raise TypeError("CANONICAL_SIGNAL_HISTORY_MISSING")
    rows = source["signal_history"]
    filled = []
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("CANONICAL_SIGNAL_ROW_INVALID")
        stamp = _stamp(row.get("fill_at"))
        if stamp is None or not start <= stamp.astimezone(WIB) < end:
            continue
        if lane != "all" and row.get("lane") != lane:
            continue
        filled.append(row)
    report = _aggregate(filled, len(filled))
    positions = sorted(report.pop("positions"), key=lambda x: (str(x["fill_at"]), str(x["signal_id"])), reverse=True)
    size = max(10, min(100, int(page_size)))
    pages = max(1, (len(positions) + size - 1) // size)
    current = max(1, min(int(page), pages))
    offset = (current - 1) * size
    ui = dict(source.get("ui") or {})
    ui.update({"decision_authority": "NONE", "execution_effect": "NONE",
               "presentation_only": True, "market_fetch": False,
               "realized_exchange_pnl_available": False})
    return {
        "model": MODEL, "schema_version": "1.0.0",
        "period": {
            "type": period, "requested_date_wib": date_wib, "lane": lane,
            "timezone": "Asia/Jakarta",
            "start_wib": start.isoformat(), "end_wib_exclusive": end.isoformat(),
            "cohort_timestamp": "fill_at", "valuation": "LATEST_SOURCE_SNAPSHOT",
            "not_an_exit_date_cashflow_report": True,
        },
        "summary": report,
        "rows": positions[offset:offset+size],
        "pagination": {"page": current, "page_size": size, "total": len(positions), "pages": pages},
        "data_quality": {
            "accounting_ledger_owner": "M22_PAPER_PERSISTED",
            "missing_legacy_ledgers_are_not_reconstructed": True,
            "legs_do_not_have_event_timestamps": True,
            "fee_model": "M22_BUY_SELL_0_10_PERCENT_EACH",
            "normalized_original_quantity": 1.0,
            "current_m22_supported_policies": [STANDARD, FULL],
            "reporting_only_future_policies": list(REPORT_ONLY_POLICIES),
            "reporting_policy_not_trading_authority": True,
            "result_scope": "PAPER_EQUAL_ORIGINAL_NOTIONAL_CLOSED_COVERED_POSITIONS_AS_OF_SNAPSHOT",
            "not_realized_exchange_pnl": True,
            "not_actual_portfolio_return": True,
            "source_evaluated_at": ui.get("source_evaluated_at"),
        },
        "ui": ui,
    }
