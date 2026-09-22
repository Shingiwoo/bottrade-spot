from __future__ import annotations

from pathlib import Path

from screener_v33.spot_v4 import telegram_delivery_queue as q


def _observation(symbol: str) -> dict:
    return {
        "symbol": symbol,
        "checkpoint_price": 1.0,
        "last_price": 1.01,
        "last_forward_return_pct": 1.0,
        "checkpoint_change_24h_pct": 1.0,
        "first_discovered_at": "2026-08-20T10:00:00+00:00",
        "last_observed_at": "2026-08-20T10:05:00+00:00",
    }


def _event(symbol: str, state: str, ordinal: int = 1) -> dict:
    row = {
        "event": "V4_STAGE_CHANGE",
        "state": state,
        "symbol": symbol,
        "generation_id": f"GEN-{symbol}-{ordinal}",
        "observed_at": f"2026-08-20T10:{ordinal:02d}:00+00:00",
        "fingerprint": f"FP-{symbol}-{state}-{ordinal}",
        "blockers": [],
    }
    if state == "V4_SHADOW_READY":
        row.update({
            "trigger_at": f"2026-08-20T10:{ordinal:02d}:00+00:00",
            "entry_reference": 1.0,
            "entry_zone": [0.99, 1.01],
            "invalid_below": 0.95,
            "tp1": 1.08,
            "targets": [{"price": 1.08}],
        })
    return row


def _install_state_mocks(monkeypatch, symbols: list[str]):
    state: dict = {}
    monkeypatch.setattr(q.hm, "load_state", lambda _path: state)
    monkeypatch.setattr(q.hm, "save_state", lambda payload, _path: state.update(payload))
    monkeypatch.setattr(
        q.presentation,
        "load_observations",
        lambda _root: {symbol: _observation(symbol) for symbol in symbols},
    )
    return state


def test_overflow_is_queued_and_drained_on_later_cycle(tmp_path, monkeypatch):
    symbols = [f"C{i}USDT" for i in range(7)]
    state = _install_state_mocks(monkeypatch, symbols)
    calls = []
    monkeypatch.setattr(
        q.hm,
        "_upsert_message",
        lambda **kwargs: (calls.append(kwargs) or ("SENT", "DELIVERED", "slot")),
    )
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "5")

    first = q.deliver_stage_events(
        [_event(symbol, "V4_WATCH", i + 1) for i, symbol in enumerate(symbols)],
        runtime_root=tmp_path,
    )
    assert first["attempted"] == 5
    assert first["sent"] == 5
    assert first["queued_after"] == 2
    assert len(state[q.QUEUE_STATE_KEY]) == 2

    second = q.deliver_stage_events([], runtime_root=tmp_path)
    assert second["attempted"] == 2
    assert second["sent"] == 2
    assert second["queued_after"] == 0
    assert len(calls) == 7


def test_ready_is_prioritized_ahead_of_watch_backlog(tmp_path, monkeypatch):
    symbols = ["AUSDT", "BUSDT", "CUSDT", "DUSDT"]
    _install_state_mocks(monkeypatch, symbols)
    calls = []
    monkeypatch.setattr(
        q.hm,
        "_upsert_message",
        lambda **kwargs: (calls.append(kwargs) or ("SENT", "DELIVERED", "slot")),
    )
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "1")

    result = q.deliver_stage_events(
        [
            _event("AUSDT", "V4_WATCH", 1),
            _event("BUSDT", "V4_WATCH", 2),
            _event("CUSDT", "V4_WATCH", 3),
            _event("DUSDT", "V4_SHADOW_READY", 4),
        ],
        runtime_root=tmp_path,
        signal_id_factory=lambda *_args: "SIG-READY",
    )
    assert result["attempted"] == 1
    assert calls[0]["family"] == "HM_SMC_CONFIRMED"
    assert result["queued_after"] == 3


def test_error_and_debounce_remain_pending_until_consumed(tmp_path, monkeypatch):
    state = _install_state_mocks(monkeypatch, ["TUTUSDT"])
    actions = iter([
        ("ERROR", "ROUTE_DOWN", "slot"),
        ("DEBOUNCED", "EDIT_MIN_INTERVAL", "slot"),
        ("EDITED", "OK", "slot"),
    ])
    monkeypatch.setattr(q.hm, "_upsert_message", lambda **_kwargs: next(actions))
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "5")

    first = q.deliver_stage_events(
        [_event("TUTUSDT", "V4_ARMED", 1)],
        runtime_root=tmp_path,
    )
    assert first["failed"] == 1
    assert first["queued_after"] == 1

    second = q.deliver_stage_events([], runtime_root=tmp_path)
    assert second["debounced"] == 1
    assert second["queued_after"] == 1

    third = q.deliver_stage_events([], runtime_root=tmp_path)
    assert third["edited"] == 1
    assert third["queued_after"] == 0
    assert state[q.QUEUE_STATE_KEY] == {}


def test_disabled_delivery_still_persists_event_for_reenable(tmp_path, monkeypatch):
    _install_state_mocks(monkeypatch, ["TUTUSDT"])
    calls = []
    monkeypatch.setattr(
        q.hm,
        "_upsert_message",
        lambda **kwargs: (calls.append(kwargs) or ("SENT", "OK", "slot")),
    )
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "false")

    disabled = q.deliver_stage_events(
        [_event("TUTUSDT", "V4_SHADOW_READY", 1)],
        runtime_root=tmp_path,
        signal_id_factory=lambda *_args: "SIG-1",
    )
    assert disabled["attempted"] == 0
    assert disabled["ready_pending_count"] == 1
    assert calls == []

    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    enabled = q.deliver_stage_events(
        [],
        runtime_root=tmp_path,
        signal_id_factory=lambda *_args: "SIG-1",
    )
    assert enabled["sent"] == 1
    assert enabled["queued_after"] == 0


def test_new_ready_supersedes_undelivered_early_for_same_symbol(tmp_path, monkeypatch):
    state = _install_state_mocks(monkeypatch, ["TUTUSDT"])
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "0")

    early = q.deliver_stage_events(
        [_event("TUTUSDT", "V4_WATCH", 1)],
        runtime_root=tmp_path,
    )
    assert early["queued_after"] == 1

    ready = q.deliver_stage_events(
        [_event("TUTUSDT", "V4_SHADOW_READY", 2)],
        runtime_root=tmp_path,
        signal_id_factory=lambda *_args: "SIG-2",
    )
    assert ready["superseded_early"] == 1
    assert ready["queued_after"] == 1
    only = next(iter(state[q.QUEUE_STATE_KEY].values()))
    assert only["event"]["state"] == "V4_SHADOW_READY"


def test_duplicate_event_does_not_grow_queue(tmp_path, monkeypatch):
    _install_state_mocks(monkeypatch, ["TUTUSDT"])
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "0")
    event = _event("TUTUSDT", "V4_WATCH", 1)

    first = q.deliver_stage_events([event], runtime_root=tmp_path)
    second = q.deliver_stage_events([event], runtime_root=tmp_path)
    assert first["queued_after"] == 1
    assert second["newly_queued"] == 0
    assert second["duplicate_queued"] == 1
    assert second["queued_after"] == 1


def test_ready_queue_respects_existing_public_episode_owner(tmp_path, monkeypatch):
    state = _install_state_mocks(monkeypatch, ["RENDERUSDT"])
    calls = []
    monkeypatch.setattr(
        q.hm,
        "_upsert_message",
        lambda **kwargs: (calls.append(kwargs) or ("SENT", "DELIVERED", "slot")),
    )
    monkeypatch.setattr(
        q,
        "active_public_owner_for_stage_event",
        lambda **_kwargs: (
            "MSP-959988e2c296b39d23e9fc43",
            {
                "symbol": "RENDERUSDT",
                "public_signal_id": "BS#400477",
                "entry_message_id": 17805,
            },
        ),
    )
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_ENABLED", "true")
    monkeypatch.setenv("SPOT_V4_SHADOW_TELEGRAM_MAX_SENDS_PER_CYCLE", "5")

    result = q.deliver_stage_events(
        [_event("RENDERUSDT", "V4_SHADOW_READY", 1)],
        runtime_root=tmp_path,
        signal_id_factory=lambda *_args: "V4R1-0f8478b136c3c8f4af",
    )

    assert result["attempted"] == 1
    assert result["sent"] == 0
    assert result["deduplicated"] == 1
    assert result["public_episode_suppressed"] == 1
    assert result["queued_after"] == 0
    assert state[q.QUEUE_STATE_KEY] == {}
    assert calls == []
