from __future__ import annotations

from pathlib import Path

from screener_v33.spot_v4 import telegram_presentation as p


def observation():
    return {
        "symbol": "TUTUSDT",
        "checkpoint_price": 0.02879,
        "last_price": 0.02931,
        "last_forward_return_pct": 1.8062,
        "checkpoint_change_24h_pct": 4.2,
        "checkpoint_quote_volume_usdt": 2_000_000,
        "first_discovered_at": "2026-08-13T08:10:00+00:00",
        "last_observed_at": "2026-08-13T08:15:00+00:00",
    }


def test_v4_watch_reuses_exact_simple_indonesian_contract():
    rendered = p.build_presentation_event(
        {
            "state": "V4_WATCH",
            "symbol": "TUTUSDT",
            "generation_id": "GEN-1",
            "observed_at": "2026-08-13T08:15:00+00:00",
            "blockers": ["PERSISTENT_ACCEPTANCE_NOT_YET_CONFIRMED"],
        },
        observations={"TUTUSDT": observation()},
    )
    assert rendered.family == "HM_EARLY_WATCH"
    assert rendered.text.startswith("🚀 PEMANTAUAN AWAL\n\n$TUT/USDT\nStatus: 🔵 MENUNGGU TRIGGER")
    assert "Harga deteksi : 0.02879" in rendered.text
    assert "Harga sekarang: 0.02931" in rendered.text
    assert "Move saat ini : +1.81%" in rendered.text
    assert "Signal entry: BELUM" in rendered.text
    for forbidden in p.FORBIDDEN_EARLY_USER_TOKENS:
        assert forbidden not in rendered.text


def test_v4_armed_keeps_waiting_confirmation_label_without_internal_generation_text():
    rendered = p.build_presentation_event(
        {
            "state": "V4_ARMED",
            "symbol": "TUTUSDT",
            "generation_id": "GEN-2",
            "observed_at": "2026-08-13T08:20:00+00:00",
            "blockers": ["ROOM_REVALIDATION_REQUIRED"],
        },
        observations={"TUTUSDT": observation()},
    )
    assert rendered.text.startswith("🚀 PEMANTAUAN AWAL")
    assert "Status: 🟠 MENUNGGU KONFIRMASI" in rendered.text
    assert "Generation:" not in rendered.text
    assert "Version:" not in rendered.text
    assert "paper signal owner aktif" not in rendered.text


def test_v4_ready_uses_siap_entry_contract_and_not_rc1_debug_template():
    rendered = p.build_presentation_event(
        {
            "state": "V4_SHADOW_READY",
            "symbol": "TUTUSDT",
            "generation_id": "GEN-3",
            "trigger_at": "2026-08-13T08:25:00+00:00",
            "entry_reference": 0.03000,
            "entry_zone": [0.0299, 0.0301],
            "invalid_below": 0.0290,
            "tp1": 0.0322,
            "targets": [{"price": 0.0322}],
            "blockers": [],
        },
        observations={"TUTUSDT": observation()},
        signal_id_factory=lambda symbol, generation, ready: "V4R1-TEST123",
    )
    assert rendered.family == "HM_SMC_CONFIRMED"
    assert rendered.text.startswith("🔥 SIAP ENTRY #V4R1-TEST123\n\n$TUT/USDT\nLONG — SPOT")
    assert "Entry: 0.0299 – 0.0301" in rendered.text
    assert "Invalid / SL: 0.029" in rendered.text
    assert "TP1: 0.0322" in rendered.text
    assert "Trigger TF: 15m" in rendered.text
    assert "Trigger: V4_CONTINUATION_ACCEPTANCE" in rendered.text
    assert "Trigger closed: 2026-08-13 15:25:00.000 WIB" in rendered.text
    assert "+00:00" not in rendered.text
    assert "Status: ✅ READY" in rendered.text
    assert "Mode: PAPER TRADE" in rendered.text
    assert "V4 RC1 PAPER READY" not in rendered.text
    assert "paper signal owner aktif" not in rendered.text


def test_trigger_closed_crosses_calendar_date_in_wib_without_mutating_source_semantics():
    event = {
        "state": "V4_SHADOW_READY",
        "symbol": "TUTUSDT",
        "generation_id": "GEN-4",
        "trigger_at": "2026-09-04T20:49:59.999000+00:00",
        "entry_reference": 0.03000,
        "entry_zone": [0.0299, 0.0301],
        "invalid_below": 0.0290,
        "tp1": 0.0322,
        "targets": [{"price": 0.0322}],
        "blockers": [],
    }
    rendered = p.build_presentation_event(
        event,
        observations={"TUTUSDT": observation()},
        signal_id_factory=lambda symbol, generation, ready: "V4R1-WIBTEST",
    )
    assert event["trigger_at"] == "2026-09-04T20:49:59.999000+00:00"
    assert "Trigger closed: 2026-09-05 03:49:59.999 WIB" in rendered.text
    assert "+00:00" not in rendered.text


def test_contract_constants_are_the_previously_approved_versions():
    p.assert_canonical_contract()
    assert p.PRESENTATION_VERSION == "HM_TELEGRAM_INDONESIAN_SIMPLE_V4"
    assert p.STRICT_FIREWALL_VERSION == "HM_TELEGRAM_STRICT_SIMPLE_V5_R1"
    assert p.PRESENTATION_CONTRACT == "INDONESIAN_SIMPLE_V4_WITH_STRICT_FIREWALL_V5_R1"
    assert p.TELEGRAM_TIMEZONE == "Asia/Jakarta"


def test_delivery_state_is_runtime_local_and_uses_canonical_upsert(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    (runtime / "paper").mkdir(parents=True)
    monkeypatch.setattr(p, "load_observations", lambda root: {"TUTUSDT": observation()})
    calls = []
    monkeypatch.setattr(
        p.hm,
        "_upsert_message",
        lambda **kwargs: (calls.append(kwargs) or ("SENT", "DELIVERED", "slot")),
    )
    monkeypatch.setattr(p.hm, "save_state", lambda state, path: path.write_text("{}\n", encoding="utf-8"))
    monkeypatch.setattr(p.hm, "load_state", lambda path: {})
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "5")

    result = p.deliver_stage_events(
        [{"state": "V4_ARMED", "symbol": "TUTUSDT", "generation_id": "GEN-2", "observed_at": "2026-08-13T08:20:00+00:00"}],
        runtime_root=runtime,
    )
    assert result["sent"] == 1
    assert result["failed"] == 0
    assert result["presentation_contract"] == p.PRESENTATION_CONTRACT
    assert calls[0]["family"] == "HM_EARLY_WATCH"
    assert calls[0]["message_factory"](99).startswith("🚀 PEMANTAUAN AWAL")
    assert (runtime / "paper" / "telegram_delivery_v4.json").is_file()
