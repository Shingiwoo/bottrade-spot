from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json

import scripts.spot_v4_multi_strategy_paper_telegram_lifecycle_v2 as w

NOW = datetime(2026, 9, 5, 4, 0, tzinfo=UTC)


class FakeStore:
    def __init__(self, rows):
        self.rows = rows

    def all(self):
        return [dict(row) for row in self.rows]


def _signal(*, decision_at, state="INVALID", strategy="MACRO_SCALP_V1"):
    return {
        "signal_id": "MSP-RETRY",
        "strategy_id": strategy,
        "symbol": "TESTUSDT",
        "decision_at": decision_at.isoformat(),
        "state": state,
        "highest_tp_hit": 0,
        "invalid_at": NOW.isoformat() if state == "INVALID" else None,
    }


def _activate(root, cutover):
    root.mkdir(parents=True, exist_ok=True)
    (root / w.ACTIVATION_FILENAME).write_text(
        json.dumps({"cutover_at": cutover.isoformat()}),
        encoding="utf-8",
    )


def test_unmapped_terminal_before_cutover_is_historical_skip_not_error(tmp_path, monkeypatch):
    root = tmp_path / "state"
    cutover = NOW - timedelta(hours=1)
    _activate(root, cutover)
    rows = [_signal(decision_at=cutover - timedelta(minutes=1))]
    monkeypatch.setattr(w.BASE, "SignalStore", lambda state_root: FakeStore(rows))

    result = w._retry_pending_delivery(state_root=root, now=NOW)

    assert result["pre_cutover_skipped"] == 1
    assert result["unmapped_terminal"] == 0
    assert result["error_count"] == 0


def test_unmapped_terminal_after_cutover_is_observable_error(tmp_path, monkeypatch):
    root = tmp_path / "state"
    cutover = NOW - timedelta(hours=1)
    _activate(root, cutover)
    rows = [_signal(decision_at=cutover + timedelta(minutes=1))]
    monkeypatch.setattr(w.BASE, "SignalStore", lambda state_root: FakeStore(rows))

    result = w._retry_pending_delivery(state_root=root, now=NOW)

    assert result["pre_cutover_skipped"] == 0
    assert result["unmapped_terminal"] == 1
    assert result["error_count"] == 1
    assert result["errors"][0]["error"] == "UNMAPPED_TERMINAL_DELIVERY"


def test_unmapped_continuation_terminal_uses_canonical_recovery_path(tmp_path, monkeypatch):
    root = tmp_path / "state"
    cutover = NOW - timedelta(hours=1)
    _activate(root, cutover)
    rows = [
        _signal(
            decision_at=cutover + timedelta(minutes=1),
            strategy="CONTINUATION_V4",
        )
    ]
    monkeypatch.setattr(w.BASE, "SignalStore", lambda state_root: FakeStore(rows))
    calls = []

    def fake_notify(signal, *, mapping, now):
        calls.append(signal["signal_id"])
        return {"status": "PASS", "action": "WAIT_CANONICAL_ENTRY_BINDING"}

    monkeypatch.setattr(w, "_notify", fake_notify)

    result = w._retry_pending_delivery(state_root=root, now=NOW)

    assert calls == ["MSP-RETRY"]
    assert result["attempted"] == 1
    assert result["waiting_canonical"] == 1
    assert result["terminal_canonical_recovery_attempted"] == 1
    assert result["terminal_waiting_canonical"] == 1
    assert result["unmapped_terminal"] == 0
    assert result["error_count"] == 0


def test_terminal_continuation_reused_canonical_message_is_safe_noop(tmp_path, monkeypatch):
    root = tmp_path / "state"
    cutover = NOW - timedelta(hours=1)
    _activate(root, cutover)
    rows = [
        _signal(
            decision_at=cutover + timedelta(minutes=1),
            strategy="CONTINUATION_V4",
        )
    ]
    monkeypatch.setattr(w.BASE, "SignalStore", lambda state_root: FakeStore(rows))
    monkeypatch.setattr(
        w,
        "_notify",
        lambda signal, *, mapping, now: (_ for _ in ()).throw(
            RuntimeError("TELEGRAM_ENTRY_MESSAGE_ALREADY_BOUND_TO_OTHER_SIGNAL")
        ),
    )
    monkeypatch.setattr(
        w,
        "_terminal_continuation_reused_canonical_entry",
        lambda signal, *, mapping: {
            "symbol": "TESTUSDT",
            "message_id": 77,
            "owner_signal_ids": ["MSP-OLD"],
            "public_signal_id": "V4R1-CANONICAL",
        },
    )

    result = w._retry_pending_delivery(state_root=root, now=NOW)

    assert result["attempted"] == 1
    assert result["terminal_canonical_recovery_attempted"] == 1
    assert result["terminal_canonical_message_reused_noop"] == 1
    assert result["error_count"] == 0
    assert result["terminal_canonical_message_reused_samples"][0]["message_id"] == 77


def test_reused_canonical_helper_resolves_legacy_owner_symbol_from_signal_store(tmp_path, monkeypatch):
    root = tmp_path / "state"
    root.mkdir(parents=True, exist_ok=True)
    mapping_path = root / "telegram_messages.json"
    mapping_path.write_text(
        json.dumps({
            "MSP-OTHER": {
                "entry_message_id": 77,
            }
        }),
        encoding="utf-8",
    )
    mapping = w.TelegramSignalLifecycleStore(mapping_path)
    signal = _signal(decision_at=NOW, strategy="CONTINUATION_V4")
    owner_signal = {
        "signal_id": "MSP-OTHER",
        "symbol": "TESTUSDT",
    }
    monkeypatch.setattr(w.BASE, "SignalStore", lambda state_root: FakeStore([owner_signal]))
    monkeypatch.setattr(
        w,
        "_canonical_entry_for_continuation",
        lambda signal, *, mapping: {
            "message_id": 77,
            "public_signal_id": "V4R1-CANONICAL",
        },
    )

    result = w._terminal_continuation_reused_canonical_entry(signal, mapping=mapping)

    assert result is not None
    assert result["symbol"] == "TESTUSDT"
    assert result["message_id"] == 77
    assert result["owner_signal_ids"] == ["MSP-OTHER"]


def test_reused_canonical_helper_rejects_cross_symbol_collision(tmp_path, monkeypatch):
    root = tmp_path / "state"
    root.mkdir(parents=True, exist_ok=True)
    mapping_path = root / "telegram_messages.json"
    mapping_path.write_text(
        json.dumps({
            "MSP-OTHER": {
                "entry_message_id": 77,
                "symbol": "OTHERUSDT",
            }
        }),
        encoding="utf-8",
    )
    mapping = w.TelegramSignalLifecycleStore(mapping_path)
    signal = _signal(decision_at=NOW, strategy="CONTINUATION_V4")
    monkeypatch.setattr(
        w,
        "_canonical_entry_for_continuation",
        lambda signal, *, mapping: {
            "message_id": 77,
            "public_signal_id": "V4R1-CANONICAL",
        },
    )

    import pytest
    with pytest.raises(RuntimeError, match="CANONICAL_ENTRY_MESSAGE_CROSS_SYMBOL_COLLISION"):
        w._terminal_continuation_reused_canonical_entry(signal, mapping=mapping)


def test_unmapped_invalid_is_considered_for_retry_classification():
    assert w._delivery_needs_retry(_signal(decision_at=NOW), None) is True


def test_compact_output_overrides_v1_same_message_semantics(monkeypatch, capsys):
    monkeypatch.setattr(w, "ORIGINAL_PRINT_COMPACT", lambda summary: print("BASE_COMPACT"))
    w.print_compact_v2({
        "telegram_signal_lifecycle_v2": {
            "delivery_retry": {"error_count": 0},
        }
    })
    text = capsys.readouterr().out
    assert "TELEGRAM_EDIT_SAME_MESSAGE=NO" in text
    assert "TELEGRAM_TWO_MESSAGE_LIFECYCLE=YES" in text
    assert "TELEGRAM_TIMESTAMP_TIMEZONE=Asia/Jakarta" in text
    assert "LOG_TIMEZONE_CHANGED=NO" in text
