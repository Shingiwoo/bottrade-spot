"""Tests for the scheduled native-ledger scrub wrapper (classification + anti-spam)."""
from __future__ import annotations

import argparse
import importlib.util
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "scrub_scheduled", ROOT / "scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)

NOW = datetime(2026, 12, 6, 3, 17, tzinfo=timezone.utc)


def _args(**overrides):
    base = dict(warn_cooldown_hours=24.0, alert_cooldown_hours=12.0)
    base.update(overrides)
    return argparse.Namespace(**base)


def _report(problems, segment_count=71, record_count=18642):
    return {"status": "PASS" if not problems else "INVALID",
            "problems": list(problems), "segment_count": segment_count,
            "record_count": record_count}


def test_clean_scrub_is_ok():
    result = MODULE.classify(_report([]), 0, segment_cap=512, alarm_fraction=0.8,
                             anchor_segment_count=71, stale_segments=6)
    assert result["level"] == "OK"
    assert result["reasons"] == []


def test_only_anchor_mismatch_is_warn_not_alert():
    result = MODULE.classify(_report(["ANCHOR_MISMATCH"]), 2, segment_cap=512,
                             alarm_fraction=0.8, anchor_segment_count=67,
                             stale_segments=6)
    assert result["level"] == "WARN"
    assert "ANCHOR_STALE" in result["reasons"]
    assert not any(r.startswith("ANCHOR_STALE_DEEP") for r in result["reasons"])


def test_deep_anchor_gap_is_flagged():
    result = MODULE.classify(_report(["ANCHOR_MISMATCH"], segment_count=74), 2,
                             segment_cap=512, alarm_fraction=0.8,
                             anchor_segment_count=67, stale_segments=6)
    assert result["level"] == "WARN"
    assert any(r.startswith("ANCHOR_STALE_DEEP:7seg") for r in result["reasons"])


def test_data_problem_is_alert():
    result = MODULE.classify(_report(["SHA256_MISMATCH:000003"], segment_count=71), 2,
                             segment_cap=512, alarm_fraction=0.8,
                             anchor_segment_count=71, stale_segments=6)
    assert result["level"] == "ALERT"
    assert "SHA256_MISMATCH:000003" in result["reasons"]


def test_unreadable_anchor_is_alert():
    result = MODULE.classify(_report(["ANCHOR_UNREADABLE", "ANCHOR_MISMATCH"]), 2,
                             segment_cap=512, alarm_fraction=0.8,
                             anchor_segment_count=None, stale_segments=6)
    assert result["level"] == "ALERT"
    assert "ANCHOR_UNREADABLE" in result["reasons"]


def test_capacity_alarm_at_eighty_percent():
    result = MODULE.classify(_report([], segment_count=410), 0, segment_cap=512,
                             alarm_fraction=0.8, anchor_segment_count=409,
                             stale_segments=6)
    assert result["level"] == "ALERT"
    assert any(r.startswith("CAPACITY_ALARM:410/512") for r in result["reasons"])


def test_missing_scrub_output_is_alert():
    result = MODULE.classify(None, 1, segment_cap=512, alarm_fraction=0.8,
                             anchor_segment_count=71, stale_segments=6)
    assert result["level"] == "ALERT"
    assert result["reasons"] == ["SCRUB_TOOL_FAILED"]


def _result(level, reasons, segment_count=71, anchor=71):
    return {"level": level, "reasons": list(reasons),
            "facts": {"segment_count": segment_count,
                      "anchor_segment_count": anchor}, "segment_count": segment_count}


def test_new_alert_notifies_once_then_suppressed_within_cooldown():
    result = _result("ALERT", ["SHA256_MISMATCH:000003"])
    first = MODULE.should_notify(result, {}, now=NOW, args=_args())
    assert first["notify"] and first["kind"] == "NEW_ALERT"

    state = {"last_notified_signature": first["signature"],
             "last_notified_at": NOW.isoformat(),
             "last_notified_reasons": result["reasons"], "last_level": "ALERT"}
    suppressed = MODULE.should_notify(result, state, now=NOW + timedelta(hours=6),
                                      args=_args())
    assert not suppressed["notify"]

    reminder = MODULE.should_notify(result, state, now=NOW + timedelta(hours=12, minutes=5),
                                    args=_args())
    assert reminder["notify"] and reminder["kind"] == "REMINDER_ALERT"


def test_shallow_anchor_warn_notifies_once_only():
    result = _result("WARN", ["ANCHOR_STALE"], segment_count=71, anchor=69)
    state = {"last_notified_signature": MODULE.should_notify(result, {}, now=NOW, args=_args())["signature"],
             "last_notified_at": (NOW - timedelta(days=3)).isoformat(),
             "last_notified_reasons": ["ANCHOR_STALE"], "last_level": "WARN"}
    assert not MODULE.should_notify(result, state, now=NOW, args=_args())["notify"]


def test_recovery_notifies_exactly_once():
    ok = _result("OK", [])
    state = {"last_level": "ALERT", "last_notified_at": NOW.isoformat(),
             "last_notified_reasons": ["SHA256_MISMATCH:000003"],
             "last_notified_signature": "ALERT|SHA256_MISMATCH:000003"}
    assert MODULE.should_notify(ok, state, now=NOW, args=_args())["kind"] == "RECOVERY"
    recovered = {**state, "last_level": "OK"}
    assert not MODULE.should_notify(ok, recovered, now=NOW, args=_args())["notify"]


def test_message_is_html_escaped_and_bounded():
    result = _result("ALERT", ["CHAIN_BROKEN:000003"])
    message = MODULE.format_message(result, {"kind": "NEW_ALERT"})
    assert "<b>" in message and "CHAIN_BROKEN:000003" in message
    assert len(message) <= 4096
    escaped = MODULE.format_message(_result("ALERT", ["X<Y>&Z"]), {"kind": "NEW_ALERT"})
    assert "X&lt;Y&gt;&amp;Z" in escaped


def test_payload_uses_telegram_html_contract():
    payload = MODULE.build_payload("-100999", "<b>x</b>" * 2000, 287)
    assert payload["parse_mode"] == "HTML"
    assert payload["disable_web_page_preview"] is True
    assert payload["message_thread_id"] == 287
    assert len(payload["text"]) == 4096
    assert MODULE.build_payload("-100999", "ok", None).get("message_thread_id") is None


def test_system_route_requires_system_thread(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "123:dummy")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "-100999")
    monkeypatch.delenv("TELEGRAM_CHAT_SYSTEM", raising=False)
    monkeypatch.delenv("TELEGRAM_SYSTEM_CHAT_ID", raising=False)
    monkeypatch.delenv("TELEGRAM_THREAD_SYSTEM", raising=False)
    monkeypatch.delenv("TELEGRAM_SYSTEM_THREAD_ID", raising=False)
    # Tanpa thread SYSTEM, pesan bisa jatuh ke General/signal: jangan kirim.
    assert MODULE._route_system() is None
    monkeypatch.setenv("TELEGRAM_THREAD_SYSTEM", "42")
    assert MODULE._route_system() == ("123:dummy", "-100999", 42)
    monkeypatch.setenv("TELEGRAM_CHAT_SYSTEM", "-100111")
    assert MODULE._route_system() == ("123:dummy", "-100111", 42)


def test_env_file_loader_never_overrides_existing(monkeypatch, tmp_path):
    monkeypatch.setenv("TELEGRAM_THREAD_SYSTEM", "77")
    env_file = tmp_path / ".env"
    env_file.write_text('TELEGRAM_THREAD_SYSTEM=42\nTELEGRAM_SYSTEM_CHAT_ID="-100111"\n', encoding="utf-8")
    MODULE._load_env_file(env_file)
    import os
    # Nilai yang sudah ada di environment tidak boleh ditimpa isi .env.
    assert os.environ["TELEGRAM_THREAD_SYSTEM"] == "77"
    assert os.environ["TELEGRAM_SYSTEM_CHAT_ID"] == "-100111"
