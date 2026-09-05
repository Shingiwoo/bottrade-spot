from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys

from screener_v33.spot_v4.telegram_public_episode_v1 import (
    bind_alias,
    close_public_episode,
    lifecycle_owner,
    propagate_update_owner,
    select_entry_owner,
    update_owner,
)

NOW = datetime(2026, 9, 5, 9, 19, 59, tzinfo=UTC)


def sig(signal_id, strategy, decision, *, symbol="DIAUSDT", invalid_at=None, highest=0, state="OPEN"):
    return {
        "signal_id": signal_id,
        "strategy_id": strategy,
        "symbol": symbol,
        "decision_at": decision.isoformat().replace("+00:00", "Z"),
        "invalid_at": invalid_at.isoformat().replace("+00:00", "Z") if invalid_at else None,
        "highest_tp_hit": highest,
        "state": state,
        "targets": [{"level": 1, "label": "TP1", "price": 0.1579144}],
        "first_hit_at": {"TP1": None},
    }


def canonical_mapping(entry_id=4316):
    return {
        "schema_version": "2.0.0",
        "model": "SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V2",
        "contract": "ENTRY_IMMUTABLE_TP_UPDATE_INVALID_MAY_EDIT_ENTRY_V1",
        "chat_id": "chat",
        "thread_id": 283,
        "entry_message_id": entry_id,
        "entry_origin": "SPOT_V4_CANONICAL_TELEGRAM_PRESENTATION",
        "entry_message_text_original": "🔥 SIAP ENTRY #V4R1-DIA\n\n$DIA/USDT\nLONG — SPOT\n\nStatus: ✅ READY",
        "public_signal_id": "V4R1-DIA",
    }


def generic_mapping(entry_id=4300):
    row = canonical_mapping(entry_id)
    row["entry_origin"] = "MULTI_STRATEGY_LIFECYCLE_V2"
    row["public_signal_id"] = "MSP-GENERIC"
    return row


def test_macro_adopts_overlapping_first_published_entry_without_changing_internal_signal():
    continuation = sig("MSP-CONT", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(hours=2))
    macro = sig("MSP-MACRO", "MACRO_SCALP_V1", NOW + timedelta(minutes=25))
    mappings = {"MSP-CONT": canonical_mapping()}
    selected = select_entry_owner(
        incoming=macro,
        signals_by_id={"MSP-CONT": continuation, "MSP-MACRO": macro},
        mapping_payload=mappings,
    )
    assert selected is not None
    owner_id, owner = selected
    assert owner_id == "MSP-CONT"
    payload = bind_alias(
        incoming=macro,
        owner_signal_id=owner_id,
        owner_mapping=owner,
        mapping_payload=mappings,
    )
    assert payload["MSP-MACRO"]["entry_message_id"] == 4316
    assert payload["MSP-MACRO"]["public_signal_id"] == "MSP-MACRO"
    assert payload["MSP-CONT"]["public_entry_owner_signal_id"] == "MSP-CONT"
    assert continuation["strategy_id"] == "CONTINUATION_V4"
    assert macro["strategy_id"] == "MACRO_SCALP_V1"


def test_non_overlapping_same_symbol_does_not_alias_old_episode():
    continuation = sig("MSP-CONT", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(minutes=30))
    later = sig("MSP-LATER", "MACRO_SCALP_V1", NOW + timedelta(minutes=31))
    selected = select_entry_owner(
        incoming=later,
        signals_by_id={"MSP-CONT": continuation, "MSP-LATER": later},
        mapping_payload={"MSP-CONT": canonical_mapping()},
    )
    assert selected is None


def test_first_publication_wins_even_when_later_entry_is_canonical():
    early_generic = sig("MSP-GENERIC", "MACRO_SCALP_V1", NOW - timedelta(minutes=5), invalid_at=NOW + timedelta(hours=1))
    canonical = sig("MSP-CONT", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(hours=1))
    incoming = sig("MSP-NEW", "MACRO_SCALP_V1", NOW + timedelta(minutes=10))
    selected = select_entry_owner(
        incoming=incoming,
        signals_by_id={"MSP-GENERIC": early_generic, "MSP-CONT": canonical, "MSP-NEW": incoming},
        mapping_payload={"MSP-GENERIC": generic_mapping(4300), "MSP-CONT": canonical_mapping(4316)},
    )
    assert selected is not None
    assert selected[0] == "MSP-GENERIC"
    assert selected[1]["entry_message_id"] == 4300


def test_closed_owner_alias_cannot_resurrect_old_episode():
    owner = sig("MSP-OWNER", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(minutes=30))
    alias = sig("MSP-ALIAS", "MACRO_SCALP_V1", NOW + timedelta(minutes=10), invalid_at=None)
    payload = bind_alias(
        incoming=alias,
        owner_signal_id="MSP-OWNER",
        owner_mapping=canonical_mapping(4316),
        mapping_payload={"MSP-OWNER": canonical_mapping(4316)},
    )
    key = payload["MSP-OWNER"]["public_episode_key"]
    payload = close_public_episode(
        mapping_payload=payload,
        public_episode_key=key,
        closed_at=owner["invalid_at"],
    )
    fresh = sig("MSP-FRESH", "MACRO_SCALP_V1", NOW + timedelta(minutes=31))
    selected = select_entry_owner(
        incoming=fresh,
        signals_by_id={"MSP-OWNER": owner, "MSP-ALIAS": alias, "MSP-FRESH": fresh},
        mapping_payload=payload,
    )
    assert selected is None


def test_first_update_owner_is_shared_but_entry_owner_owns_terminal():
    continuation = sig("MSP-CONT", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(hours=2))
    macro = sig("MSP-MACRO", "MACRO_SCALP_V1", NOW + timedelta(minutes=25))
    payload = bind_alias(
        incoming=macro,
        owner_signal_id="MSP-CONT",
        owner_mapping=canonical_mapping(),
        mapping_payload={"MSP-CONT": canonical_mapping()},
    )
    key = payload["MSP-MACRO"]["public_episode_key"]
    payload = propagate_update_owner(
        mapping_payload=payload,
        public_episode_key=key,
        owner_signal_id="MSP-MACRO",
        update_message_id=4321,
    )
    assert update_owner(payload, key) == "MSP-MACRO"
    assert lifecycle_owner(payload, key) == "MSP-CONT"
    assert payload["MSP-CONT"]["update_message_id"] == 4321
    assert payload["MSP-MACRO"]["update_message_id"] == 4321


def _load_wrapper():
    root = Path(__file__).resolve().parents[1]
    path = root / "scripts" / "spot_v4_multi_strategy_paper_telegram_public_episode_v1.py"
    spec = importlib.util.spec_from_file_location("telegram_public_episode_wrapper_test", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _write_signal(root: Path, row: dict):
    signals = root / "signals"
    signals.mkdir(parents=True, exist_ok=True)
    (signals / f"{row['signal_id']}.json").write_text(json.dumps(row), encoding="utf-8")


def test_wrapper_dia_shape_sends_no_second_entry_and_no_second_update(tmp_path, monkeypatch):
    wrapper = _load_wrapper()
    continuation = sig("MSP-CONT", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(hours=2))
    macro = sig("MSP-MACRO", "MACRO_SCALP_V1", NOW + timedelta(minutes=25), highest=1, state="TP1_HIT")
    _write_signal(tmp_path, continuation)
    _write_signal(tmp_path, macro)
    mapping_path = tmp_path / "telegram_messages.json"
    mapping_path.write_text(json.dumps({"MSP-CONT": canonical_mapping()}), encoding="utf-8")
    mapping = wrapper.V2.TelegramSignalLifecycleStore(mapping_path)
    calls = []

    def fake_original(signal, *, mapping, now):
        calls.append(signal["signal_id"])
        row = mapping.get(signal["signal_id"])
        assert row["entry_message_id"] == 4316
        payload = wrapper.V2._mapping_payload(mapping)
        item = dict(payload[signal["signal_id"]])
        item["update_message_id"] = 4321
        payload[signal["signal_id"]] = item
        wrapper.BASE._atomic_json(mapping.path, payload)
        return {"status": "PASS", "action": "SEND_UPDATE", "entry_message_id": 4316, "update_message_id": 4321, "public_signal_id": "MSP-MACRO"}

    monkeypatch.setattr(wrapper, "ORIGINAL_V2_NOTIFY", fake_original)
    wrapper._reset_metrics()
    result = wrapper._notify(macro, mapping=mapping, now=NOW + timedelta(minutes=43))
    assert result["action"] == "SEND_UPDATE"
    macro_map = mapping.get("MSP-MACRO")
    cont_map = mapping.get("MSP-CONT")
    assert macro_map["entry_message_id"] == cont_map["entry_message_id"] == 4316
    assert macro_map["update_message_id"] == cont_map["update_message_id"] == 4321

    continuation_tp1 = deepcopy(continuation)
    continuation_tp1["highest_tp_hit"] = 1
    continuation_tp1["state"] = "TP1_HIT"
    result2 = wrapper._notify(continuation_tp1, mapping=mapping, now=NOW + timedelta(minutes=65))
    assert result2["action"] == "NOOP_PUBLIC_EPISODE_UPDATE_OWNED"
    assert calls == ["MSP-MACRO"]


def test_secondary_terminal_is_noop_while_entry_owner_active(tmp_path, monkeypatch):
    wrapper = _load_wrapper()
    continuation = sig("MSP-CONT", "CONTINUATION_V4", NOW, invalid_at=NOW + timedelta(hours=2))
    macro = sig("MSP-MACRO", "MACRO_SCALP_V1", NOW + timedelta(minutes=25), invalid_at=NOW + timedelta(hours=1))
    _write_signal(tmp_path, continuation)
    _write_signal(tmp_path, macro)
    payload = bind_alias(
        incoming=macro,
        owner_signal_id="MSP-CONT",
        owner_mapping=canonical_mapping(),
        mapping_payload={"MSP-CONT": canonical_mapping()},
    )
    key = payload["MSP-MACRO"]["public_episode_key"]
    payload = propagate_update_owner(
        mapping_payload=payload,
        public_episode_key=key,
        owner_signal_id="MSP-MACRO",
        update_message_id=4321,
    )
    mapping_path = tmp_path / "telegram_messages.json"
    mapping_path.write_text(json.dumps(payload), encoding="utf-8")
    mapping = wrapper.V2.TelegramSignalLifecycleStore(mapping_path)

    def should_not_run(*args, **kwargs):
        raise AssertionError("secondary terminal must not call Telegram transport")

    monkeypatch.setattr(wrapper, "ORIGINAL_V2_NOTIFY", should_not_run)
    macro["state"] = "INVALID"
    result = wrapper._notify(macro, mapping=mapping, now=NOW + timedelta(hours=1))
    assert result["action"] == "NOOP_PUBLIC_EPISODE_TERMINAL_OWNED"
