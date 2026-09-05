from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys

from screener_v33.spot_v4.telegram_public_episode_gate_v1 import (
    active_public_owner_for_stage_event,
)

NOW = datetime(2026, 9, 5, 9, 19, 59, tzinfo=UTC)


def sig(signal_id, strategy, decision, *, invalid_at=None, state="OPEN", highest=0):
    return {
        "signal_id": signal_id,
        "strategy_id": strategy,
        "symbol": "DIAUSDT",
        "decision_at": decision.isoformat().replace("+00:00", "Z"),
        "invalid_at": invalid_at.isoformat().replace("+00:00", "Z") if invalid_at else None,
        "state": state,
        "highest_tp_hit": highest,
        "targets": [{"level": 1, "label": "TP1", "price": 0.1579144}],
        "first_hit_at": {"TP1": NOW.isoformat().replace("+00:00", "Z") if highest else None},
    }


def mapping(entry_id, *, public_id, origin="MULTI_STRATEGY_LIFECYCLE_V2"):
    return {
        "schema_version": "2.0.0",
        "model": "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V2",
        "contract": "ENTRY_IMMUTABLE_TP_UPDATE_INVALID_MAY_EDIT_ENTRY_V1",
        "chat_id": "chat",
        "thread_id": 283,
        "entry_message_id": entry_id,
        "entry_origin": origin,
        "entry_message_text_original": f"🔥 SIAP ENTRY #{public_id}\n\n$DIA/USDT\nLONG — SPOT\n\nStatus: ✅ READY",
        "public_signal_id": public_id,
    }


def _load_wrapper():
    root = Path(__file__).resolve().parents[1]
    path = root / "scripts" / "spot_v4_multi_strategy_paper_telegram_public_episode_v2.py"
    spec = importlib.util.spec_from_file_location("telegram_public_episode_wrapper_v2_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _write_signal(root: Path, row: dict):
    signal_dir = root / "signals"
    signal_dir.mkdir(parents=True, exist_ok=True)
    (signal_dir / f"{row['signal_id']}.json").write_text(json.dumps(row), encoding="utf-8")


def test_macro_first_publication_beats_later_continuation(tmp_path):
    wrapper = _load_wrapper()
    macro = sig("MSP-MACRO", "MACRO_SCALP_V1", NOW, invalid_at=NOW + timedelta(hours=2))
    continuation = sig("MSP-CONT", "CONTINUATION_V4", NOW + timedelta(minutes=10))
    _write_signal(tmp_path, macro)
    _write_signal(tmp_path, continuation)
    mapping_path = tmp_path / "telegram_messages.json"
    mapping_path.write_text(json.dumps({"MSP-MACRO": mapping(4300, public_id="MSP-MACRO")}), encoding="utf-8")
    store = wrapper.V2.TelegramSignalLifecycleStore(mapping_path)

    adopted = wrapper._ensure_alias_first_publication(continuation, mapping=store)
    assert adopted is not None
    assert adopted["entry_message_id"] == 4300
    assert adopted["public_entry_owner_signal_id"] == "MSP-MACRO"
    assert adopted["entry_origin"] == "PUBLIC_EPISODE_ALIAS_V1"


def test_canonical_ready_gate_suppresses_when_macro_already_published(tmp_path):
    runtime_root = tmp_path
    state_root = runtime_root / "research" / "spot_v4_multi_strategy_paper_v1"
    macro = sig("MSP-MACRO", "MACRO_SCALP_V1", NOW, invalid_at=NOW + timedelta(hours=2))
    _write_signal(state_root, macro)
    (state_root / "telegram_messages.json").write_text(
        json.dumps({"MSP-MACRO": mapping(4300, public_id="MSP-MACRO")}),
        encoding="utf-8",
    )
    owner = active_public_owner_for_stage_event(
        runtime_root=runtime_root,
        event={
            "symbol": "DIAUSDT",
            "state": "V4_SHADOW_READY",
            "trigger_at": (NOW + timedelta(minutes=10)).isoformat().replace("+00:00", "Z"),
        },
    )
    assert owner is not None
    assert owner[0] == "MSP-MACRO"
    assert owner[1]["entry_message_id"] == 4300


def test_entry_owner_invalid_closes_episode_even_if_update_owner_sibling_alive(tmp_path, monkeypatch):
    wrapper = _load_wrapper()
    continuation = sig("MSP-CONT", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(hours=1), state="INVALID", highest=1)
    macro = sig("MSP-MACRO", "MACRO_SCALP_V1", NOW + timedelta(minutes=20), invalid_at=None, state="TP1_HIT", highest=1)
    _write_signal(tmp_path, continuation)
    _write_signal(tmp_path, macro)

    cont_map = mapping(4316, public_id="V4R1-DIA", origin="SPOT_V4_CANONICAL_TELEGRAM_PRESENTATION")
    cont_map.update({
        "public_episode_key": "DIAUSDT|LONG|4316",
        "public_entry_owner_signal_id": "MSP-CONT",
        "update_message_id": 4321,
        "public_update_owner_signal_id": "MSP-MACRO",
    })
    macro_map = mapping(4316, public_id="MSP-MACRO", origin="PUBLIC_EPISODE_ALIAS_V1")
    macro_map.update({
        "public_episode_key": "DIAUSDT|LONG|4316",
        "public_entry_owner_signal_id": "MSP-CONT",
        "update_message_id": 4321,
        "public_update_owner_signal_id": "MSP-MACRO",
    })
    mapping_path = tmp_path / "telegram_messages.json"
    mapping_path.write_text(json.dumps({"MSP-CONT": cont_map, "MSP-MACRO": macro_map}), encoding="utf-8")
    store = wrapper.V2.TelegramSignalLifecycleStore(mapping_path)
    called = []

    def fake_original(signal, *, mapping, now):
        called.append(dict(signal))
        return {
            "status": "PASS",
            "action": "INVALID_EDIT_ENTRY",
            "entry_message_id": 4316,
            "update_message_id": 4321,
            "public_signal_id": signal["signal_id"],
        }

    monkeypatch.setattr(wrapper, "ORIGINAL_V2_NOTIFY", fake_original)
    wrapper._reset_metrics()
    result = wrapper._notify(continuation, mapping=store, now=NOW + timedelta(hours=1, minutes=1))
    assert result["public_episode_action"] == "CLOSED_ON_FIRST_PUBLICATION_OWNER_TERMINAL"
    assert called and called[0]["signal_id"] == "MSP-MACRO"
    assert called[0]["state"] == "INVALID"
    assert called[0]["invalid_at"] == continuation["invalid_at"]
    after_cont = store.get("MSP-CONT")
    after_macro = store.get("MSP-MACRO")
    assert after_cont["public_episode_closed_at"] == continuation["invalid_at"]
    assert after_macro["public_episode_closed_at"] == continuation["invalid_at"]


def test_old_sibling_does_not_reopen_after_owner_closed(tmp_path, monkeypatch):
    wrapper = _load_wrapper()
    old = sig("MSP-OLD", "MACRO_SCALP_V1", NOW + timedelta(minutes=10), state="TP1_HIT", highest=1)
    _write_signal(tmp_path, old)
    row = mapping(4316, public_id="MSP-OLD", origin="PUBLIC_EPISODE_ALIAS_V1")
    row.update({
        "public_episode_key": "DIAUSDT|LONG|4316",
        "public_entry_owner_signal_id": "MSP-CONT",
        "public_episode_closed_at": (NOW + timedelta(minutes=30)).isoformat().replace("+00:00", "Z"),
    })
    path = tmp_path / "telegram_messages.json"
    path.write_text(json.dumps({"MSP-OLD": row}), encoding="utf-8")
    store = wrapper.V2.TelegramSignalLifecycleStore(path)

    def should_not_run(*args, **kwargs):
        raise AssertionError("old suppressed sibling must never reopen retroactively")

    monkeypatch.setattr(wrapper, "ORIGINAL_V2_NOTIFY", should_not_run)
    result = wrapper._notify(old, mapping=store, now=NOW + timedelta(hours=1))
    assert result["action"] == "NOOP_CLOSED_PUBLIC_EPISODE_OLD_SIGNAL"
