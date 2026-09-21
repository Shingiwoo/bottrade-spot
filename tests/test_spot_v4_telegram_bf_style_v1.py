from __future__ import annotations

from screener_v33.spot_v4.telegram_presentation_v2 import render_ready_lifecycle


def _decision():
    return {
        "identity": {
            "signal_id": "MSP-X",
            "symbol": "TESTUSDT",
            "decision_at": "2026-09-21T01:00:00Z",
        },
        "state": {"strategy": "FAST_MOMENTUM", "lane": "FAST"},
        "price": {"entry_reference": 1.0},
        "risk": {"invalidation": 0.95},
        "targets": [
            {"level": 1, "label": "TP1", "price": 1.04, "return_pct": 4.0},
            {"level": 2, "label": "TP2", "price": 1.10, "return_pct": 10.0},
        ],
    }


def test_ready_card_matches_bf_style_without_copy_keyboard():
    text = render_ready_lifecycle(_decision(), public_signal_id="BS#400415")
    assert text.startswith("🔥 <b>SIAP ENTRY BS#400415</b>\n━━━━━━━━━━━━━━━━━━")
    assert "📘 <b>PAPER TRADE ACTIVE</b>" in text
    assert "Symbol: <b>$TEST/USDT</b>" in text
    assert "Entry: <code>1</code>" in text
    assert "SL: <code>0.95</code>" in text
    assert "TP1: <code>1.04</code> (+4.00%)" in text
    assert "Status: <b>✅ READY</b>" in text
    assert "Market\n" not in text


def test_lifecycle_update_stays_single_card_and_marks_hit():
    update = {
        "monitoring": {
            "highest_tp_hit": 1,
            "state": "TP1_HIT",
            "target_hits": [
                {
                    "label": "TP1",
                    "hit": True,
                    "hit_at": "2026-09-21T01:35:00Z",
                }
            ],
        }
    }
    text = render_ready_lifecycle(
        _decision(),
        update,
        public_signal_id="BS#400415",
    )
    assert "TP1: <code>1.04</code> (+4.00%) ✅ 08:35:00 WIB" in text
    assert "Status: <b>🟢 RUNNER ACTIVE • TP1</b>" in text
