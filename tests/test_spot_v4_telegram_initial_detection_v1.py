from __future__ import annotations

import json
from pathlib import Path

from screener_v33.spot_v4 import telegram_initial_detection_v1 as d


def _observation():
    return {
        "symbol": "THETAUSDT",
        "checkpoint_price": 0.1753,
        "last_price": 0.1871,
        "checkpoint_change_24h_pct": 2.8,
        "first_discovered_at": "2026-09-11T00:17:00+00:00",
        "last_observed_at": "2026-09-11T08:47:00+00:00",
    }


def _watch_event():
    return {
        "state": "V4_WATCH",
        "symbol": "THETAUSDT",
        "generation_id": "GEN-THETA-1",
        "observed_at": "2026-09-11T08:47:00+00:00",
    }


def test_format_uses_immutable_detection_price_and_wib_seconds():
    text = d.format_initial_detection(_observation())
    assert text.startswith("🔎 DETEKSI AWAL\n\n$THETA/USDT")
    assert "Harga : 0.1753" in text
    assert "Waktu : 11-09-2026 07:17:00 WIB" in text
    assert "Perubahan 24H : +2.80%" in text
    assert "Belum signal entry." in text
    assert "0.1871" not in text


def test_one_message_per_episode_and_rescan_is_deduplicated(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    (runtime / "paper").mkdir(parents=True)
    monkeypatch.setenv("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "-100123")
    monkeypatch.setenv("TELEGRAM_THREAD_HM_INITIAL_DETECTION", "777")
    monkeypatch.setattr(d.hm, "load_env_file", lambda *args, **kwargs: None)

    calls = []

    def fake_send(token, chat, text, thread):
        calls.append((token, chat, text, thread))
        return True, "DELIVERED", 12345

    monkeypatch.setattr(d.hm, "send_message", fake_send)
    observations = {"THETAUSDT": _observation()}

    first = d.deliver_initial_detections(
        [_watch_event()], observations=observations, runtime_root=runtime
    )
    second = d.deliver_initial_detections(
        [_watch_event()], observations=observations, runtime_root=runtime
    )

    assert first["sent"] == 1
    assert second["sent"] == 0
    assert second["deduplicated"] == 1
    assert len(calls) == 1
    assert calls[0][3] == 777

    state = json.loads(
        (runtime / "paper" / "telegram_initial_detection_v1.json").read_text(encoding="utf-8")
    )
    assert len(state["sent"]) == 1


def test_armed_same_episode_does_not_create_second_notification(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    (runtime / "paper").mkdir(parents=True)
    monkeypatch.setenv("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "-100123")
    monkeypatch.setenv("TELEGRAM_THREAD_HM_INITIAL_DETECTION", "777")
    monkeypatch.setattr(d.hm, "load_env_file", lambda *args, **kwargs: None)
    calls = []
    monkeypatch.setattr(
        d.hm,
        "send_message",
        lambda *args, **kwargs: (calls.append(args) or (True, "DELIVERED", 12345)),
    )
    observations = {"THETAUSDT": _observation()}

    d.deliver_initial_detections(
        [_watch_event()], observations=observations, runtime_root=runtime
    )
    armed = dict(_watch_event(), state="V4_ARMED", observed_at="2026-09-11T09:00:00+00:00")
    result = d.deliver_initial_detections(
        [armed], observations=observations, runtime_root=runtime
    )

    assert result["sent"] == 0
    assert result["deduplicated"] == 1
    assert len(calls) == 1


def test_ready_event_never_emits_initial_detection(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    (runtime / "paper").mkdir(parents=True)
    monkeypatch.setenv("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED", "true")
    monkeypatch.setattr(d.hm, "load_env_file", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        d.hm,
        "send_message",
        lambda *args, **kwargs: (_ for _ in ()).throw(AssertionError("must not send")),
    )
    ready = dict(_watch_event(), state="V4_SHADOW_READY")
    result = d.deliver_initial_detections(
        [ready], observations={"THETAUSDT": _observation()}, runtime_root=runtime
    )
    assert result["candidates"] == 0
    assert result["sent"] == 0


def test_missing_route_is_fail_closed_and_retryable_without_marking_sent(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    (runtime / "paper").mkdir(parents=True)
    monkeypatch.setenv("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED", "true")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_SPOT_BOT_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_TOKEN", raising=False)
    monkeypatch.delenv("TELEGRAM_CHAT_ID", raising=False)
    monkeypatch.delenv("TELEGRAM_SPOT_CHAT_ID", raising=False)
    monkeypatch.setattr(d.hm, "load_env_file", lambda *args, **kwargs: None)

    result = d.deliver_initial_detections(
        [_watch_event()], observations={"THETAUSDT": _observation()}, runtime_root=runtime
    )
    assert result["failed"] == 1
    assert result["sent"] == 0
    state = json.loads(
        (runtime / "paper" / "telegram_initial_detection_v1.json").read_text(encoding="utf-8")
    )
    assert state["sent"] == {}


def test_new_episode_can_emit_again(tmp_path, monkeypatch):
    runtime = tmp_path / "runtime"
    (runtime / "paper").mkdir(parents=True)
    monkeypatch.setenv("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "-100123")
    monkeypatch.setenv("TELEGRAM_THREAD_HM_INITIAL_DETECTION", "777")
    monkeypatch.setattr(d.hm, "load_env_file", lambda *args, **kwargs: None)
    calls = []
    monkeypatch.setattr(
        d.hm,
        "send_message",
        lambda *args, **kwargs: (calls.append(args) or (True, "DELIVERED", 12000 + len(calls))),
    )

    first_obs = _observation()
    second_obs = dict(first_obs)
    second_obs["first_discovered_at"] = "2026-09-12T00:17:00+00:00"
    second_obs["checkpoint_price"] = 0.181

    d.deliver_initial_detections(
        [_watch_event()], observations={"THETAUSDT": first_obs}, runtime_root=runtime
    )
    result = d.deliver_initial_detections(
        [_watch_event()], observations={"THETAUSDT": second_obs}, runtime_root=runtime
    )

    assert result["sent"] == 1
    assert len(calls) == 2
