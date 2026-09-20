from screener_v33.spot_v4.telegram_monitoring_context_v5 import (
    PRESENTATION_VERSION,
    format_monitoring_context,
)


def _render(event_overrides=None, observation_overrides=None):
    event = {
        "symbol": "COTIUSDT",
        "state": "V4_WATCH",
        "observed_at": "2026-09-09T13:03:00Z",
    }
    event.update(event_overrides or {})
    observation = {
        "symbol": "COTIUSDT",
        "checkpoint_price": 0.0177,
        "first_discovered_at": "2026-09-08T12:18:00Z",
        "last_price": 0.01862,
        "last_forward_return_pct": 1.80,
        "last_observed_at": "2026-09-09T13:03:00Z",
    }
    observation.update(observation_overrides or {})
    return format_monitoring_context(
        event,
        observation,
        hm_score=35.0,
        structure_text="BELUM MATANG",
        room=None,
        support_valid=False,
    )


def test_current_v5_3_uses_checkpoint_to_last_price_for_move():
    text = _render()
    assert PRESENTATION_VERSION == "SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_3"
    assert "Move  : +5.20%" in text
    assert "Move  : +1.80%" not in text


def test_v5_1_uses_unambiguous_indonesian_age_units():
    text = _render()
    assert "Umur  : 1 hari 0 jam 45 menit" in text


def test_v5_1_hides_incomplete_or_future_trigger_provenance():
    text = _render({"trigger_at": "2026-09-09T13:09:00Z"})
    assert "Trigger -: TRIGGER" not in text
    assert "Struktur causal: BELUM TERSEDIA" in text


def test_v5_1_renders_complete_causal_trigger_not_after_snapshot():
    text = _render({
        "entry_trigger_tf": "15m",
        "entry_trigger_type": "V4_CONTINUATION_ACCEPTANCE",
        "entry_trigger_at": "2026-09-09T12:59:00Z",
    })
    assert "Trigger 15M: V4 CONTINUATION ACCEPTANCE • 09-09-2026 19:59 WIB" in text


def test_v5_1_hides_future_choch_even_when_tf_exists():
    text = _render({
        "first_choch_tf": "15m",
        "first_choch_at": "2026-09-09T13:04:00Z",
    })
    assert "CHoCH" not in text
    assert "Struktur causal: BELUM TERSEDIA" in text
