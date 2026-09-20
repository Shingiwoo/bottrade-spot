from __future__ import annotations

from screener_v33.spot_v4 import telegram_monitoring_context_v5 as v5


def test_monitoring_context_v5_shows_detection_time_age_and_update() -> None:
    event = {
        "symbol": "VETUSDT",
        "state": "V4_WATCH",
        "observed_at": "2026-08-14T01:43:00+07:00",
        "lane": "MEDIUM",
        "strategy_family": "MOMENTUM",
    }
    observation = {
        "symbol": "VETUSDT",
        "checkpoint_price": 0.00448,
        "last_price": 0.004615,
        "last_forward_return_pct": 3.013392857,
        "first_discovered_at": "2026-08-13T19:19:00+07:00",
        "last_observed_at": "2026-08-14T01:43:00+07:00",
    }

    text = v5.format_monitoring_context(
        event,
        observation,
        hm_score=72.0,
        structure_text="MENGUAT",
        room=5.8,
        support_valid=True,
    )

    assert "🚀 PEMANTAUAN AWAL" in text
    assert "Harga : 0.00448" in text
    assert "Waktu : 13-08-2026 19:19 WIB" in text
    assert "Update: 14-08-2026 01:43 WIB" in text
    assert "Umur  : 6 jam 24 menit" in text
    assert "Lane     : MEDIUM" in text
    assert "Strategy : MOMENTUM" in text
    assert "Signal entry: BELUM" in text
    assert "Pemantauan, bukan signal entry" in text


def test_monitoring_context_v5_never_invents_missing_structure() -> None:
    text = v5.format_monitoring_context(
        {"symbol": "TESTUSDT", "state": "V4_WATCH"},
        {
            "symbol": "TESTUSDT",
            "checkpoint_price": 1.0,
            "last_price": 1.01,
            "last_forward_return_pct": 1.0,
            "first_discovered_at": "2026-09-09T10:00:00Z",
            "last_observed_at": "2026-09-09T10:05:00Z",
        },
        hm_score=60.0,
        structure_text="BELUM MATANG",
        room=None,
        support_valid=False,
    )

    assert "Struktur causal: BELUM TERSEDIA" in text
    assert "CHoCH 15M" not in text
    assert "BOS 15M" not in text


def test_monitoring_context_v5_renders_causal_structure_when_present() -> None:
    event = {
        "symbol": "TESTUSDT",
        "state": "V4_ARMED",
        "first_choch_tf": "15m",
        "first_choch_at": "2026-09-09T10:00:00Z",
        "first_bos_tf": "15m",
        "first_bos_at": "2026-09-09T10:15:00Z",
        "entry_trigger_tf": "15m",
        "entry_trigger_type": "ACCEPTANCE_RETEST",
        "entry_trigger_at": "2026-09-09T10:30:00Z",
    }
    observation = {
        "symbol": "TESTUSDT",
        "checkpoint_price": 1.0,
        "last_price": 1.02,
        "last_forward_return_pct": 2.0,
        "first_discovered_at": "2026-09-09T09:30:00Z",
        "last_observed_at": "2026-09-09T10:31:00Z",
    }

    text = v5.format_monitoring_context(
        event,
        observation,
        hm_score=75.0,
        structure_text="KUAT",
        room=6.0,
        support_valid=True,
    )

    assert "CHoCH 15M" in text
    assert "BOS 15M" in text
    assert "Trigger 15M: ACCEPTANCE RETEST" in text
    assert "MENUNGGU KONFIRMASI" in text


def test_monitoring_context_v5_is_presentation_only_contract() -> None:
    assert v5.PRESENTATION_VERSION == "SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_3"
    assert v5.PRESENTATION_CONTRACT == "INDONESIAN_SIMPLE_V5_3_MONITORING_CONTEXT"
