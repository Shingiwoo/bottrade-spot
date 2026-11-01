"""Read-only future allocation scenarios; no M22 producer policy activation."""
from pathlib import Path
import sys
import types

ROOT = Path(__file__).resolve().parents[1]
if "spot_v4_web" not in sys.modules:
    package = types.ModuleType("spot_v4_web")
    package.__path__ = [str(ROOT/"spot_v4_web")]
    sys.modules["spot_v4_web"] = package

from spot_v4_web.performance_accounting import (
    build_accounting_report, _validate_ledger,
    STANDARD, FULL, TP1_TP2_50_50, TP1_TP2_60_40,
)


def leg(role, size, price):
    net = ((price / 1.0) * (1 - 0.001) - 1 - 0.001) * 100
    return {
        "role": role, "fraction_of_original": size, "exit_price": price,
        "net_return_pct": round(net, 9),
        "contribution_pct_on_initial_notional": round(size * net, 9),
    }


def signal(id, policy, parts, state="CLOSED_TP1"):
    realized = sum(x["fraction_of_original"] for x in parts)
    net = sum(x["contribution_pct_on_initial_notional"] for x in parts)
    return {
        "signal_id": id, "symbol": "BTCUSDT", "lane": "FAST",
        "fill_at": "2026-11-01T02:00:00Z", "fill_price": 1.0,
        "exit_profile": policy, "economic_position_state": state,
        "economic_terminal": state.startswith("CLOSED_"),
        "paper_position_accounting": {
            "accounting_model": "NORMALIZED_ORIGINAL_FILLED_QUANTITY_V1",
            "exit_policy_id": policy, "normalized_original_quantity": 1.0,
            "market_buy_fee_rate": 0.001, "market_sell_fee_rate": 0.001,
            "realized_fraction": round(realized, 9),
            "remaining_fraction": round(1.0-realized, 9),
            "realized_net_return_pct_on_initial_notional": round(net, 9),
            "legs": parts,
        }
    }


def report(rows):
    return build_accounting_report(
        {"signal_history": rows, "ui": {"status": "FRESH"}},
        "2026-11-01"
    )


def test_all_four_explicit_policies_compute_net_from_100_percent_of_original():
    cases = [
        signal("FULL", FULL, [leg("TP1_FULL_EXIT", 1.0, 1.05)]),
        signal("HALF", TP1_TP2_50_50, [leg("TP1", .5, 1.05), leg("TP2", .5, 1.10)]),
        signal("SIXTY40", TP1_TP2_60_40, [leg("TP1", .6, 1.05), leg("TP2", .4, 1.10)]),
        signal("STD", STANDARD, [leg("TP1", .6, 1.05), leg("TP2", .2, 1.1),
                                 leg("RESIDUAL_CLOSE", .2, .97)],state="CLOSED_RUNNER"),
    ]
    data = report(cases)
    assert data["summary"]["ledger_valid_count"] == 4
    assert data["summary"]["fully_closed_with_valid_ledger"] == 4
    assert data["summary"]["ledger_invalid_count"] == 0
    by_id = {x["signal_id"]: x for x in data["rows"]}
    expected = {"FULL":4.795, "HALF":7.2925,"SIXTY40":6.793,"STD":4.1956}
    for id, val in expected.items():
        assert abs(by_id[id]["realized_net_return_pct_on_initial_notional"] - val) < 0.000001, id
    for name in (FULL, TP1_TP2_50_50, TP1_TP2_60_40, STANDARD):
        assert data["summary"]["by_exit_policy"][name]["closed"] == 1
    assert data["data_quality"]["current_m22_supported_policies"] == [STANDARD, FULL]
    assert data["data_quality"]["reporting_only_future_policies"] == [TP1_TP2_50_50, TP1_TP2_60_40]
    assert data["data_quality"]["reporting_policy_not_trading_authority"] is True
    assert data["summary"]["whole_cohort_net_return_pct"] is None


def test_50_50_and_60_40_partial_and_early_invalid_account_only_realized():
    samples = [
        signal("PART50", TP1_TP2_50_50,[leg("TP1", .5, 1.05)],state="OPEN"),
        signal("PART60", TP1_TP2_60_40,[leg("TP1", .6, 1.05)],state="OPEN"),
        signal("INVAL50", TP1_TP2_50_50,
               [leg("TP1", .5, 1.05),leg("RESIDUAL_CLOSE", .5, .97)],state="CLOSED_INVALID"),
        signal("INVAL60", TP1_TP2_60_40,
               [leg("TP1", .6, 1.05),leg("RESIDUAL_CLOSE", .4, .97)],state="CLOSED_INVALID"),
        signal("PRE", TP1_TP2_50_50,[leg("RESIDUAL_CLOSE", 1.0, .97)],state="CLOSED_PRE_TP1_FAILURE")
    ]
    data = report(samples)
    assert data["summary"]["ledger_valid_count"] == 5
    assert data["summary"]["partially_open_with_valid_ledger"] == 2
    assert data["summary"]["fully_closed_with_valid_ledger"] == 3
    by_id = {x["signal_id"]: x for x in data["rows"]}
    assert abs(by_id["INVAL50"]["realized_net_return_pct_on_initial_notional"]-.799)<1e-6
    assert abs(by_id["INVAL60"]["realized_net_return_pct_on_initial_notional"]-1.5982)<1e-6
    assert abs(by_id["PRE"]["realized_net_return_pct_on_initial_notional"]+3.197)<1e-6
    assert data["summary"]["closed_wins"] == 2
    assert data["summary"]["closed_losses"] == 1
    assert by_id["PART50"]["closed_as_of_snapshot"] is False
    assert by_id["PART60"]["remaining_fraction"] == .4


def test_wrong_fraction_policy_fee_or_unknown_mode_fail_closed():
    good = signal("GOOD", TP1_TP2_50_50,[leg("TP1", .5, 1.05),leg("TP2", .5, 1.10)])
    import copy
    invalid = []
    a=copy.deepcopy(good);a["paper_position_accounting"]["legs"][0]["fraction_of_original"] = .6;invalid.append(a)
    a=copy.deepcopy(good);a["paper_position_accounting"]["legs"][1]["role"] = "RESIDUAL_CLOSE";invalid.append(a)
    a=copy.deepcopy(good);a["paper_position_accounting"]["exit_policy_id"]="STANDARD_60_20_20_REFERENCE_V1";invalid.append(a)
    a=copy.deepcopy(good);a["paper_position_accounting"]["exit_policy_id"]="ARBITRARY_50_50";a["exit_profile"]="ARBITRARY_50_50";invalid.append(a)
    a=copy.deepcopy(good);a["paper_position_accounting"]["market_buy_fee_rate"]=0;invalid.append(a)
    a=copy.deepcopy(good);a["paper_position_accounting"]["legs"][1]["role"]="TP3";invalid.append(a)
    valid, error = _validate_ledger(good)
    assert error is None and valid["closed"]
    for x in invalid:
        result, reason = _validate_ledger(x)
        assert result is None and reason is not None
    s = report([good] + invalid)["summary"]
    assert s["ledger_valid_count"] == 1
    assert s["ledger_invalid_count"] == len(invalid)
    assert s["whole_cohort_net_return_pct"] is None


def test_current_m22_producer_does_not_claim_two_target_policies_active():
    source=(ROOT/"screener_v33/spot_v4/canonical_signal_dev_paper_v1.py").read_text()
    assert 'SUPPORTED_EXIT_POLICIES = {"FULL_TP1_V1", "STANDARD_60_20_20_REFERENCE_V1"}' in source
    assert "TP1_TP2_50_50_V1" not in source
    assert "TP1_TP2_60_40_V1" not in source
    # Reader support does not authorize writing, placing orders, or promoting READY.
    app=(ROOT/"spot_v4_web/app.py").read_text()
    assert app.count('@app.get("/api/v2/performance/accounting")')==1
    assert '"/api/v2/performance"' in (ROOT/"spot_v4_web/web_access.py").read_text()
