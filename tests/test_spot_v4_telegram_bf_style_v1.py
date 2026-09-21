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


def test_invalid_card_uses_compact_signal_id_contract_without_targets():
    decision = {
        "identity": {
            "signal_id": "MSP-FTT",
            "symbol": "FTTUSDT",
            "decision_at": "2026-09-21T04:42:26Z",
        },
        "state": {"strategy": "MACRO_SCALP_V1", "lane": "FAST"},
        "price": {"entry_reference": 0.2897},
        "risk": {"invalidation": 0.2867},
        "targets": [
            {"level": 1, "label": "TP1", "price": 0.301288, "return_pct": 4.0},
            {"level": 2, "label": "TP2", "price": 0.312876, "return_pct": 8.0},
        ],
    }
    update = {
        "monitoring": {
            "highest_tp_hit": 0,
            "state": "INVALID",
            "invalidated": True,
            "invalid_at": "2026-09-21T04:45:00Z",
            "target_hits": [],
        }
    }

    text = render_ready_lifecycle(
        decision,
        update,
        public_signal_id="BS#400435",
    )

    assert text == "\n".join(
        [
            "🔥<b>SIGNAL ID BS#400435</b>",
            "━━━━━━━━━━━━━━━━━━",
            "🛑 <b>PAPER TRADE CLOSED — INVALID</b>",
            "Symbol: <b>$FTT/USDT</b>",
            "Side: <b>LONG — SPOT</b>",
            "Strategy: <b>MACRO_SCALP_V1</b>",
            "Lane: <b>FAST</b>",
            "Entry: <code>0.2897</code>",
            "Waktu: <code>2026-09-21 11:42:26 WIB</code>",
            "SL: <code>0.2867</code> ❌ 11:45:00 WIB",
            "━━━━━━━━━━━━━━━━━━",
            "Status: <b>❌ INVALID / CLOSED</b>",
            "Mode: <b>PAPER TRADE</b>",
        ]
    )
    assert "TP1:" not in text
    assert "not reached before PAPER exit" not in text
    assert "━━━━━━━━━━━━━━━━━━\n━━━━━━━━━━━━━━━━━━" not in text
