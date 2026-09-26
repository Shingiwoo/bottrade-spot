from datetime import datetime, timedelta, timezone

from screener_v33.spot_v4.micro_sonar_observer_v1 import build_snapshot, fetch_live_rolling_1m


NOW = datetime(2026, 9, 26, 9, 40, tzinfo=timezone.utc)


def row(symbol: str, change: float, volume: float, price: float = 1.0) -> dict:
    return {
        "symbol": symbol,
        "lastPrice": str(price),
        "priceChangePercent": str(change),
        "quoteVolume": str(volume),
    }


def test_micro_observer_builds_1m_velocity_and_5m_persistence_without_authority():
    state = None
    snapshots = []
    for index, volume in enumerate((100.0, 100.0, 100.0, 300.0)):
        payload = {
            "AAAUSDT": row("AAAUSDT", 1.2, volume, 1.0 + index * 0.01),
            "BBBUSDT": row("BBBUSDT", -0.2, 100.0, 1.0),
        }
        snapshot, state = build_snapshot(
            payload,
            prior_state=state,
            observed_at=NOW + timedelta(minutes=index),
        )
        snapshots.append(snapshot)

    aaa = next(x for x in snapshots[-1]["rows"] if x["symbol"] == "AAAUSDT")
    assert aaa["rank_1m"] == 1
    assert aaa["volume_ratio_vs_prior_median"] == 3.0
    assert aaa["persistence_5m"]["persistent_up"] is True
    assert "PRICE_VELOCITY_TOP_RANK" in aaa["evidence_flags"]
    assert "PRICE_VELOCITY_GTE_1PCT" in aaa["evidence_flags"]
    assert "RELATIVE_VOLUME_GTE_2X" in aaa["evidence_flags"]
    assert "PERSISTENCE_UP_5M" in aaa["evidence_flags"]
    assert aaa["micro_state"] == "EARLY_ARMED"
    assert aaa["buy_sell_imbalance"] is None
    assert aaa["buy_sell_imbalance_status"] == "DEFERRED_DETECTED_SYMBOL_FAST_QUALIFICATION"
    assert aaa["decision_authority"] == "NONE"
    assert aaa["changes_admission"] is False
    assert aaa["ready_mutation"] is False


def test_micro_observer_detects_rank_acceleration_across_cycles():
    first = {
        f"C{i:02d}USDT": row(f"C{i:02d}USDT", float(30 - i), 100.0)
        for i in range(1, 26)
    }
    first["AAAUSDT"] = row("AAAUSDT", -10.0, 100.0)
    _, state = build_snapshot(first, observed_at=NOW)

    second = {
        f"C{i:02d}USDT": row(f"C{i:02d}USDT", float(30 - i), 100.0)
        for i in range(1, 26)
    }
    second["AAAUSDT"] = row("AAAUSDT", 50.0, 100.0)
    snapshot, _ = build_snapshot(
        second,
        prior_state=state,
        observed_at=NOW + timedelta(minutes=1),
    )
    aaa = next(x for x in snapshot["rows"] if x["symbol"] == "AAAUSDT")
    assert aaa["rank_1m"] == 1
    assert aaa["prior_rank_1m"] >= 20
    assert aaa["rank_delta_1m"] >= 20
    assert "RANK_ACCELERATION_1M" in aaa["evidence_flags"]
    assert aaa["micro_state"] in {"BUILDING", "EARLY_ARMED"}


def test_micro_observer_history_is_bounded():
    state = None
    for index in range(25):
        _, state = build_snapshot(
            {"AAAUSDT": row("AAAUSDT", 0.1, 100.0, 1.0 + index * 0.001)},
            prior_state=state,
            observed_at=NOW + timedelta(minutes=index),
        )
    assert len(state["symbols"]["AAAUSDT"]["history"]) == 20


def test_live_fetch_is_lightweight_and_defers_deep_symbol_requests():
    class FakeClient:
        def __init__(self):
            self.calls = []

        def get_all_tickers(self, quote):
            self.calls.append(("all", quote))
            return [
                {"symbol": "AAAUSDT"},
                {"symbol": "BBBUSDT"},
            ]

        def get_rolling_tickers(self, symbols, window):
            self.calls.append(("rolling", tuple(symbols), window))
            return {
                symbol: row(symbol, 0.1, 100.0)
                for symbol in symbols
            }

    client = FakeClient()
    rolling, telemetry = fetch_live_rolling_1m(client)
    assert set(rolling) == {"AAAUSDT", "BBBUSDT"}
    assert client.calls == [
        ("all", "USDT"),
        ("rolling", ("AAAUSDT", "BBBUSDT"), "1m"),
    ]
    assert telemetry["deep_symbol_fetch_count"] == 0
    assert telemetry["decision_authority"] == "NONE"
