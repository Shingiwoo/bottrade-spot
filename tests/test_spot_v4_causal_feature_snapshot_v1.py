from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
MODULE = ROOT / "screener_v33" / "spot_v4" / "causal_feature_snapshot_v1.py"
spec = importlib.util.spec_from_file_location("f1_model", MODULE)
assert spec and spec.loader
f1 = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = f1
spec.loader.exec_module(f1)


def bars(decision: datetime, count: int = 80, minutes: int = 5, start_price: float = 100.0):
    start = decision - timedelta(minutes=minutes * count)
    out = []
    for i in range(count):
        open_at = start + timedelta(minutes=minutes * i)
        close_at = open_at + timedelta(minutes=minutes) - timedelta(milliseconds=1)
        price = start_price * (1 + i * 0.0005)
        out.append({
            "open_time": int(open_at.timestamp()*1000), "open":price,
            "high":price*1.002, "low":price*0.998, "close":price*1.001,
            "base_volume":100+i, "close_time":int(close_at.timestamp()*1000),
            "quote_volume":10000+i*100, "trade_count":100,
            "taker_buy_base":55, "taker_buy_quote":5500+i*50,
        })
    return out


def fixture():
    decision = datetime(2026,9,25,5,0,tzinfo=UTC)
    anchor = {"signal_id":"BSP-test","opportunity_id":"UO-test","generation_id":"UG-test","plan_hash":"abc","symbol":"TESTUSDT","decision_at":decision.isoformat().replace("+00:00","Z"),"lane":"FAST","entry_reference":103.0}
    plan = {
        "strategy":None,"profile":None,
        "market_context":{"observed_at":"2026-09-25T04:59:30Z","source_cutoffs":{"coin_closed_bar_cutoff_at":"2026-09-25T04:59:00Z"}},
        "qualification":{"liquidity":{"observed_at":"2026-09-25T04:59:40Z","spread_pct":0.1}},
        "source_provenance":{"first_seen_at":"2026-09-25T04:40:00Z","sources":["FRESH_ROTATION"],"source_class":"FRESH_ROTATION_ONLY"},
        "contract_versions":{"entry_contract":"x"},
    }
    coin = {tf:bars(decision, 90, 5 if tf=="5M" else 15 if tf=="15M" else 60, 100) for tf in f1.TF_ORDER}
    btc = {tf:bars(decision,90,15 if tf=="15M" else 60,100000) for tf in ("4H","1H","15M")}
    return decision, anchor, plan, coin, btc


def test_closed_bars_excludes_bar_closing_after_decision():
    decision = datetime(2026,9,25,5,0,tzinfo=UTC)
    rows = bars(decision, 3, 5)
    future = dict(rows[-1])
    future["open_time"] = int(decision.timestamp()*1000)
    future["close_time"] = int((decision+timedelta(minutes=5)).timestamp()*1000)-1
    selected = f1.closed_bars_at(rows+[future], decision)
    assert all(row["close_time"] <= int(decision.timestamp()*1000) for row in selected)
    assert future not in selected


def test_snapshot_is_causal_hashable_and_sop_compatible():
    decision, anchor, plan, coin, btc = fixture()
    snap = f1.build_feature_snapshot(anchor=anchor, plan=plan, coin_bars=coin, btc_bars=btc)
    f1.validate_feature_snapshot(snap)
    assert snap["schema_version"] == "1.1.0"
    assert snap["authority"]["future_data_read"] is False
    assert snap["authority"]["outcome_source_read"] is False
    assert snap["authority"]["decision_authority"] == "NONE"
    assert snap["decision"]["lane"] == "FAST"
    assert len(snap["feature_snapshot_sha256"]) == 64
    assert snap["technical_smc"]["entry_structure_tf"] == "15M"
    assert snap["technical_smc"]["precision_execution_tf"] == "5M"
    assert snap["technical_smc"]["setup_authority_tf"] == "1H"
    assert snap["sop_analysis_data_packet_v2_compatibility"]["final_magnitude_not_set"] is True
    assert snap["provenance_evidence"]["fresh_rotation_present"] is True
    flow = snap["spot_taker_flow_evidence"]
    assert flow["model"] == "BINANCE_SPOT_TAKER_FLOW_EVIDENCE_V1"
    assert flow["schema_version"] == "1.0.0"
    assert flow["symbol"] == "TESTUSDT"
    assert flow["provenance"]["decision_at"] == snap["decision"]["decision_at"]
    assert flow["provenance"]["observed_at"] == snap["decision"]["decision_at"]
    assert flow["provenance"]["closed_bar_only"] is True
    assert flow["provenance"]["future_data_read"] is False
    assert flow["decision_authority"] == "NONE"
    assert flow["new_market_request"] is False
    assert set(flow["windows"]) == {"5m", "15m", "30m", "1h"}
    assert snap["sop_analysis_data_packet_v2_compatibility"][
        "flow_positioning.spot.taker_flow_v1"
    ] == "spot_taker_flow_evidence"
    assert datetime.fromisoformat(snap["decision"]["feature_cutoff_at"].replace("Z","+00:00")) <= decision


def test_future_canonical_observation_fails_closed():
    _, anchor, plan, coin, btc = fixture()
    plan["qualification"]["liquidity"]["observed_at"] = "2026-09-25T05:01:00Z"
    try:
        f1.build_feature_snapshot(anchor=anchor, plan=plan, coin_bars=coin, btc_bars=btc)
    except ValueError as exc:
        assert "FUTURE_CAUSAL_SOURCE" in str(exc)
    else:
        raise AssertionError("future canonical source must fail closed")


def test_missing_core_timeframe_fails_closed():
    _, anchor, plan, coin, btc = fixture()
    coin["15M"] = []
    try:
        f1.build_feature_snapshot(anchor=anchor, plan=plan, coin_bars=coin, btc_bars=btc)
    except ValueError as exc:
        assert "CORE_TIMEFRAME_UNAVAILABLE" in str(exc)
    else:
        raise AssertionError("missing core timeframe must fail closed")



def test_taker_flow_uses_only_closed_5m_bars_at_decision():
    decision, anchor, plan, coin, btc = fixture()
    future = dict(coin["5M"][-1])
    future["open_time"] = int(decision.timestamp() * 1000)
    future["close_time"] = int(
        (decision + timedelta(minutes=5)).timestamp() * 1000
    ) - 1
    future["quote_volume"] = 1_000_000_000.0
    future["taker_buy_quote"] = 999_000_000.0
    coin["5M"] = coin["5M"] + [future]

    snap = f1.build_feature_snapshot(
        anchor=anchor,
        plan=plan,
        coin_bars=coin,
        btc_bars=btc,
    )
    flow = snap["spot_taker_flow_evidence"]
    source_close = datetime.fromisoformat(
        flow["provenance"]["source_bar_close"].replace("Z", "+00:00")
    )
    assert source_close <= decision
    assert flow["provenance"]["decision_at"] == anchor["decision_at"]


def test_taker_flow_identity_or_authority_drift_fails_snapshot_validation():
    _, anchor, plan, coin, btc = fixture()
    snap = f1.build_feature_snapshot(
        anchor=anchor,
        plan=plan,
        coin_bars=coin,
        btc_bars=btc,
    )

    bad_symbol = dict(snap)
    bad_symbol["spot_taker_flow_evidence"] = dict(
        snap["spot_taker_flow_evidence"]
    )
    bad_symbol["spot_taker_flow_evidence"]["symbol"] = "OTHERUSDT"
    try:
        f1.validate_feature_snapshot(bad_symbol)
    except ValueError as exc:
        assert "F1_TAKER_FLOW_SYMBOL_MISMATCH" in str(exc)
    else:
        raise AssertionError("taker-flow symbol drift must fail closed")

    bad_authority = f1.build_feature_snapshot(
        anchor=anchor,
        plan=plan,
        coin_bars=coin,
        btc_bars=btc,
    )
    bad_authority["spot_taker_flow_evidence"]["decision_authority"] = "BUY"
    try:
        f1.validate_feature_snapshot(bad_authority)
    except ValueError as exc:
        assert "TAKER_FLOW_DECISION_AUTHORITY_INVALID" in str(exc)
    else:
        raise AssertionError("taker-flow authority drift must fail closed")
