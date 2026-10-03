from decimal import Decimal

from screener_v33.spot_v4.binance_account_accounting_reconciliation_gate_v1 import (
    AccountingReconciliationError,
    build_accounting_reconciliation_gate,
    extract_cashflow_scope_deltas,
    extract_current_economic_quantities,
    extract_trade_base_deltas,
    validate_temporal_alignment,
)


START=1_000_000
END=2_000_000


def a2():
    return {
        "status": "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV",
        "evaluated_at": "1970-01-01T00:33:20Z",
        "valuation": {
            "spot": {
                "balances": [
                    {"asset": "AAA", "total": "9.999"},
                    {"asset": "BBB", "total": "0"},
                    {"asset": "CCC", "total": "0"},
                ]
            },
            "simple_earn_flexible": {
                "positions": [{"asset": "DDD", "total_amount": "2"}]
            },
        },
    }


def a31():
    return {
        "status": "PASS_A3_1_CASHFLOW_LEDGER",
        "window": {"start_ms": START-100, "end_ms": END+100},
        "events": [
            {
                "event_type": "INTERNAL_TRANSFER",
                "asset": "BBB",
                "amount": "1",
                "spot_direction": "IN",
                "fee_amount": "0",
                "fee_asset": None,
                "event_time_ms": 1_500_000,
            },
            {
                "event_type": "INTERNAL_TRANSFER",
                "asset": "BBB",
                "amount": "99",
                "spot_direction": "IN",
                "fee_amount": "0",
                "fee_asset": None,
                "event_time_ms": 900_000,
            },
        ],
    }


def fill(event_id, symbol, base, side, qty, commission="0", commission_asset="USDT"):
    return {
        "event_id": event_id,
        "symbol": symbol,
        "base_asset": base,
        "quote_asset": "USDT",
        "side": side,
        "qty": qty,
        "commission": commission,
        "commission_asset": commission_asset,
    }


def a32():
    return {
        "status": "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER",
        "window": {"start_ms": START, "end_ms": END},
        "coverage": {
            "candidate_symbol_trade_history_complete": True,
            "account_wide_trade_history_complete": False,
        },
        "events": [
            fill("SPOT_TRADE:AAAUSDT:1", "AAAUSDT", "AAA", "BUY", "10", "0.001", "AAA"),
            fill("SPOT_TRADE:BBBUSDT:2", "BBBUSDT", "BBB", "SELL", "4", "0.01", "USDT"),
            fill("SPOT_TRADE:CCCUSDT:3", "CCCUSDT", "CCC", "BUY", "5", "0.01", "USDT"),
        ],
    }


def test_temporal_alignment_passes_exact_end():
    out=validate_temporal_alignment(a2(),a31(),a32())
    assert out["status"]=="PASS_TEMPORAL_ALIGNMENT"
    assert out["a2_minus_a3_2_end_ms"]==0


def test_temporal_alignment_rejects_stale_a2():
    p=a2(); p["evaluated_at"]="1970-01-01T00:00:00Z"
    try:
        validate_temporal_alignment(p,a31(),a32(),max_alignment_ms=1000)
    except AccountingReconciliationError as exc:
        assert "TEMPORAL_ALIGNMENT_A2_A3_2_EXCEEDED" in str(exc)
    else:
        raise AssertionError("stale A2 must fail")


def test_temporal_alignment_rejects_a31_window_gap():
    p=a31(); p["window"]["end_ms"]=END-1
    try:
        validate_temporal_alignment(a2(),p,a32())
    except AccountingReconciliationError as exc:
        assert str(exc)=="A3_1_WINDOW_DOES_NOT_COVER_A3_2_WINDOW"
    else:
        raise AssertionError("cashflow window gap must fail")


def test_current_economic_quantity_aggregates_spot_and_flexible():
    out=extract_current_economic_quantities(a2())
    assert out["AAA"]==Decimal("9.999")
    assert out["DDD"]==Decimal("2")


def test_cashflow_scope_delta_filters_to_a3_2_window():
    out,meta=extract_cashflow_scope_deltas(a31(),start_ms=START,end_ms=END)
    assert out["BBB"]==Decimal("1")
    assert meta["INTERNAL_TRANSFER_IN"]==1
    assert meta["OUTSIDE_A3_2_WINDOW_IGNORED"]==1


def test_trade_delta_accounts_for_base_fee():
    out,meta=extract_trade_base_deltas(a32())
    assert out["AAA"]==Decimal("9.999")
    assert out["BBB"]==Decimal("-4")
    assert out["CCC"]==Decimal("5")
    assert meta["base_fee_fill_count"]==1
    assert meta["quote_fee_fill_count"]==2


def test_gate_classifies_zero_positive_negative_residuals():
    out=build_accounting_reconciliation_gate(a2_payload=a2(),a31_payload=a31(),a32_payload=a32())
    rows={r["asset"]:r for r in out["assets"]}
    assert out["schema_version"]=="1.1.0"
    assert rows["AAA"]["classification"]=="SELF_CONTAINED_ZERO_OPENING"
    assert rows["BBB"]["classification"]=="OPENING_QUANTITY_PRESENT_COST_UNKNOWN"
    assert rows["CCC"]["classification"]=="UNRECONCILED_NEGATIVE_OPENING_RESIDUAL"
    assert out["temporal_alignment"]["status"]=="PASS_TEMPORAL_ALIGNMENT"
    assert out["realized_pnl_ready"] is False


def test_gate_never_marks_asset_ready_without_nontrade_coverage():
    out=build_accounting_reconciliation_gate(a2_payload=a2(),a31_payload=a31(),a32_payload=a32())
    assert all(r["realized_pnl_ready"] is False for r in out["assets"])
    assert out["realized_pnl"] is None


def test_third_asset_fee_is_explicit_blocker():
    p=a32(); p["events"][0]["commission_asset"]="BNB"
    out=build_accounting_reconciliation_gate(a2_payload=a2(),a31_payload=a31(),a32_payload=p)
    assert out["aggregate"]["third_fee_fill_count"]==1


def test_incomplete_a3_2_coverage_fails_closed():
    p=a32(); p["coverage"]["candidate_symbol_trade_history_complete"]=False
    try:
        build_accounting_reconciliation_gate(a2_payload=a2(),a31_payload=a31(),a32_payload=p)
    except AccountingReconciliationError as exc:
        assert str(exc)=="A3_2_CANDIDATE_COVERAGE_NOT_COMPLETE"
    else:
        raise AssertionError("incomplete A3.2 coverage must fail")


def test_duplicate_fill_identity_fails_closed():
    p=a32(); p["events"].append(dict(p["events"][0]))
    try:
        extract_trade_base_deltas(p)
    except AccountingReconciliationError as exc:
        assert "A3_2_DUPLICATE_EVENT_ID" in str(exc)
    else:
        raise AssertionError("duplicate fill identity must fail")


def test_invalid_tolerance_fails_closed():
    try:
        build_accounting_reconciliation_gate(
            a2_payload=a2(),a31_payload=a31(),a32_payload=a32(),
            quantity_tolerance=Decimal("0"),
        )
    except AccountingReconciliationError as exc:
        assert str(exc)=="INVALID_QUANTITY_TOLERANCE"
    else:
        raise AssertionError("invalid tolerance must fail")
