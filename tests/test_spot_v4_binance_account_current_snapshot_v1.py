from datetime import UTC, datetime
from decimal import Decimal

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
)
from screener_v33.spot_v4.binance_account_current_snapshot_v1 import (
    AccountSnapshotError,
    build_current_snapshot,
    build_price_map,
    parse_nonzero_balances,
    value_balances_usdt,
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
            {"asset": "ZERO", "free": "0", "locked": "0"},
        ],
    }


class FakeClient:
    def __init__(self, permission=None, account=None, prices=None):
        self._permission = permission or safe_permission()
        self._account = account or account_payload()
        self._prices = prices or [
            {"symbol": "BTCUSDT", "price": "60000"},
            {"symbol": "ABCBTC", "price": "0.0001"},
        ]

    def permission_payload(self):
        return self._permission

    def account_payload(self):
        return self._account

    def all_prices_payload(self):
        return self._prices


def test_balance_parser_omits_zero_rows_and_sorts():
    out = parse_nonzero_balances(account_payload())
    assert [r["asset"] for r in out] == ["ABC", "BTC", "USDT"]
    assert out[-1]["total"] == "105"


def test_balance_parser_rejects_duplicate_asset():
    payload = account_payload()
    payload["balances"].append({"asset": "USDT", "free": "1", "locked": "0"})
    try:
        parse_nonzero_balances(payload)
    except AccountSnapshotError as exc:
        assert "DUPLICATE_BALANCE_ASSET" in str(exc)
    else:
        raise AssertionError("duplicate balance asset must fail")


def test_balance_parser_rejects_non_spot():
    payload = account_payload()
    payload["accountType"] = "MARGIN"
    try:
        parse_nonzero_balances(payload)
    except AccountSnapshotError as exc:
        assert "UNEXPECTED_ACCOUNT_TYPE" in str(exc)
    else:
        raise AssertionError("non-SPOT account must fail")


def test_price_map_parses_positive_prices():
    out = build_price_map([
        {"symbol": "BTCUSDT", "price": "60000"},
        {"symbol": "BADUSDT", "price": "0"},
    ])
    assert out == {"BTCUSDT": Decimal("60000")}


def test_valuation_uses_usdt_direct_and_btc_bridge():
    balances = parse_nonzero_balances(account_payload())
    prices = build_price_map([
        {"symbol": "BTCUSDT", "price": "60000"},
        {"symbol": "ABCBTC", "price": "0.0001"},
    ])
    out = value_balances_usdt(balances, prices)
    # USDT=105, BTC=600, ABC=3*0.0001*60000=18
    assert out["nav_usdt"] == "723"
    assert out["available_cash_usdt"] == "100"
    assert out["locked_usdt"] == "5"
    assert out["valuation_complete"] is True


def test_valuation_marks_unknown_asset_partial():
    balances = [{"asset": "XYZ", "free": "2", "locked": "0", "total": "2"}]
    out = value_balances_usdt(
        balances,
        {"BTCUSDT": Decimal("60000")},
    )
    assert out["valuation_complete"] is False
    assert out["unvalued_assets"] == ["XYZ"]
    assert out["nav_usdt"] == "0"


def test_snapshot_rechecks_a1_and_blocks_on_permission_drift():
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


def test_snapshot_passes_complete_nav_without_secret_exposure():
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_current_snapshot(
        creds,
        client=FakeClient(),
        evaluated_at=datetime(2026, 10, 2, tzinfo=UTC),
    )
    assert out["status"] == "PASS_A2_CURRENT_SPOT_BALANCE_NAV"
    assert out["valuation"]["nav_usdt"] == "723"
    assert out["history_ingestion_enabled"] is False
    rendered = str(out)
    assert "'secret'" not in rendered
    assert "'key'" not in rendered


def test_snapshot_account_withdraw_capability_does_not_override_api_key_gate():
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_current_snapshot(creds, client=FakeClient())
    assert out["account"]["can_withdraw_account_capability"] is True
    assert out["permission_contract"]["observed_permission_flags"]["enableWithdrawals"] is False
    assert out["withdraw"] == "FORBIDDEN"


def test_snapshot_partial_if_nonzero_asset_has_no_usdt_or_btc_route():
    payload = account_payload()
    payload["balances"].append({"asset": "XYZ", "free": "4", "locked": "0"})
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_current_snapshot(
        creds,
        client=FakeClient(account=payload),
    )
    assert out["status"] == "PARTIAL_A2_CURRENT_SPOT_BALANCE_NAV"
    assert out["valuation"]["unvalued_assets"] == ["XYZ"]
