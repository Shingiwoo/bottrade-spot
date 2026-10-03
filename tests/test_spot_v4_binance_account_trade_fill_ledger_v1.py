from datetime import UTC, datetime

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import AccountIntelligenceCredentials
from screener_v33.spot_v4.binance_account_trade_fill_ledger_v1 import (
    DAY_MS,
    BinanceTradeFillReadOnlyClient,
    TradeFillLedgerError,
    build_trade_fill_ledger,
    dedupe_trade_events,
    discover_candidate_symbols,
    extract_a2_seed_context,
    extract_a31_seed_assets,
    parse_daily_snapshot_assets,
    parse_exchange_info,
    parse_open_order_symbols,
    parse_trade_rows,
)


def safe_permission():
    return {
        "ipRestrict": True,
        "enableReading": True,
        "enableWithdrawals": False,
        "enableInternalTransfer": False,
        "enableMargin": False,
        "enableFutures": False,
        "permitsUniversalTransfer": False,
        "enableVanillaOptions": False,
        "enableFixApiTrade": False,
        "enableFixReadOnly": False,
        "enableSpotAndMarginTrading": False,
        "enablePortfolioMarginTrading": False,
    }


def a2_payload():
    return {
        "status": "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV",
        "valuation": {
            "spot": {"balances": [
                {"asset": "AAA", "valuation_path": "AAAUSDT"},
                {"asset": "USDT", "valuation_path": "USDT_PAR"},
            ]},
            "simple_earn_flexible": {"positions": [
                {"asset": "BBB", "valuation_path": "BBBBTC->BTCUSDT"},
            ]},
        },
    }


def a31_payload():
    return {
        "status": "PASS_A3_1_CASHFLOW_LEDGER",
        "events": [{"asset": "CCC"}, {"asset": "USDT"}],
    }


def exchange_payload():
    return {"symbols": [
        {"symbol": "AAAUSDT", "baseAsset": "AAA", "quoteAsset": "USDT", "status": "TRADING", "isSpotTradingAllowed": True},
        {"symbol": "BBBUSDT", "baseAsset": "BBB", "quoteAsset": "USDT", "status": "TRADING", "isSpotTradingAllowed": True},
        {"symbol": "CCCUSDT", "baseAsset": "CCC", "quoteAsset": "USDT", "status": "TRADING", "isSpotTradingAllowed": True},
        {"symbol": "DDDUSDT", "baseAsset": "DDD", "quoteAsset": "USDT", "status": "TRADING", "isSpotTradingAllowed": True},
        {"symbol": "OLDUSDT", "baseAsset": "OLD", "quoteAsset": "USDT", "status": "BREAK", "isSpotTradingAllowed": False},
    ]}


def trade_row(symbol="AAAUSDT", trade_id=11, time_ms=1704240000000, buyer=True):
    return {
        "symbol": symbol,
        "id": trade_id,
        "orderId": 99,
        "orderListId": -1,
        "price": "2.5",
        "qty": "4",
        "quoteQty": "10",
        "commission": "0.01",
        "commissionAsset": "BNB",
        "time": time_ms,
        "isBuyer": buyer,
        "isMaker": False,
        "isBestMatch": True,
    }


def test_dependency_seed_extraction():
    a2 = extract_a2_seed_context(a2_payload())
    assert a2["assets"] == ["AAA", "BBB", "USDT"]
    assert a2["symbols"] == ["AAAUSDT", "BBBBTC"]
    assert extract_a31_seed_assets(a31_payload()) == ["CCC", "USDT"]


def test_daily_snapshot_and_open_order_discovery():
    payload = {
        "code": 200,
        "msg": "",
        "snapshotVos": [{
            "updateTime": 1704240000000,
            "data": {"balances": [
                {"asset": "DDD", "free": "1", "locked": "0"},
                {"asset": "LDEEE", "free": "2", "locked": "0"},
                {"asset": "ZERO", "free": "0", "locked": "0"},
            ]},
        }],
    }
    out = parse_daily_snapshot_assets(payload)
    assert out["assets"] == ["DDD", "EEE"]
    assert parse_open_order_symbols([{"symbol": "AAAUSDT"}, {"symbol": "AAAUSDT"}]) == ["AAAUSDT"]


def test_exchange_and_symbol_discovery():
    exchange = parse_exchange_info(exchange_payload())
    assert "OLDUSDT" not in exchange
    out = discover_candidate_symbols(
        seed_assets=["AAA", "BBB", "CCC", "USDT", "MISSING"],
        exact_symbols={"CURRENT_OPEN_ORDER": ["DDDUSDT"], "OPERATOR_EXPLICIT": ["OLDUSDT"]},
        exchange_symbols=exchange,
        quote_assets=["USDT"],
    )
    assert out["candidate_symbols"] == ["AAAUSDT", "BBBUSDT", "CCCUSDT", "DDDUSDT", "OLDUSDT"]
    assert out["unmapped_assets"] == ["MISSING"]


def test_symbol_budget_fails_closed():
    exchange = {
        f"A{i}USDT": {"symbol": f"A{i}USDT", "base_asset": f"A{i}", "quote_asset": "USDT", "status": "TRADING"}
        for i in range(3)
    }
    try:
        discover_candidate_symbols(
            seed_assets=["A0", "A1", "A2"],
            exact_symbols={},
            exchange_symbols=exchange,
            max_symbols=2,
        )
    except TradeFillLedgerError as exc:
        assert "SYMBOL_BUDGET_EXCEEDED" in str(exc)
    else:
        raise AssertionError("symbol budget must fail closed")


def test_trade_normalization_buy_sell_and_dedupe():
    exchange = parse_exchange_info(exchange_payload())
    buy = parse_trade_rows("AAAUSDT", [trade_row()], exchange_symbols=exchange, quote_assets=["USDT"])[0]
    sell = parse_trade_rows("AAAUSDT", [trade_row(trade_id=12, buyer=False)], exchange_symbols=exchange, quote_assets=["USDT"])[0]
    assert buy["event_id"] == "SPOT_TRADE:AAAUSDT:11"
    assert buy["event_type"] == "TRADE_FILL_BUY"
    assert sell["event_type"] == "TRADE_FILL_SELL"
    assert buy["event_date_wib"] == "2024-01-03"
    assert buy["realized_pnl"] is None
    assert dedupe_trade_events([buy, dict(buy)]) == [buy]


def test_conflicting_trade_identity_fails_closed():
    exchange = parse_exchange_info(exchange_payload())
    row = parse_trade_rows("AAAUSDT", [trade_row()], exchange_symbols=exchange, quote_assets=["USDT"])[0]
    conflict = dict(row)
    conflict["qty"] = "5"
    try:
        dedupe_trade_events([row, conflict])
    except TradeFillLedgerError as exc:
        assert "EVENT_ID_CONFLICT" in str(exc)
    else:
        raise AssertionError("conflict must fail")


class ProbeHarness:
    max_trade_requests = 80
    _request_trade_rows = BinanceTradeFillReadOnlyClient._request_trade_rows
    _complete_time_window_rows = BinanceTradeFillReadOnlyClient._complete_time_window_rows
    trade_rows_for_window = BinanceTradeFillReadOnlyClient.trade_rows_for_window

    def __init__(self, recent_rows, window_rows=None):
        self.recent_rows = recent_rows
        self.window_rows = window_rows or []
        self.trade_request_count = 0

    def _signed_get(self, path, extra=()):
        params = dict(extra)
        return list(self.window_rows if "startTime" in params else self.recent_rows)


def test_recent_probe_short_response_is_complete():
    client = ProbeHarness([trade_row()])
    rows, coverage = client.trade_rows_for_window("AAAUSDT", 1704000000000, 1705000000000)
    assert len(rows) == 1
    assert coverage["mode"] == "RECENT_PROBE_COMPLETE"
    assert coverage["requests_used"] == 1


def test_saturated_recent_probe_uses_window_fallback():
    start = 1704000000000
    end = start + DAY_MS + 1000
    recent = [trade_row(trade_id=i + 1, time_ms=end + 10000 + i) for i in range(1000)]
    client = ProbeHarness(recent, window_rows=[])
    rows, coverage = client.trade_rows_for_window("AAAUSDT", start, end)
    assert rows == []
    assert coverage["mode"] == "WINDOW_SPLIT_FALLBACK"
    assert coverage["requests_used"] == 3


class FakeClient:
    def __init__(self, permission=None):
        self.permission = permission or safe_permission()
        self.trade_request_count = 0
        self.max_trade_requests = 80

    def permission_payload(self):
        return self.permission

    def daily_spot_snapshot_payload(self, start_ms, end_ms, *, limit):
        return {
            "code": 200,
            "msg": "",
            "snapshotVos": [{
                "updateTime": start_ms,
                "data": {"balances": [{"asset": "DDD", "free": "1", "locked": "0"}]},
            }],
        }

    def open_order_rows(self):
        return [{"symbol": "CCCUSDT"}]

    def exchange_info_payload(self):
        return exchange_payload()

    def trade_rows_for_window(self, symbol, start_ms, end_ms):
        self.trade_request_count += 1
        rows = [trade_row(symbol=symbol)] if symbol == "AAAUSDT" else []
        return rows, {
            "mode": "RECENT_PROBE_COMPLETE",
            "recent_probe_rows": len(rows),
            "window_rows": len(rows),
            "requests_used": 1,
            "coverage_complete": True,
        }


def test_build_ledger_backlog_batches_and_resumes():
    creds = AccountIntelligenceCredentials("unit-test-key", "unit-test-hmac")
    first = build_trade_fill_ledger(
        creds,
        start_ms=1704000000000,
        end_ms=1704300000000,
        a2_payload=a2_payload(),
        a31_payload=a31_payload(),
        max_symbols_per_run=2,
        client=FakeClient(),
        evaluated_at=datetime(2026, 10, 3, tzinfo=UTC),
    )
    assert first["status"] == "PARTIAL_A3_2_SYMBOL_BACKLOG"
    assert first["coverage"]["candidate_symbol_trade_history_complete"] is False
    assert first["symbol_progress"]["completed_after_count"] == 2
    assert first["symbol_progress"]["remaining_count"] > 0

    second = build_trade_fill_ledger(
        creds,
        start_ms=1704000000000,
        end_ms=1704300000000,
        a2_payload=a2_payload(),
        a31_payload=a31_payload(),
        existing_events=first["events"],
        existing_symbol_coverage=first["symbol_coverage"],
        completed_symbols=first["symbol_progress"]["completed_symbols"],
        max_symbols_per_run=2,
        client=FakeClient(),
        evaluated_at=datetime(2026, 10, 3, tzinfo=UTC),
    )
    assert second["symbol_progress"]["completed_before_count"] == 2
    assert second["symbol_progress"]["completed_after_count"] == 4
    assert set(first["symbol_progress"]["selected_this_run"]).isdisjoint(
        second["symbol_progress"]["selected_this_run"]
    )


def test_build_ledger_pass_and_preserves_partial_account_claim():
    creds = AccountIntelligenceCredentials("unit-test-key", "unit-test-hmac")
    out = build_trade_fill_ledger(
        creds,
        start_ms=1704000000000,
        end_ms=1704300000000,
        a2_payload=a2_payload(),
        a31_payload=a31_payload(),
        client=FakeClient(),
        evaluated_at=datetime(2026, 10, 3, tzinfo=UTC),
    )
    assert out["status"] == "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER"
    assert out["fill_count"] == 1
    assert out["coverage"]["candidate_symbol_trade_history_complete"] is True
    assert out["coverage"]["account_wide_trade_history_complete"] is False
    assert out["realized_pnl"]["status"] == "NOT_COMPUTED_A3_2"
    assert out["order_create"] == "FORBIDDEN"


def test_permission_drift_blocks_trade_history():
    p = safe_permission()
    p["enableSpotAndMarginTrading"] = True
    creds = AccountIntelligenceCredentials("unit-test-key", "unit-test-hmac")
    out = build_trade_fill_ledger(
        creds,
        start_ms=1704000000000,
        end_ms=1704300000000,
        a2_payload=a2_payload(),
        a31_payload=a31_payload(),
        client=FakeClient(permission=p),
    )
    assert out["status"] == "FAIL_A3_2_A1_PERMISSION_RECHECK"
    assert out["trade_history_ingestion_enabled"] is False


def test_invalid_batch_size_fails_closed():
    creds = AccountIntelligenceCredentials("unit-test-key", "unit-test-hmac")
    try:
        build_trade_fill_ledger(
            creds,
            start_ms=1704000000000,
            end_ms=1704300000000,
            a2_payload=a2_payload(),
            a31_payload=a31_payload(),
            max_symbols_per_run=0,
            client=FakeClient(),
        )
    except TradeFillLedgerError as exc:
        assert str(exc) == "INVALID_SYMBOL_BATCH_SIZE:0"
    else:
        raise AssertionError("invalid batch size must fail")


def test_window_must_not_exceed_29_days():
    creds = AccountIntelligenceCredentials("unit-test-key", "unit-test-hmac")
    try:
        build_trade_fill_ledger(
            creds,
            start_ms=0,
            end_ms=29 * DAY_MS + 1,
            a2_payload=a2_payload(),
            a31_payload=a31_payload(),
            client=FakeClient(),
        )
    except TradeFillLedgerError as exc:
        assert str(exc) == "WINDOW_MUST_BE_LE_29_DAYS"
    else:
        raise AssertionError("window above 29 days must fail")


def test_parse_trade_rows_accepts_canonical_four_char_symbol():
    exchange = parse_exchange_info({
        "symbols": [{
            "symbol": "ARBU",
            "baseAsset": "ARB",
            "quoteAsset": "U",
            "status": "TRADING",
            "isSpotTradingAllowed": True,
        }]
    })
    row = trade_row(symbol="ARBU", trade_id=77)
    row["commissionAsset"] = "U"
    parsed = parse_trade_rows(
        "ARBU",
        [row],
        exchange_symbols=exchange,
        quote_assets=(),
    )
    assert parsed[0]["symbol"] == "ARBU"
    assert parsed[0]["base_asset"] == "ARB"
    assert parsed[0]["quote_asset"] == "U"


def test_parse_trade_rows_accepts_three_char_canonical_symbol():
    exchange = parse_exchange_info({
        "symbols": [{
            "symbol": "REU",
            "baseAsset": "RE",
            "quoteAsset": "U",
            "status": "TRADING",
            "isSpotTradingAllowed": True,
        }]
    })
    row = trade_row(symbol="REU", trade_id=78)
    row["commissionAsset"] = "U"
    parsed = parse_trade_rows(
        "REU",
        [row],
        exchange_symbols=exchange,
        quote_assets=(),
    )
    assert parsed[0]["symbol"] == "REU"
    assert parsed[0]["base_asset"] == "RE"
    assert parsed[0]["quote_asset"] == "U"


def test_parse_trade_rows_accepts_unicode_alphanumeric_canonical_symbol():
    symbol = "币安人生U"
    exchange = parse_exchange_info({
        "symbols": [{
            "symbol": symbol,
            "baseAsset": "币安人生",
            "quoteAsset": "U",
            "status": "TRADING",
            "isSpotTradingAllowed": True,
        }]
    })
    row = trade_row(symbol=symbol, trade_id=79)
    row["commissionAsset"] = "U"
    parsed = parse_trade_rows(
        symbol,
        [row],
        exchange_symbols=exchange,
        quote_assets=(),
    )
    assert parsed[0]["symbol"] == symbol
    assert parsed[0]["base_asset"] == "币安人生"
    assert parsed[0]["quote_asset"] == "U"


def test_symbol_validation_still_rejects_separators():
    exchange = parse_exchange_info({
        "symbols": [{
            "symbol": "AAAUSDT",
            "baseAsset": "AAA",
            "quoteAsset": "USDT",
            "status": "TRADING",
            "isSpotTradingAllowed": True,
        }]
    })
    try:
        parse_trade_rows(
            "AAA/USDT",
            [trade_row(symbol="AAA/USDT", trade_id=80)],
            exchange_symbols=exchange,
            quote_assets=(),
        )
    except TradeFillLedgerError as exc:
        assert "INVALID_SYMBOL" in str(exc)
    else:
        raise AssertionError("separator must be rejected")
