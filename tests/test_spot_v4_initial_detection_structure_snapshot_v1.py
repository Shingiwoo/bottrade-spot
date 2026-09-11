from datetime import UTC, datetime

from screener_v33.spot_v4 import initial_detection_structure_snapshot_v1 as s


def row(open_ms, o, h, l, c, v):
    return [open_ms, str(o), str(h), str(l), str(c), str(v), open_ms + 899999, "0", 1, "0", "0", "0"]


def test_snapshot_excludes_candle_not_closed_before_detection():
    base = 1789137000000
    rows = [
        row(base + 0*900000, 10, 11, 9, 10, 100),
        row(base + 1*900000, 10, 10.5, 8, 8.5, 120),
        row(base + 2*900000, 8.5, 9.5, 8.2, 9.2, 130),
        row(base + 3*900000, 9.2, 10.8, 9.0, 10.6, 150),
        row(base + 4*900000, 10.6, 11.2, 10.1, 10.4, 170),
        row(base + 5*900000, 10.4, 12.0, 10.3, 11.8, 200),
    ]
    detected = datetime.fromtimestamp((base + 5*900000 + 300000)/1000, tz=UTC)
    snap = s.build_snapshot_from_klines(symbol="TESTUSDT", detected_at=detected, rows=rows)
    assert snap["capture_status"] == "OK"
    assert snap["bars_used"] == 5
    assert snap["last_closed_at"] < detected.isoformat().replace("+00:00", "Z")
    assert snap["causal_cutoff_rule"] == "KLINE_CLOSE_TIME_LT_FIRST_DISCOVERED_AT"


def test_snapshot_exposes_existing_smc_and_swing_labels_without_execution_effect():
    base = 1789130000000
    prices = [
        (10,11,9,10), (10,10.5,8,8.5), (8.5,9.6,8.2,9.2),
        (9.2,9.4,7.7,8.0), (8.0,10.2,7.9,9.9), (9.9,10.0,8.8,9.0),
        (9.0,10.8,8.9,10.6), (10.6,10.7,9.5,9.8), (9.8,11.5,9.7,11.3),
    ]
    rows=[row(base+i*900000,*p,100+i*10) for i,p in enumerate(prices)]
    detected=datetime.fromtimestamp((base+len(rows)*900000+1)/1000,tz=UTC)
    snap=s.build_snapshot_from_klines(symbol="TESTUSDT",detected_at=detected,rows=rows)
    assert snap["capture_status"] == "OK"
    assert isinstance(snap["swing_sequence_labels"], list)
    assert snap["execution_effect"] == "NONE"
    assert snap["ready_mutation"] is False
    assert snap["strategy_mutation"] is False
    assert snap["live_order_change"] is False
