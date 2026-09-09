from screener_v33.spot_v4.early_tracker_universe_bridge_shadow_v1 import select_shadow_candidates


def test_selects_universe_gap_without_mutation():
    rows = [{
        "symbol": "IOSTUSDT",
        "checkpoint_at": "2026-09-08T14:18:00+00:00",
        "checkpoint_price": 0.000894,
        "last_price": 0.001167,
    }]
    out = select_shadow_candidates(
        rows,
        evaluated_symbols={"BTCUSDT"},
        decision_at="2026-09-09T08:00:00+00:00",
        max_age_hours=36,
    )
    assert len(out) == 1
    row = out[0]
    assert row["symbol"] == "IOSTUSDT"
    assert row["shadow_only"] is True
    assert row["strategy_mutation"] is False
    assert row["ready_mutation"] is False
    assert row["live_order_change"] is False
    assert row["move_from_detection_pct"] > 30


def test_existing_evaluated_symbol_is_not_selected():
    rows = [{"symbol": "IOSTUSDT", "checkpoint_at": "2026-09-09T07:00:00+00:00"}]
    out = select_shadow_candidates(
        rows,
        evaluated_symbols={"IOSTUSDT"},
        decision_at="2026-09-09T08:00:00+00:00",
    )
    assert out == []
