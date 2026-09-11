from decimal import Decimal

from screener_v33.spot_v4.multi_strategy_paper import normalize_long_signal_geometry
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import (
    format_invalid_entry_from_original,
    format_signal_entry,
    format_signal_update,
)


def test_xec_tick_normalization_and_telegram_lifecycle_parity():
    tick = "0.00000001"
    raw_targets = [
        7.6908e-06, 8.0068e-06, 8.0881e-06, 8.4116e-06, 8.7481e-06,
        9.1855e-06, 9.6448e-06, 1.02235e-05, 1.09391e-05, 1.18142e-05,
    ]
    normalized = normalize_long_signal_geometry(
        entry=7.54e-06,
        invalid=7.5086e-06,
        targets=[{"price": price, "label": f"TP{i}", "level": i} for i, price in enumerate(raw_targets, 1)],
        tick_size=tick,
    )
    expected = [
        "0.00000769", "0.00000800", "0.00000808", "0.00000841", "0.00000874",
        "0.00000918", "0.00000964", "0.00001022", "0.00001093", "0.00001181",
    ]
    unit = Decimal(tick)
    assert Decimal(str(normalized["entry_reference"])) % unit == 0
    assert Decimal(str(normalized["invalid_below"])) % unit == 0
    assert all(Decimal(str(row["price"])) % unit == 0 for row in normalized["targets"])

    signal = {
        "signal_id": "MSP-XEC-REGRESSION",
        "symbol": "XECUSDT",
        "strategy_id": "MACRO_SCALP_V1",
        "state": "OPEN",
        "entry_reference": normalized["entry_reference"],
        "invalid_below": normalized["invalid_below"],
        "targets": normalized["targets"],
        "highest_tp_hit": 0,
        "first_hit_at": {},
        "provenance": {"price_tick_size": tick},
    }
    entry = format_signal_entry(signal, rendered_at="2026-09-11T07:00:00Z")
    assert entry.startswith("🔥 SIAP ENTRY #MSP-XEC-REGRESSION")
    assert "Entry: 0.00000754" in entry
    assert "Invalid / SL: 0.00000750" in entry
    for i, price in enumerate(expected, 1):
        assert f"TP{i}: {price}" in entry
    assert "e-" not in entry.lower()

    update_signal = dict(signal)
    update_signal["highest_tp_hit"] = 1
    update_signal["first_hit_at"] = {"TP1": "2026-09-11T07:01:00Z"}
    update = format_signal_update(update_signal, rendered_at="2026-09-11T07:02:00Z")
    assert update.startswith("🔥 UPDATE SIGNAL #MSP-XEC-REGRESSION")
    assert "TP1: 0.00000769 ✅" in update

    invalid = dict(signal)
    invalid["state"] = "INVALID"
    invalid["invalid_at"] = "2026-09-11T07:03:00Z"
    closed = format_invalid_entry_from_original(entry, invalid, rendered_at="2026-09-11T07:04:00Z")
    assert "Status: ❌ INVALID / CLOSED" in closed
    assert "Status: ✅ READY" not in closed
