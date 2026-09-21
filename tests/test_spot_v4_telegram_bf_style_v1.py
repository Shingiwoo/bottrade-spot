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
        "market": {
            "availability": "AVAILABLE_CAUSAL_SOURCE_JOIN",
            "btc_regime": {"value": "NEUTRAL"},
            "usdt_d_regime": {"value": "RISING"},
            "relative_strength": {"value": "WEAKER_THAN_BTC"},
        },
        "targets": [
            {"level": 1, "label": "TP1", "price": 1.04, "return_pct": 4.0},
            {"level": 2, "label": "TP2", "price": 1.10, "return_pct": 10.0},
        ],
    }


def test_ready_card_matches_bf_style_without_copy_keyboard():
    text = render_ready_lifecycle(_decision(), public_signal_id="BS#400415")
    assert text.startswith("🔥 <b>SIAP ENTRY BS#400415</b>\n━━━━━━━━━━━━━━━━━━")
    assert "📘 <b>PAPER TRADE AKTIF</b>" in text
    assert "Simbol: <b>$TEST/USDT</b>" in text
    assert "Entry: <code>1</code>" in text
    assert "Invalid / SL: <code>0.95</code>" in text
    assert "TP1: <code>1.04</code> (+4.00%)" in text
    assert "Status: <b>✅ SIAP ENTRY</b>" in text
    assert "Pasar\nBTC    : NETRAL\nUSDT.D : NAIK\nRS     : LEMAH" in text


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
    assert "TP1: <code>1.04</code> (+4.00%)\n✅ 08:35 WIB" in text
    assert "Status: <b>🟢 RUNNER AKTIF • TP1</b>" in text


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
        "market": {
            "availability": "AVAILABLE_CAUSAL_SOURCE_JOIN",
            "btc_regime": {"value": "NEUTRAL"},
            "usdt_d_regime": {"value": "RISING"},
            "relative_strength": {"value": "WEAKER_THAN_BTC"},
        },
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
            "🔥<b>ID SINYAL BS#400435</b>",
            "━━━━━━━━━━━━━━━━━━",
            "🛑 <b>PAPER TRADE DITUTUP — INVALID</b>",
            "Simbol: <b>$FTT/USDT</b>",
            "Arah: <b>LONG — SPOT</b>",
            "Strategi: <b>MACRO_SCALP_V1</b>",
            "Jalur: <b>FAST</b>",
            "Entry: <code>0.2897</code>",
            "Waktu: <code>21-09-26 | 11:42 WIB</code>",
            "Invalid / SL: <code>0.2867</code> ❌ 11:45 WIB",
            "━━━━━━━━━━━━━━━━━━",
            "Pasar",
            "BTC    : NETRAL",
            "USDT.D : NAIK",
            "RS     : LEMAH",
            "━━━━━━━━━━━━━━━━━━",
            "Status: <b>❌ INVALID / DITUTUP</b>",
            "Mode: <b>PAPER TRADE</b>",
        ]
    )
    assert "TP1:" not in text
    assert "not reached before PAPER exit" not in text
    assert "━━━━━━━━━━━━━━━━━━\n━━━━━━━━━━━━━━━━━━" not in text


def test_tp_hit_uses_second_line_and_minute_precision():
    decision = {
        "identity": {
            "signal_id": "MSP-PENGU",
            "symbol": "PENGUUSDT",
            "decision_at": "2026-09-21T09:07:48Z",
        },
        "state": {"strategy": "MACRO_SCALP_V1", "lane": "FAST"},
        "price": {"entry_reference": 0.008221},
        "risk": {"invalidation": 0.008156},
        "targets": [
            {"level": 1, "label": "TP1", "price": 0.00855, "return_pct": 4.0},
            {"level": 2, "label": "TP2", "price": 0.008844, "return_pct": 7.58},
        ],
    }
    update = {
        "monitoring": {
            "highest_tp_hit": 1,
            "state": "TP1_HIT",
            "invalidated": False,
            "target_hits": [
                {
                    "label": "TP1",
                    "hit": True,
                    "hit_at": "2026-09-21T15:00:00Z",
                }
            ],
        }
    }

    text = render_ready_lifecycle(
        decision,
        update,
        public_signal_id="BS#900000033",
    )

    assert "TP1: <code>0.00855</code> (+4.00%)\n✅ 22:00 WIB" in text
    assert "TP2: <code>0.008844</code> (+7.58%)" in text
    assert "✅ 22:00:00 WIB" not in text
    assert "Status: <b>🟢 RUNNER AKTIF • TP1</b>" in text


def test_tp_and_sl_prices_are_capped_to_entry_precision_for_two_decimal_entry():
    decision = {
        "identity": {
            "signal_id": "MSP-HIGH",
            "symbol": "TESTUSDT",
            "decision_at": "2026-09-21T09:00:00Z",
        },
        "state": {"strategy": "MACRO_SCALP_V1", "lane": "FAST"},
        "price": {"entry_reference": 147.47},
        "risk": {"invalidation": 144.931923},
        "targets": [
            {
                "level": 1,
                "label": "TP1",
                "price": 157.572846568,
                "return_pct": 6.85,
            },
            {
                "level": 2,
                "label": "TP2",
                "price": 163.999999,
                "return_pct": 11.21,
            },
        ],
    }

    text = render_ready_lifecycle(
        decision,
        public_signal_id="BS#400500",
    )

    assert "Entry: <code>147.47</code>" in text
    assert "Invalid / SL: <code>144.93</code>" in text
    assert "TP1: <code>157.57</code> (+6.85%)" in text
    assert "TP2: <code>164</code> (+11.21%)" in text
    assert "157.572846568" not in text


def test_low_price_tp_and_sl_follow_five_decimal_entry_precision():
    decision = {
        "identity": {
            "signal_id": "MSP-LOW",
            "symbol": "LOWUSDT",
            "decision_at": "2026-09-21T09:00:00Z",
        },
        "state": {"strategy": "MACRO_SCALP_V1", "lane": "FAST"},
        "price": {"entry_reference": 0.02782},
        "risk": {"invalidation": 0.02758691},
        "targets": [
            {
                "level": 1,
                "label": "TP1",
                "price": 0.02893456,
                "return_pct": 4.00,
            },
            {
                "level": 2,
                "label": "TP2",
                "price": 0.0300871,
                "return_pct": 8.15,
            },
        ],
    }

    text = render_ready_lifecycle(
        decision,
        public_signal_id="BS#400501",
    )

    assert "Entry: <code>0.02782</code>" in text
    assert "Invalid / SL: <code>0.02759</code>" in text
    assert "TP1: <code>0.02893</code> (+4.00%)" in text
    assert "TP2: <code>0.03009</code> (+8.15%)" in text


def test_entry_time_uses_compact_indonesian_date_format():
    decision = _decision()
    decision["identity"]["decision_at"] = "2026-09-21T21:06:47Z"

    text = render_ready_lifecycle(
        decision,
        public_signal_id="BS#400777",
    )

    assert "Waktu: <code>22-09-26 | 04:06 WIB</code>" in text
    assert "2026-09-22 04:06:47 WIB" not in text
    assert "Simbol:" in text
    assert "Arah:" in text
    assert "Strategi:" in text
    assert "Jalur:" in text
    assert "Invalid / SL:" in text


def test_invalid_after_tp_hits_keeps_only_reached_targets_in_indonesian():
    decision = {
        "identity": {
            "signal_id": "MSP-NIL",
            "symbol": "NILUSDT",
            "decision_at": "2026-09-21T08:13:00Z",
        },
        "state": {"strategy": "MACRO_SCALP_V1", "lane": "FAST"},
        "price": {"entry_reference": 0.06526},
        "risk": {"invalidation": 0.0644},
        "market": {
            "availability": "AVAILABLE_CAUSAL_SOURCE_JOIN",
            "btc_regime": {"value": "NEUTRAL"},
            "usdt_d_regime": {"value": "FALLING"},
            "relative_strength": {"value": "WEAKER_THAN_BTC"},
        },
        "targets": [
            {"level": 1, "label": "TP1", "price": 0.06788, "return_pct": 4.01},
            {"level": 2, "label": "TP2", "price": 0.06902, "return_pct": 5.76},
            {"level": 3, "label": "TP3", "price": 0.06976, "return_pct": 6.90},
            {"level": 4, "label": "TP4", "price": 0.07100, "return_pct": 8.80},
        ],
    }
    update = {
        "monitoring": {
            "highest_tp_hit": 3,
            "state": "INVALID",
            "invalidated": True,
            "invalid_at": "2026-09-21T11:06:00Z",
            "target_hits": [
                {
                    "level": 1,
                    "label": "TP1",
                    "hit": True,
                    "hit_at": "2026-09-21T08:24:00Z",
                },
                {
                    "level": 2,
                    "label": "TP2",
                    "hit": True,
                    "hit_at": "2026-09-21T09:28:00Z",
                },
                {
                    "level": 3,
                    "label": "TP3",
                    "hit": True,
                    "hit_at": "2026-09-21T09:51:00Z",
                },
                {
                    "level": 4,
                    "label": "TP4",
                    "hit": False,
                    "hit_at": None,
                },
            ],
        }
    }

    text = render_ready_lifecycle(
        decision,
        update,
        public_signal_id="BS#400448",
    )

    expected = "\n".join(
        [
            "🔥<b>ID SINYAL BS#400448</b>",
            "━━━━━━━━━━━━━━━━━━",
            "🛑 <b>PAPER TRADE DITUTUP — INVALID</b>",
            "Simbol: <b>$NIL/USDT</b>",
            "Arah: <b>LONG — SPOT</b>",
            "Strategi: <b>MACRO_SCALP_V1</b>",
            "Jalur: <b>FAST</b>",
            "Entry: <code>0.06526</code>",
            "Waktu: <code>21-09-26 | 15:13 WIB</code>",
            "Invalid / SL: <code>0.0644</code> ❌ 18:06 WIB",
            "━━━━━━━━━━━━━━━━━━",
            "Pasar",
            "BTC    : NETRAL",
            "USDT.D : TURUN",
            "RS     : LEMAH",
            "━━━━━━━━━━━━━━━━━━",
            "TP1: <code>0.06788</code> (+4.01%)",
            "✅ 15:24 WIB",
            "TP2: <code>0.06902</code> (+5.76%)",
            "✅ 16:28 WIB",
            "TP3: <code>0.06976</code> (+6.90%)",
            "✅ 16:51 WIB",
            "━━━━━━━━━━━━━━━━━━",
            "Status: <b>❌ INVALID / DITUTUP</b>",
            "Mode: <b>PAPER TRADE</b>",
        ]
    )
    assert text == expected
    assert "TP4:" not in text
    assert "belum tercapai" not in text


def test_market_block_translates_causal_regimes_to_indonesian():
    decision = _decision()
    text = render_ready_lifecycle(
        decision,
        public_signal_id="BS#400900",
    )

    assert "\n".join(
        [
            "Pasar",
            "BTC    : NETRAL",
            "USDT.D : NAIK",
            "RS     : LEMAH",
        ]
    ) in text


def test_market_block_reports_missing_causal_context_without_live_substitution():
    decision = _decision()
    decision.pop("market")

    text = render_ready_lifecycle(
        decision,
        public_signal_id="BS#400901",
    )

    assert "Pasar\n⚠️ Konteks kausal presisi tidak tersedia" in text
