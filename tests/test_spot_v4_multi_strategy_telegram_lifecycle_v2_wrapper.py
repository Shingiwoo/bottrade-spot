from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import json

import pytest

import scripts.spot_v4_multi_strategy_paper_telegram_lifecycle_v2 as w
from screener_v33.spot_v4.telegram_signal_lifecycle_v2 import TelegramSignalLifecycleStore

NOW = datetime(2026, 9, 4, 2, 0, tzinfo=UTC)


class Response:
    def __init__(self, body, *, ok=True):
        self._body = body
        self.ok = ok
        self.content = True

    def json(self):
        return self._body


def row(signal_id="MSP-WRAP", *, strategy="CONTINUATION_V4"):
    return {
        "signal_id": signal_id,
        "strategy_id": strategy,
        "strategy_version": "4.0.0-rc1-paper" if strategy == "CONTINUATION_V4" else "1.1.0-paper",
        "symbol": "TESTUSDT",
        "source_identity": "GEN-1" if strategy == "CONTINUATION_V4" else "DET-1",
        "generation_id": "GEN-1" if strategy == "CONTINUATION_V4" else None,
        "detection_id": "DET-1" if strategy != "CONTINUATION_V4" else None,
        "state": "OPEN_PENDING_FILL",
        "decision_at": NOW.isoformat(),
        "entry_reference": 1.0,
        "invalid_below": 0.95,
        "targets": [
            {"level": 1, "label": "TP1", "price": 1.05},
            {"level": 2, "label": "TP2", "price": 1.10},
        ],
        "target_count": 2,
        "highest_tp_hit": 0,
        "first_hit_at": {"TP1": None, "TP2": None},
        "invalid_at": None,
    }


def activate(path, cutover=NOW - timedelta(seconds=1)):
    path.write_text(json.dumps({"cutover_at": cutover.isoformat()}), encoding="utf-8")


def canonical_message(public_id="V4R1-CANONICAL"):
    return "\n".join([
        f"🔥 SIAP ENTRY #{public_id}",
        "",
        "$TEST/USDT",
        "LONG — SPOT",
        "",
        "Entry: 1.0 – 1.0",
        "Invalid / SL: 0.95",
        "TP1: 1.05",
        "TP2: 1.10",
        "",
        "Risk: 5.00%",
        "R:R TP1: 1:1.00",
        "",
        "Trigger TF: 15m",
        "Trigger: V4_CONTINUATION_ACCEPTANCE",
        "Trigger closed: 2026-09-04 09:00:00.000 WIB",
        "",
        "Status: ✅ READY",
        "Mode: PAPER TRADE",
    ])


def canonical_state(path, *, message_id=77, public_id="V4R1-CANONICAL", generation_id="GEN-1"):
    path.write_text(
        json.dumps(
            {
                "active_messages": {
                    "slot": {
                        "family": "HM_SMC_CONFIRMED",
                        "symbol": "TESTUSDT",
                        "chat_id": "chat",
                        "thread_id": 7,
                        "message_id": message_id,
                        "message_text": canonical_message(public_id),
                        "material": {"v4_generation_id": generation_id},
                    }
                }
            }
        ),
        encoding="utf-8",
    )


def install_transport(monkeypatch, calls):
    monkeypatch.setattr(w.BASE, "_telegram_route", lambda: (True, "token", "chat", 7))
    counter = {"id": 200}

    def post(url, **kwargs):
        calls.append((url, deepcopy(kwargs)))
        if url.endswith("sendMessage"):
            counter["id"] += 1
            return Response({"ok": True, "result": {"message_id": counter["id"]}})
        return Response({"ok": True, "result": {"message_id": kwargs["json"]["message_id"]}})

    monkeypatch.setattr(w.BASE.requests, "post", post)


def prepare(tmp_path, monkeypatch, *, with_canonical=True):
    state_root = tmp_path / "state"
    state_root.mkdir()
    store = TelegramSignalLifecycleStore(state_root / "telegram_messages.json")
    activate(state_root / w.ACTIVATION_FILENAME)
    canonical = tmp_path / "canonical.json"
    if with_canonical:
        canonical_state(canonical)
    monkeypatch.setenv("SPOT_V4_CANONICAL_TELEGRAM_STATE", str(canonical))
    return store, canonical


def test_wrapper_requires_explicit_activation_manifest(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    state_root = tmp_path / "state"
    state_root.mkdir()
    store = TelegramSignalLifecycleStore(state_root / "telegram_messages.json")
    canonical = tmp_path / "canonical.json"
    canonical_state(canonical)
    monkeypatch.setenv("SPOT_V4_CANONICAL_TELEGRAM_STATE", str(canonical))
    with pytest.raises(RuntimeError, match="ACTIVATION_MISSING"):
        w._notify(row(), mapping=store, now=NOW)
    assert calls == []


def test_route_falls_back_to_canonical_hm_smc_confirmed(monkeypatch):
    monkeypatch.setattr(w.BASE, "_telegram_route", lambda: (True, "", "", None))
    monkeypatch.setattr(w.hm, "route_for_family", lambda family: ("canonical-token", "canonical-chat", 55))
    enabled, token, chat, thread, source = w._telegram_route()
    assert enabled is True
    assert token == "canonical-token"
    assert chat == "canonical-chat"
    assert thread == 55
    assert source == "CANONICAL_HM_SMC_CONFIRMED"


def test_route_missing_everywhere_fails_observably(monkeypatch):
    monkeypatch.setattr(w.BASE, "_telegram_route", lambda: (True, "", "", None))
    monkeypatch.setattr(w.hm, "route_for_family", lambda family: ("", "", None))
    with pytest.raises(RuntimeError, match="TELEGRAM_ROUTE_NOT_CONFIGURED"):
        w._telegram_route()


def test_continuation_adopts_exact_canonical_entry_without_duplicate_send(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch)
    result = w._notify(row(), mapping=store, now=NOW)
    mapping = store.get("MSP-WRAP")
    assert result["action"] == "NOOP_NON_TP_TRANSITION"
    assert mapping["entry_message_id"] == 77
    assert mapping["public_signal_id"] == "V4R1-CANONICAL"
    assert mapping["entry_origin"] == w.CANONICAL_ENTRY_ORIGIN
    assert mapping["entry_message_text_original"] == canonical_message()
    assert calls == []


def test_continuation_waits_when_canonical_entry_not_yet_available(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch, with_canonical=False)
    result = w._notify(row(), mapping=store, now=NOW)
    assert result["action"] == "WAIT_CANONICAL_ENTRY_BINDING"
    assert store.get("MSP-WRAP") is None
    assert calls == []


def test_continuation_tp1_creates_update_with_public_signal_id(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch)
    w._notify(row(), mapping=store, now=NOW)

    tp1 = row()
    tp1["state"] = "TP1_HIT"
    tp1["highest_tp_hit"] = 1
    tp1["fill_at"] = NOW.isoformat()
    tp1["first_hit_at"]["TP1"] = (NOW + timedelta(minutes=2)).isoformat()
    result = w._notify(tp1, mapping=store, now=NOW + timedelta(minutes=2))
    mapping = store.get("MSP-WRAP")
    assert result["action"] == "SEND_UPDATE"
    assert mapping["entry_message_id"] == 77
    assert mapping["update_message_id"] == 201
    assert len(calls) == 1
    assert calls[0][0].endswith("sendMessage")
    assert calls[0][1]["json"]["text"].startswith("🔥 UPDATE SIGNAL #V4R1-CANONICAL")
    assert "09:02 WIB" in calls[0][1]["json"]["text"]


def test_tp2_edits_only_update_and_invalid_edits_entry_plus_update(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch)
    w._notify(row(), mapping=store, now=NOW)

    tp1 = row()
    tp1["state"] = "TP1_HIT"
    tp1["highest_tp_hit"] = 1
    tp1["fill_at"] = NOW.isoformat()
    tp1["first_hit_at"]["TP1"] = (NOW + timedelta(minutes=2)).isoformat()
    w._notify(tp1, mapping=store, now=NOW + timedelta(minutes=2))
    update_id = store.get("MSP-WRAP")["update_message_id"]

    calls.clear()
    tp2 = deepcopy(tp1)
    tp2["state"] = "TP2_HIT"
    tp2["highest_tp_hit"] = 2
    tp2["first_hit_at"]["TP2"] = (NOW + timedelta(minutes=3)).isoformat()
    result = w._notify(tp2, mapping=store, now=NOW + timedelta(minutes=3))
    assert result["action"] == "EDIT_UPDATE"
    assert [c[1]["json"]["message_id"] for c in calls] == [update_id]
    assert 77 not in [c[1]["json"]["message_id"] for c in calls]

    calls.clear()
    invalid = deepcopy(tp2)
    invalid["state"] = "INVALID"
    invalid["invalid_at"] = (NOW + timedelta(minutes=4)).isoformat()
    result = w._notify(invalid, mapping=store, now=NOW + timedelta(minutes=4))
    assert result["action"] == "INVALID_EDIT_ENTRY"
    assert [c[1]["json"]["message_id"] for c in calls] == [77, update_id]
    entry_text = calls[0][1]["json"]["text"]
    assert "#V4R1-CANONICAL" in entry_text
    assert "Trigger TF: 15m" in entry_text
    assert "Trigger: V4_CONTINUATION_ACCEPTANCE" in entry_text
    assert "Trigger closed: 2026-09-04 09:00:00.000 WIB" in entry_text
    assert "❌ INVALID / CLOSED" in entry_text
    assert "Invalid at: 09:04 WIB" in entry_text


def test_invalid_before_tp1_edits_canonical_entry_only(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch)
    w._notify(row(), mapping=store, now=NOW)
    invalid = row()
    invalid["state"] = "INVALID"
    invalid["invalid_at"] = (NOW + timedelta(minutes=1)).isoformat()
    result = w._notify(invalid, mapping=store, now=NOW + timedelta(minutes=1))
    assert result["action"] == "INVALID_EDIT_ENTRY"
    assert result["update_message_id"] is None
    assert [c[1]["json"]["message_id"] for c in calls] == [77]
    assert "Trigger closed: 2026-09-04 09:00:00.000 WIB" in calls[0][1]["json"]["text"]
    assert "Invalid at: 09:01 WIB" in calls[0][1]["json"]["text"]


def test_canonical_entry_binding_drift_fails_closed(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, canonical = prepare(tmp_path, monkeypatch)
    w._notify(row(), mapping=store, now=NOW)
    canonical_state(canonical, message_id=88, public_id="V4R1-OTHER")
    with pytest.raises(RuntimeError, match="CANONICAL_ENTRY_BINDING_DRIFT"):
        w._notify(row(), mapping=store, now=NOW)
    assert calls == []


def test_macro_post_cutover_sends_own_entry_and_pre_cutover_does_not(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch, with_canonical=False)
    macro = row("MSP-MACRO", strategy="MACRO_SCALP_V1")
    result = w._notify(macro, mapping=store, now=NOW)
    assert result["action"] == "SEND_ENTRY"
    assert len(calls) == 1

    state_root = tmp_path / "old-state"
    state_root.mkdir()
    old_store = TelegramSignalLifecycleStore(state_root / "telegram_messages.json")
    activate(state_root / w.ACTIVATION_FILENAME, NOW)
    old = row("MSP-MACRO-OLD", strategy="MACRO_SCALP_V1")
    old["decision_at"] = (NOW - timedelta(minutes=1)).isoformat()
    calls.clear()
    result = w._notify(old, mapping=old_store, now=NOW)
    assert result["action"] == "NOOP_PRE_CUTOVER_UNMAPPED_SIGNAL"
    assert calls == []


def test_recovered_macro_at_tp1_sends_entry_then_update_same_cycle(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch, with_canonical=False)
    macro = row("MSP-MACRO-TP1", strategy="MACRO_SCALP_V1")
    macro["state"] = "TP1_HIT"
    macro["fill_at"] = NOW.isoformat()
    macro["highest_tp_hit"] = 1
    macro["first_hit_at"]["TP1"] = (NOW + timedelta(minutes=3)).isoformat()
    result = w._notify(macro, mapping=store, now=NOW + timedelta(minutes=3))
    mapping = store.get("MSP-MACRO-TP1")
    assert result["action"] == "SEND_ENTRY_AND_UPDATE"
    assert mapping["entry_message_id"] == 201
    assert mapping["update_message_id"] == 202
    assert [call[0].rsplit("/", 1)[-1] for call in calls] == ["sendMessage", "sendMessage"]


def test_unmapped_terminal_signal_fails_closed_instead_of_sending_stale_entry(tmp_path, monkeypatch):
    calls = []
    install_transport(monkeypatch, calls)
    store, _canonical = prepare(tmp_path, monkeypatch, with_canonical=False)
    macro = row("MSP-MACRO-INVALID", strategy="MACRO_SCALP_V1")
    macro["state"] = "INVALID"
    macro["invalid_at"] = NOW.isoformat()
    with pytest.raises(RuntimeError, match="UNMAPPED_TERMINAL_DELIVERY"):
        w._notify(macro, mapping=store, now=NOW)
    assert calls == []


def test_canonical_public_signal_parser_is_strict():
    assert w._public_signal_id("🔥 SIAP ENTRY #V4R1-abc\n") == "V4R1-abc"
    assert w._public_signal_id("random text") is None
