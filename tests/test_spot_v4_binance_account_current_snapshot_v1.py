from datetime import UTC, datetime
from decimal import Decimal

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
)
from screener_v33.spot_v4.binance_account_current_snapshot_v1 import (
    AccountSnapshotError,
    aggregate_flexible_positions,
    build_current_snapshot,
    build_price_map,
    parse_flexible_positions,
    parse_nonzero_balances,
    value_current_account_usdt,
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


def account_payload():
    return {
        "accountType": "SPOT",
        "canTrade": True,
        "canDeposit": True,
        "canWithdraw": True,
        "updateTime": 123456,
        "permissions": ["SPOT"],
        "balances": [
            {"asset": "USDT", "free": "100", "locked": "5"},
            {"asset": "BTC", "free": "0.01", "locked": "0"},
            {"asset": "ABC", "free": "2", "locked": "1"},
            {"asset": "LDBNB", "free": "0.5", "locked": "0"},
            {"asset": "ZERO", "free": "0", "locked": "0"},
        ],
    }


def flexible_payloads():
    return [{
        "rows": [{
            "asset": "BNB",
            "productId": "BNB001",
            "totalAmount": "0.5",
            "canRedeem": True,
            "autoSubscribe": True,
            "collateralAmount": "0",
        }],
        "total": 1,
    }]


class FakeClient:
    def __init__(
        self,
        permission=None,
        account=None,
        prices=None,
        flexible=None,
    ):
        self._permission = permission or safe_permission()
        self._account = account or account_payload()
        self._prices = prices or [
            {"symbol": "BTCUSDT", "price": "60000"},
            {"symbol": "BNBUSDT", "price": "1000"},
            {"symbol": "ABCBTC", "price": "0.0001"},
        ]
        self._flexible = flexible if flexible is not None else flexible_payloads()

    def permission_payload(self):
        return self._permission

    def account_payload(self):
        return self._account

    def flexible_position_payloads(self):
        return self._flexible

    def all_prices_payload(self):
        return self._prices


def test_balance_parser_omits_zero_rows_and_sorts():
    out = parse_nonzero_balances(account_payload())
    assert [r["asset"] for r in out] == ["ABC", "BTC", "LDBNB", "USDT"]


def test_balance_parser_rejects_duplicate_asset():
    payload = account_payload()
    payload["balances"].append({"asset": "USDT", "free": "1", "locked": "0"})
    try:
        parse_nonzero_balances(payload)
    except AccountSnapshotError as exc:
        assert "DUPLICATE_BALANCE_ASSET" in str(exc)
    else:
        raise AssertionError("duplicate balance asset must fail")


def test_flexible_position_parser_and_aggregate():
    positions = parse_flexible_positions(flexible_payloads())
    assert positions[0]["asset"] == "BNB"
    assert positions[0]["total_amount"] == "0.5"
    assert aggregate_flexible_positions(positions) == {"BNB": Decimal("0.5")}


def test_flexible_position_duplicate_product_fails_closed():
    payload = flexible_payloads()[0]
    dup = {"rows": [payload["rows"][0], dict(payload["rows"][0])], "total": 2}
    try:
        parse_flexible_positions([dup])
    except AccountSnapshotError as exc:
        assert "DUPLICATE_FLEXIBLE_PRODUCT" in str(exc)
    else:
        raise AssertionError("duplicate flexible product must fail")


def test_ld_receipt_is_excluded_and_underlying_earn_is_valued_once():
    balances = parse_nonzero_balances(account_payload())
    flexible = parse_flexible_positions(flexible_payloads())
    prices = build_price_map([
        {"symbol": "BTCUSDT", "price": "60000"},
        {"symbol": "BNBUSDT", "price": "1000"},
        {"symbol": "ABCBTC", "price": "0.0001"},
    ])
    out = value_current_account_usdt(balances, flexible, prices)
    # Spot economic: USDT 105 + BTC 600 + ABC 18 = 723.
    # Flexible Earn BNB: 0.5 * 1000 = 500.
    # LDBNB receipt is excluded, therefore combined NAV = 1223 not 1723.
    assert out["spot_nav_usdt"] == "723"
    assert out["flexible_earn_nav_usdt"] == "500"
    assert out["account_nav_usdt"] == "1223"
    assert out["nav_usdt"] == "1223"
    assert out["ld_receipt_reconciliation"]["receipt_count"] == 1
    assert out["ld_receipt_reconciliation"]["receipts"][0]["asset"] == "LDBNB"
    assert out["valuation_complete"] is True


def test_ld_prefix_is_not_heuristically_stripped_without_earn_match():
    balances = [{"asset": "LDXYZ", "free": "2", "locked": "0", "total": "2"}]
    out = value_current_account_usdt(
        balances,
        [],
        {"BTCUSDT": Decimal("60000")},
    )
    assert out["valuation_complete"] is False
    assert out["spot"]["unvalued_assets"] == ["LDXYZ"]
    assert out["ld_receipt_reconciliation"]["receipt_count"] == 0


def test_real_spot_asset_starting_ld_is_valued_if_market_exists():
    balances = [{"asset": "LDO", "free": "2", "locked": "0", "total": "2"}]
    out = value_current_account_usdt(
        balances,
        [],
        {"LDOUSDT": Decimal("1.5")},
    )
    assert out["spot_nav_usdt"] == "3"
    assert out["valuation_complete"] is True


def test_unknown_flexible_underlying_makes_snapshot_partial():
    flexible = [{
        "asset": "XYZ",
        "product_id": "XYZ001",
        "total_amount": "2",
        "can_redeem": True,
        "auto_subscribe": False,
        "collateral_amount": None,
    }]
    out = value_current_account_usdt(
        [],
        flexible,
        {"BTCUSDT": Decimal("60000")},
    )
    assert out["valuation_complete"] is False
    assert out["simple_earn_flexible"]["unvalued_assets"] == ["XYZ"]


def test_snapshot_rechecks_a1_and_blocks_before_account_or_earn_read():
    permission = safe_permission()
    permission["enableSpotAndMarginTrading"] = True
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_current_snapshot(
        creds,
        client=FakeClient(permission=permission),
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["status"] == "FAIL_A2_A1_PERMISSION_RECHECK"
    assert out["balance_ingestion_enabled"] is False
    assert "account" not in out


def test_snapshot_passes_combined_nav_without_secret_exposure():
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_current_snapshot(
        creds,
        client=FakeClient(),
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["schema_version"] == "1.1.0"
    assert out["status"] == "PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV"
    assert out["valuation"]["account_nav_usdt"] == "1223"
    assert out["account"]["simple_earn_flexible_position_count"] == 1
    assert out["history_ingestion_enabled"] is False
    rendered = str(out)
    assert "'secret'" not in rendered
    assert "'key'" not in rendered


def test_account_withdraw_capability_does_not_override_api_key_gate():
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_current_snapshot(creds, client=FakeClient())
    assert out["account"]["can_withdraw_account_capability"] is True
    assert out["permission_contract"]["observed_permission_flags"]["enableWithdrawals"] is False
    assert out["withdraw"] == "FORBIDDEN"
