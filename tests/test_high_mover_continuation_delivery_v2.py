from __future__ import annotations

import json
from pathlib import Path

import pytest

from screener_v33.high_mover_continuation import (
    DELIVERY_POLICY,
    ContinuationDecision,
    assess_notification_actionability,
    process_continuation_cycle,
)


def _obs(symbol: str, *, current: float = 10.0, peak: float = 12.0, armed_history: bool = True) -> dict:
    return {
        "observation_id": f"{symbol}:obs",
        "symbol": symbol,
        "checkpoint_at": "2026-08-05T10:00:00+00:00",
        "checkpoint_price": 1.0,
        "checkpoint_change_24h_pct": 3.0,
        "checkpoint_quote_volume_usdt": 2_000_000,
        "checkpoint_stage": "DISCOVERY",
        "first_discovered_at": "2026-08-05T10:05:00+00:00",
        "first_watch_at": "2026-08-05T10:20:00+00:00" if armed_history else None,
        "first_armed_at": "2026-08-05T10:30:00+00:00" if armed_history else None,
        "first_ready_at": None,
        "first_4pct_at": "2026-08-05T11:00:00+00:00",
        "max_forward_return_pct": peak,
        "min_forward_return_pct": -1.0,
        "last_observed_at": "2026-08-07T10:00:00+00:00",
        "last_price": 1.0 + current / 100.0,
        "last_forward_return_pct": current,
        "gainer_diagnostic_member": True,
    }


def _decision(score: float = 90.0, stage: str = "CONTINUATION_ARMED") -> ContinuationDecision:
    return ContinuationDecision(True, score, "EARLY_CONTINUATION", stage, ("TEST",))


def _shadow(tmp_path: Path, symbols: list[str], statuses: dict[str, str] | None = None) -> tuple[Path, Path, Path]:
    shadow = tmp_path / "shadow"
    run_dir = shadow / "run_20260807T100000Z"
    run_dir.mkdir(parents=True)
    (shadow / "runs.jsonl").write_text(json.dumps({"exit_code": 0, "output_dir": str(run_dir)}) + "\n", encoding="utf-8")
    status_map = statuses or {symbol: "ARMED" for symbol in symbols}
    (run_dir / "hasil_screener_v3_3.json").write_text(
        json.dumps([{"symbol": symbol, "status": status_map.get(symbol, "DISCOVERY")} for symbol in symbols]),
        encoding="utf-8",
    )
    active = {f"{symbol}:obs": _obs(symbol) for symbol in symbols}
    tracker = shadow / "forward_high_mover_v3335.json"
    tracker.write_text(json.dumps({"active": active}), encoding="utf-8")
    return shadow, tracker, run_dir


def _set_telegram_env(monkeypatch: pytest.MonkeyPatch, enabled: bool) -> None:
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_ENABLED", "1")
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_TELEGRAM_ENABLED", "1" if enabled else "0")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:abc")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "-1001")
    monkeypatch.setenv("TELEGRAM_THREAD_HM_EARLY_WATCH", "282")
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_MIN_REQUEST_INTERVAL_SECONDS", "0")


def test_actionability_requires_current_stage(monkeypatch: pytest.MonkeyPatch):
    obs = _obs("AAAUSDT")
    assert assess_notification_actionability(obs, {"status": "DISCOVERY"}, _decision()).actionable is False
    armed = assess_notification_actionability(obs, {"status": "ARMED"}, _decision())
    assert armed.actionable is True
    assert armed.level == 2
    assert armed.label == "CONTINUATION_ARMED"


def test_watch_requires_higher_quality_threshold(monkeypatch: pytest.MonkeyPatch):
    obs = _obs("AAAUSDT")
    low = assess_notification_actionability(obs, {"status": "WAIT_TRIGGER"}, _decision(score=80, stage="CONTINUATION_WATCH"))
    high = assess_notification_actionability(obs, {"status": "WAIT_TRIGGER"}, _decision(score=90, stage="CONTINUATION_WATCH"))
    assert low.actionable is False
    assert high.actionable is True
    assert high.level == 1


def test_chase_is_track_only_even_when_armed():
    obs = _obs("AAAUSDT")
    obs["latest_primary_blocker"] = "SEVERE_CHASE"
    result = assess_notification_actionability(obs, {"status": "ARMED"}, _decision())
    assert result.actionable is False
    assert result.level == 0


def test_policy_migration_bootstraps_without_send(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    shadow, tracker, _ = _shadow(tmp_path, ["AAAUSDT"])
    _set_telegram_env(monkeypatch, True)
    calls = []
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: calls.append(args) or (True, "DELIVERED", 1, 0))
    state = tmp_path / "state.json"
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=tmp_path / "lib.jsonl")
    assert result["eligible"] == 1
    assert result["actionable"] == 1
    assert result["sent"] == 0
    assert result["reason"] == "DELIVERY_POLICY_BOOTSTRAPPED_NO_SEND"
    assert calls == []
    payload = json.loads(state.read_text())
    assert payload["delivery_policy"] == DELIVERY_POLICY


def test_tracking_disabled_advances_baseline_and_enable_does_not_backfill(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    shadow, tracker, _ = _shadow(tmp_path, ["AAAUSDT"])
    state = tmp_path / "state.json"
    lib = tmp_path / "lib.jsonl"
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    _set_telegram_env(monkeypatch, True)
    calls = []
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: calls.append(args) or (True, "DELIVERED", 1, 0))
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    assert result["sent"] == 0
    assert result["queue_depth"] == 0
    assert calls == []


def test_watch_to_armed_transition_sends_new_alert(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    shadow, tracker, run_dir = _shadow(tmp_path, ["AAAUSDT"], {"AAAUSDT": "WAIT_TRIGGER"})
    state = tmp_path / "state.json"
    lib = tmp_path / "lib.jsonl"
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    (run_dir / "hasil_screener_v3_3.json").write_text(json.dumps([{"symbol": "AAAUSDT", "status": "ARMED"}]), encoding="utf-8")
    _set_telegram_env(monkeypatch, True)
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: (True, "DELIVERED", 55, 0))
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    assert result["sent"] == 1
    assert result["queue_depth"] == 0


def test_new_send_cap_keeps_remaining_queue(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    symbols = [f"T{i}USDT" for i in range(5)]
    shadow, tracker, run_dir = _shadow(tmp_path, symbols, {symbol: "DISCOVERY" for symbol in symbols})
    state = tmp_path / "state.json"
    lib = tmp_path / "lib.jsonl"
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    (run_dir / "hasil_screener_v3_3.json").write_text(json.dumps([{"symbol": symbol, "status": "ARMED"} for symbol in symbols]), encoding="utf-8")
    _set_telegram_env(monkeypatch, True)
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_MAX_NEW_SEND_PER_CYCLE", "3")
    counter = {"n": 0}
    def fake_send(*args, **kwargs):
        counter["n"] += 1
        return True, "DELIVERED", 100 + counter["n"], 0
    monkeypatch.setattr(mod, "_send", fake_send)
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    assert result["sent"] == 3
    assert result["queue_depth"] == 2
    assert counter["n"] == 3


def test_429_stops_cycle_and_sets_cooldown(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    symbols = ["AAAUSDT", "BBBUSDT", "CCCUSDT"]
    shadow, tracker, run_dir = _shadow(tmp_path, symbols, {symbol: "DISCOVERY" for symbol in symbols})
    state = tmp_path / "state.json"
    lib = tmp_path / "lib.jsonl"
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    (run_dir / "hasil_screener_v3_3.json").write_text(json.dumps([{"symbol": symbol, "status": "ARMED"} for symbol in symbols]), encoding="utf-8")
    _set_telegram_env(monkeypatch, True)
    calls = {"n": 0}
    def limited(*args, **kwargs):
        calls["n"] += 1
        return False, "RATE_LIMITED", None, 39
    monkeypatch.setattr(mod, "_send", limited)
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    assert calls["n"] == 1
    assert result["sent"] == 0
    assert result["rate_limited"] is True
    assert result["retry_after_seconds"] == 39
    assert result["queue_depth"] == 3
    payload = json.loads(state.read_text())
    assert payload["telegram_cooldown_until"] is not None


def test_existing_cooldown_makes_zero_requests(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from datetime import UTC, datetime, timedelta
    from screener_v33 import high_mover_continuation as mod
    shadow, tracker, run_dir = _shadow(tmp_path, ["AAAUSDT"], {"AAAUSDT": "DISCOVERY"})
    state = tmp_path / "state.json"
    lib = tmp_path / "lib.jsonl"
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    (run_dir / "hasil_screener_v3_3.json").write_text(json.dumps([{"symbol": "AAAUSDT", "status": "ARMED"}]), encoding="utf-8")
    payload = json.loads(state.read_text())
    payload["telegram_cooldown_until"] = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
    state.write_text(json.dumps(payload), encoding="utf-8")
    _set_telegram_env(monkeypatch, True)
    calls = []
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: calls.append(args) or (True, "DELIVERED", 1, 0))
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    assert result["rate_limited"] is True
    assert result["cooldown_remaining_seconds"] > 0
    assert calls == []


def test_existing_message_ids_are_preserved_in_tracking_mode(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    shadow, tracker, _ = _shadow(tmp_path, ["AAAUSDT"])
    state = tmp_path / "state.json"
    state.write_text(json.dumps({
        "delivery_policy": DELIVERY_POLICY,
        "episodes": {},
        "messages": {"legacy": {"message_id": 777, "symbol": "OLDUSDT"}},
        "pending_notifications": {},
    }), encoding="utf-8")
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=tmp_path / "lib.jsonl")
    payload = json.loads(state.read_text())
    assert payload["messages"]["legacy"]["message_id"] == 777


def _prime_existing_message(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, symbol: str = "AAAUSDT"):
    shadow, tracker, _ = _shadow(tmp_path, [symbol])
    state = tmp_path / "state.json"
    lib = tmp_path / "lib.jsonl"
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    payload = json.loads(state.read_text())
    episode_id = next(iter(payload["episodes"]))
    episode = payload["episodes"][episode_id]
    payload["messages"][episode_id] = {
        "episode_id": episode_id,
        "symbol": symbol,
        "chat_id": "-1001",
        "thread_id": 282,
        "message_id": 777,
        "revision": 3,
        "material_hash": episode["delivery_baseline_material_hash"],
        "material": {},
        "message_text": "old",
    }
    state.write_text(json.dumps(payload), encoding="utf-8")
    tracker_payload = json.loads(tracker.read_text())
    obs_key = next(iter(tracker_payload["active"]))
    tracker_payload["active"][obs_key]["last_forward_return_pct"] = 16.0
    tracker_payload["active"][obs_key]["max_forward_return_pct"] = 18.0
    tracker.write_text(json.dumps(tracker_payload), encoding="utf-8")
    _set_telegram_env(monkeypatch, True)
    return shadow, tracker, state, lib, episode_id


def test_deleted_message_edit_recovers_with_one_replacement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    shadow, tracker, state, lib, episode_id = _prime_existing_message(tmp_path, monkeypatch)
    edit_calls = {"n": 0}
    send_calls = {"n": 0}

    def missing_edit(*args, **kwargs):
        edit_calls["n"] += 1
        return False, "Bad Request: message to edit not found", 0

    def replacement_send(*args, **kwargs):
        send_calls["n"] += 1
        return True, "DELIVERED", 888, 0

    monkeypatch.setattr(mod, "_edit", missing_edit)
    monkeypatch.setattr(mod, "_send", replacement_send)
    result = process_continuation_cycle(
        shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib
    )
    assert edit_calls["n"] == 1
    assert send_calls["n"] == 1
    assert result["stale_message_detected"] == 1
    assert result["stale_message_recovered"] == 1
    assert result["stale_message_pending_replacement"] == 0
    assert result["errors"] == []
    assert result["queue_depth"] == 0
    payload = json.loads(state.read_text())
    assert payload["messages"][episode_id]["message_id"] == 888
    assert payload["messages"][episode_id]["replaces_message_id"] == 777
    assert payload["messages"][episode_id]["recovered_from_deleted_message"] is True
    assert payload["stale_message_history"][-1]["message_id"] == 777
    assert payload["stale_message_history"][-1]["stale"] is True


def test_deleted_message_respects_send_cap_and_queues_replacement(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    shadow, tracker, state, lib, episode_id = _prime_existing_message(tmp_path, monkeypatch)
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_MAX_NEW_SEND_PER_CYCLE", "0")
    monkeypatch.setattr(mod, "_edit", lambda *args, **kwargs: (False, "Bad Request: message to edit not found", 0))
    send_calls = []
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: send_calls.append(args) or (True, "DELIVERED", 888, 0))
    result = process_continuation_cycle(
        shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib
    )
    assert result["stale_message_detected"] == 1
    assert result["stale_message_recovered"] == 0
    assert result["stale_message_pending_replacement"] == 1
    assert result["queue_depth"] == 1
    assert send_calls == []
    payload = json.loads(state.read_text())
    assert payload["messages"][episode_id]["message_id"] == 777
    assert payload["messages"][episode_id]["stale"] is True
    assert payload["pending_notifications"][episode_id]["kind"] == "SEND"


def test_stale_message_next_cycle_sends_without_retrying_edit(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    shadow, tracker, state, lib, episode_id = _prime_existing_message(tmp_path, monkeypatch)
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_MAX_NEW_SEND_PER_CYCLE", "0")
    monkeypatch.setattr(mod, "_edit", lambda *args, **kwargs: (False, "Bad Request: message to edit not found", 0))
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: (True, "DELIVERED", 888, 0))
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)

    monkeypatch.setenv("SCREENER_HM_CONTINUATION_MAX_NEW_SEND_PER_CYCLE", "1")
    edit_calls = []
    send_calls = []
    monkeypatch.setattr(mod, "_edit", lambda *args, **kwargs: edit_calls.append(args) or (True, "EDITED", 0))
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: send_calls.append(args) or (True, "DELIVERED", 999, 0))
    result = process_continuation_cycle(
        shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib
    )
    assert edit_calls == []
    assert len(send_calls) == 1
    assert result["sent"] == 1
    assert result["errors"] == []
    assert result["queue_depth"] == 0
    payload = json.loads(state.read_text())
    assert payload["messages"][episode_id]["message_id"] == 999


def test_missing_edit_attempts_respect_edit_request_cap(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from screener_v33 import high_mover_continuation as mod
    symbols = [f"M{i}USDT" for i in range(7)]
    shadow, tracker, _ = _shadow(tmp_path, symbols)
    state = tmp_path / "state.json"
    lib = tmp_path / "lib.jsonl"
    _set_telegram_env(monkeypatch, False)
    process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    payload = json.loads(state.read_text())
    for idx, (episode_id, episode) in enumerate(payload["episodes"].items(), start=1):
        payload["messages"][episode_id] = {
            "episode_id": episode_id,
            "symbol": episode["symbol"],
            "chat_id": "-1001",
            "thread_id": 282,
            "message_id": 700 + idx,
            "revision": 1,
            "material_hash": episode["delivery_baseline_material_hash"],
            "material": {},
            "message_text": "old",
        }
    state.write_text(json.dumps(payload), encoding="utf-8")
    tracker_payload = json.loads(tracker.read_text())
    for obs in tracker_payload["active"].values():
        obs["last_forward_return_pct"] = 16.0
        obs["max_forward_return_pct"] = 18.0
    tracker.write_text(json.dumps(tracker_payload), encoding="utf-8")
    _set_telegram_env(monkeypatch, True)
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_MAX_EDIT_PER_CYCLE", "5")
    monkeypatch.setenv("SCREENER_HM_CONTINUATION_MAX_NEW_SEND_PER_CYCLE", "0")
    calls = {"edit": 0}
    def missing_edit(*args, **kwargs):
        calls["edit"] += 1
        return False, "Bad Request: message to edit not found", 0
    monkeypatch.setattr(mod, "_edit", missing_edit)
    monkeypatch.setattr(mod, "_send", lambda *args, **kwargs: (True, "DELIVERED", 999, 0))
    result = process_continuation_cycle(shadow_root=shadow, tracker_path=tracker, state_path=state, library_path=lib)
    assert calls["edit"] == 5
    assert result["stale_message_detected"] == 5
    assert result["stale_message_pending_replacement"] == 5
