from screener_v33.spot_v4.binance_account_opening_basis_evidence_v1 import (
    OpeningBasisEvidenceError,
    _parse_reward_rows,
    _trade_derived_basis,
    build_opening_basis_evidence,
)


class FakeClient:
    def __init__(self):
        self.trade_request_count = 0
        self.earn_request_count = 0

    def permission_payload(self):
        return {
            "ipRestrict": True,
            "createTime": 1,
            "enableWithdrawals": False,
            "enableInternalTransfer": False,
            "permitsUniversalTransfer": False,
            "enableVanillaOptions": False,
            "enableFixApiTrade": False,
            "enableFixReadOnly": False,
            "enablePortfolioMarginTrading": False,
            "enableReading": True,
            "enableFutures": False,
            "enableMargin": False,
            "enableSpotAndMarginTrading": False,
            "tradingAuthorityExpirationTime": 0,
        }

    def exchange_info_payload(self):
        return {
            "symbols": [
                {"symbol": "AAAUSDT", "baseAsset": "AAA", "quoteAsset": "USDT", "status": "TRADING", "isSpotTradingAllowed": True},
                {"symbol": "BBBUSDT", "baseAsset": "BBB", "quoteAsset": "USDT", "status": "TRADING", "isSpotTradingAllowed": True},
            ]
        }

    def recent_trade_probe(self, symbol):
        self.trade_request_count += 1
        if symbol == "AAAUSDT":
            return [{
                "symbol": "AAAUSDT", "id": 1, "orderId": 10, "orderListId": -1,
                "price": "2", "qty": "5", "quoteQty": "10",
                "commission": "0", "commissionAsset": "USDT",
                "time": 900, "isBuyer": True, "isMaker": False, "isBestMatch": True,
            }]
        return [{
            "symbol": "BBBUSDT", "id": 2, "orderId": 11, "orderListId": -1,
            "price": "1", "qty": "3", "quoteQty": "3",
            "commission": "0", "commissionAsset": "USDT",
            "time": 900, "isBuyer": False, "isMaker": False, "isBestMatch": True,
        }]

    def flexible_history_rows(self, path, *, start_ms, end_ms, reward_type=None):
        self.earn_request_count += 1
        if "rewardsRecord" in path:
            return ([{"asset": "AAA", "rewards": "0.25", "time": 1500, "type": "REWARDS"}],
                    {"path": path, "rows": 1, "pages": 1, "reported_total": 1})
        return ([], {"path": path, "rows": 0, "pages": 1, "reported_total": 0})


def a40():
    return {
        "status": "PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE",
        "assets": [
            {"asset": "AAA", "classification": "OPENING_QUANTITY_PRESENT_COST_UNKNOWN"},
            {"asset": "BBB", "classification": "UNRECONCILED_NEGATIVE_OPENING_RESIDUAL"},
            {"asset": "CCC", "classification": "SELF_CONTAINED_ZERO_OPENING"},
        ],
    }


def a32():
    return {
        "status": "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER",
        "coverage": {
            "candidate_symbol_trade_history_complete": True,
            "account_wide_trade_history_complete": False,
        },
        "window": {"start_ms": 1000, "end_ms": 2000},
        "events": [
            {"base_asset": "AAA", "symbol": "AAAUSDT"},
            {"base_asset": "BBB", "symbol": "BBBUSDT"},
        ],
    }


def test_reward_rows_parse_supported_amount_field():
    rows, bad = _parse_reward_rows([{"asset": "AAA", "rewards": "1.5", "time": 100}])
    assert bad == 0
    assert rows[0]["amount"] == "1.5"


def test_trade_derived_basis_buy_only():
    out = _trade_derived_basis([{
        "event_time_ms": 1, "event_id": "x", "side": "BUY",
        "qty": "5", "quote_qty": "10", "commission": "0",
        "commission_asset": "USDT", "base_asset": "AAA", "quote_asset": "USDT",
    }])
    assert out["trade_derived_opening_quantity"] == "5"
    assert out["trade_derived_opening_carrying_cost_usdt"] == "10"
    assert out["trade_derived_average_cost_usdt"] == "2"


def test_trade_derived_basis_sell_without_inventory_blocks():
    out = _trade_derived_basis([{
        "event_time_ms": 1, "event_id": "x", "side": "SELL",
        "qty": "1", "quote_qty": "2", "commission": "0",
        "commission_asset": "USDT", "base_asset": "AAA", "quote_asset": "USDT",
    }])
    assert out["trade_derived_basis_status"] == "BLOCKED"
    assert "PRIOR_OR_NONTRADE_INVENTORY" in out["trade_derived_basis_blocker"]


def test_build_evidence_excludes_zero_opening_and_never_enables_pnl():
    out = build_opening_basis_evidence(
        credentials=object(), a40_payload=a40(), a32_payload=a32(), client=FakeClient()
    )
    assert out["status"] == "PASS_A4_1_OPENING_BASIS_NONTRADE_EVIDENCE"
    assert out["target_asset_count"] == 2
    assert out["target_symbol_count"] == 2
    assert out["older_trade_event_count"] == 2
    assert out["realized_pnl_ready"] is False
    assert out["realized_pnl"] is None
    assets = {row["asset"]: row for row in out["asset_evidence"]}
    assert assets["AAA"]["trade_derived_basis_status"] == "COMPUTED_FROM_COMPLETE_RECENT_PROBE"
    assert assets["BBB"]["trade_derived_basis_status"] == "BLOCKED"


def test_dependency_fail_closed():
    p = a32()
    p["coverage"]["candidate_symbol_trade_history_complete"] = False
    try:
        build_opening_basis_evidence(
            credentials=object(), a40_payload=a40(), a32_payload=p, client=FakeClient()
        )
    except OpeningBasisEvidenceError as exc:
        assert str(exc) == "A3_2_CANDIDATE_COVERAGE_NOT_COMPLETE"
    else:
        raise AssertionError("must fail closed")


def test_target_symbol_budget_fail_closed():
    p40 = {
        "status": "PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE",
        "assets": [
            {"asset": f"A{i}", "classification": "OPENING_QUANTITY_PRESENT_COST_UNKNOWN"}
            for i in range(61)
        ],
    }
    p32 = {
        "status": "PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER",
        "coverage": {"candidate_symbol_trade_history_complete": True},
        "window": {"start_ms": 1000, "end_ms": 2000},
        "events": [{"base_asset": f"A{i}", "symbol": f"A{i}USDT"} for i in range(61)],
    }
    try:
        build_opening_basis_evidence(
            credentials=object(), a40_payload=p40, a32_payload=p32, client=FakeClient()
        )
    except OpeningBasisEvidenceError as exc:
        assert "TARGET_SYMBOL_BUDGET_EXCEEDED" in str(exc)
    else:
        raise AssertionError("budget must fail closed")
