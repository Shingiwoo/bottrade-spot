from datetime import UTC, datetime

from screener_v33.spot_v4.binance_account_intelligence_security_v1 import (
    AccountIntelligenceCredentials,
)
from screener_v33.spot_v4.binance_account_cashflow_ledger_v1 import (
    CashflowLedgerError,
    BinanceCashflowReadOnlyClient,
    SPOT_TRANSFER_TYPES,
    build_cashflow_ledger,
    dedupe_events,
    merge_ledgers,
    parse_deposits,
    parse_transfers,
    parse_withdrawals,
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


class FakeClient:
    def __init__(self, permission=None):
        self.permission = permission or safe_permission()

    def permission_payload(self):
        return self.permission

    def deposit_rows(self, start_ms, end_ms):
        return [{
            "id": "d1", "amount": "10", "coin": "USDT", "network": "ETH",
            "status": 1, "insertTime": 1704067200000, "completeTime": 1704067300000,
            "walletType": 0,
        }]

    def withdrawal_rows(self, start_ms, end_ms):
        return [{
            "id": "w1", "amount": "3", "transactionFee": "0.1", "coin": "USDT",
            "status": 6, "network": "ETH", "applyTime": "2024-01-02 00:00:00",
            "completeTime": "2024-01-02 00:05:00", "walletType": 0, "transferType": 0,
        }]

    def transfer_rows(self, transfer_type, start_ms, end_ms):
        if transfer_type == "MAIN_FUNDING":
            return [{
                "asset": "USDT", "amount": "2", "type": transfer_type,
                "status": "CONFIRMED", "tranId": 77, "timestamp": 1704240000000,
            }]
        return []



class RawTransferPayloadClient:
    def __init__(self, payload):
        self.payload = payload

    def _signed_get(self, path, extra=()):
        return self.payload


def test_transfer_history_accepts_missing_rows_when_total_zero():
    client = RawTransferPayloadClient({"total": 0})
    rows = BinanceCashflowReadOnlyClient.transfer_rows(
        client, "MAIN_FUNDING", 1704000000000, 1704300000000
    )
    assert rows == []


def test_transfer_history_accepts_null_rows_when_total_zero():
    client = RawTransferPayloadClient({"total": 0, "rows": None})
    rows = BinanceCashflowReadOnlyClient.transfer_rows(
        client, "MAIN_FUNDING", 1704000000000, 1704300000000
    )
    assert rows == []


def test_transfer_history_non_list_rows_with_nonzero_total_fails_closed():
    client = RawTransferPayloadClient({"total": 1, "rows": None})
    try:
        BinanceCashflowReadOnlyClient.transfer_rows(
            client, "MAIN_FUNDING", 1704000000000, 1704300000000
        )
    except CashflowLedgerError as exc:
        assert str(exc) == "TRANSFER_ROWS_NOT_LIST"
    else:
        raise AssertionError("non-list rows with nonzero total must fail")


def test_deposit_normalization_and_wib():
    row = parse_deposits(FakeClient().deposit_rows(0, 1))[0]
    assert row["event_id"] == "DEPOSIT:d1"
    assert row["effective_for_external_flow"] is True
    assert row["event_date_wib"] == "2024-01-01"
    assert row["spot_direction"] == "IN"


def test_withdrawal_preserves_unspecified_timezone_string():
    row = parse_withdrawals(FakeClient().withdrawal_rows(0, 1))[0]
    assert row["event_id"] == "WITHDRAWAL:w1"
    assert row["effective_for_external_flow"] is True
    assert row["fee_amount"] == "0.1"
    assert row["event_time_wib"] is None
    assert row["time_basis"] == "BINANCE_STRING_TIME_TZ_UNSPECIFIED"


def test_spot_transfer_direction_and_no_external_flow():
    row = parse_transfers(FakeClient().transfer_rows("MAIN_FUNDING", 0, 1))[0]
    assert row["spot_direction"] == "OUT"
    assert row["effective_for_external_flow"] is False
    assert row["event_date_wib"] == "2024-01-03"


def test_all_declared_transfer_types_are_spot_adjacent():
    assert SPOT_TRANSFER_TYPES
    assert all(t.startswith("MAIN_") or t.endswith("_MAIN") for t in SPOT_TRANSFER_TYPES)


def test_unexpected_transfer_type_fails_closed():
    try:
        parse_transfers([{
            "asset": "USDT", "amount": "1", "type": "FUNDING_MARGIN",
            "status": "CONFIRMED", "tranId": 1, "timestamp": 1704240000000,
        }])
    except CashflowLedgerError as exc:
        assert "UNEXPECTED_TRANSFER_TYPE" in str(exc)
    else:
        raise AssertionError("non-Spot transfer type must fail")


def test_dedupe_is_idempotent():
    row = parse_deposits(FakeClient().deposit_rows(0, 1))[0]
    assert dedupe_events([row, dict(row)]) == [row]
    assert merge_ledgers([row], [dict(row)]) == [row]


def test_dedupe_conflict_fails_closed():
    row = parse_deposits(FakeClient().deposit_rows(0, 1))[0]
    conflict = dict(row)
    conflict["amount"] = "11"
    try:
        dedupe_events([row, conflict])
    except CashflowLedgerError as exc:
        assert "EVENT_ID_CONFLICT" in str(exc)
    else:
        raise AssertionError("conflicting duplicate must fail")


def test_build_ledger_rechecks_permission_and_merges_sources():
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_cashflow_ledger(
        creds,
        start_ms=1704000000000,
        end_ms=1704300000000,
        client=FakeClient(),
        evaluated_at=datetime(2026, 10, 3, tzinfo=UTC),
    )
    assert out["status"] == "PASS_A3_1_CASHFLOW_LEDGER"
    assert out["source_counts"]["deposits"] == 1
    assert out["source_counts"]["withdrawals"] == 1
    assert out["source_counts"]["transfers"] == 1
    assert out["event_count"] == 3
    assert out["trade_history_ingestion_enabled"] is False
    assert out["order_create"] == "FORBIDDEN"


def test_permission_drift_blocks_history_reads():
    p = safe_permission()
    p["enableSpotAndMarginTrading"] = True
    creds = AccountIntelligenceCredentials("key", "secret")
    out = build_cashflow_ledger(
        creds,
        start_ms=1704000000000,
        end_ms=1704300000000,
        client=FakeClient(permission=p),
    )
    assert out["status"] == "FAIL_A3_1_A1_PERMISSION_RECHECK"
    assert out["history_ingestion_enabled"] is False


def test_window_must_be_less_than_90_days():
    creds = AccountIntelligenceCredentials("key", "secret")
    start = 0
    end = 90 * 24 * 60 * 60 * 1000
    try:
        build_cashflow_ledger(creds, start_ms=start, end_ms=end, client=FakeClient())
    except CashflowLedgerError as exc:
        assert str(exc) == "WINDOW_MUST_BE_LT_90_DAYS"
    else:
        raise AssertionError("90-day inclusive window must fail")
