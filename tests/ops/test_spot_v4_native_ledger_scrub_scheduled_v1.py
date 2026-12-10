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


def test_shallow_rotation_to_ok_sends_no_recovery_message():
    # v2 previously notified PASS_GROWTH as WARN. Falling back to OK because the
    # gap is below 30 must not produce a RECOVERY notification either.
    ok = _result("OK", [])
    state = {"last_level": "WARN", "last_notified_at": NOW.isoformat(),
             "last_notified_reasons": ["PASS_GROWTH", "ANCHOR_STALE:3seg"],
             "last_notified_signature": "WARN|ANCHOR_STALE:3seg,PASS_GROWTH"}
    assert not MODULE.should_notify(ok, state, now=NOW, args=_args())["notify"]


def test_deep_gap_to_ok_still_sends_recovery_message():
    ok = _result("OK", [])
    state = {"last_level": "WARN", "last_notified_at": NOW.isoformat(),
             "last_notified_reasons": ["ANCHOR_STALE_DEEP:31seg"],
             "last_notified_signature": "WARN|ANCHOR_STALE_DEEP:31seg"}
    assert MODULE.should_notify(ok, state, now=NOW, args=_args())["kind"] == "RECOVERY"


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


# --- wrapper v2: fail-closed status/reason vocabulary and timeout ---------

def _classify(status, reason=None, problems=(), rc=0, seg=71, anchor=71):
    report = {"status": status, "reason": reason, "problems": list(problems),
              "segment_count": seg, "record_count": 18642}
    return MODULE.classify(report, rc, segment_cap=512, alarm_fraction=0.8,
                           anchor_segment_count=anchor, stale_segments=6)


def test_unknown_status_with_empty_problems_and_rc0_is_alert():
    # The exact D1 silent gap: new status + problems=[] + rc=0 used to be OK.
    result = _classify("SOME_NEW_STATUS", problems=[], rc=0)
    assert result["level"] == "ALERT"
    assert any(r.startswith("SCRUB_UNKNOWN_STATUS") for r in result["reasons"])


def test_unknown_status_rc2_is_alert_not_silent():
    result = _classify("SOME_NEW_STATUS", problems=[], rc=2)
    assert result["level"] == "ALERT"
    assert any(r.startswith("SCRUB_UNKNOWN_STATUS") for r in result["reasons"])


def test_unknown_reason_on_pass_rc0_is_alert():
    result = _classify("PASS", reason="NEW_REASON_TOKEN", problems=[], rc=0)
    assert result["level"] == "ALERT"
    assert any(r.startswith("SCRUB_UNKNOWN_STATUS") for r in result["reasons"])


def test_legacy_invalid_exception_reason_is_unchanged():
    # v1 emits free-form exception text for INVALID; rc=2 already ALERT.
    result = _classify("INVALID", reason="ValueError: boom", problems=[], rc=2)
    assert result["level"] == "ALERT"
    assert result["reasons"] == ["SCRUB_NONZERO_WITHOUT_PROBLEMS"]


def test_new_alert_vocabulary_maps_to_alert():
    for status in ("ALERT_PREFIX_TAMPERED", "ALERT_PREFIX_MISSING_OR_GAP",
                   "ALERT_LEDGER_SHORTER_THAN_ANCHOR",
                   "ADVANCE_REFUSED_LEDGER_SHORTER",
                   "ADVANCE_REFUSED_PREFIX_CHANGED",
                   "ADVANCE_REFUSED_ANCHOR_UNREADABLE"):
        result = _classify(status, problems=[], rc=0)
        assert result["level"] == "ALERT", status
        assert status in result["reasons"], status


def test_pass_growth_below_deep_threshold_is_ok_with_info_only():
    result = _classify("PASS_GROWTH", problems=[], rc=0, seg=71, anchor=68)
    assert result["level"] == "OK"
    assert result["reasons"] == []
    assert "PASS_GROWTH" in result["info"]
    assert "ANCHOR_STALE:3seg" in result["info"]


def test_pass_growth_at_deep_threshold_is_warn():
    result = _classify("PASS_GROWTH", problems=[], rc=0, seg=101, anchor=71)
    assert result["level"] == "WARN"
    assert result["reasons"] == ["ANCHOR_STALE_DEEP:30seg"]
    assert "PASS_GROWTH" in result["info"]


def test_pass_growth_at_29_is_still_ok():
    result = _classify("PASS_GROWTH", problems=[], rc=0, seg=100, anchor=71)
    assert result["level"] == "OK"
    assert result["reasons"] == []
    assert "ANCHOR_STALE:29seg" in result["info"]


def test_pass_growth_without_anchor_gap_stays_conservative_warn():
    result = _classify("PASS_GROWTH", problems=[], rc=0, seg=71, anchor=None)
    assert result["level"] == "WARN"
    assert result["reasons"] == ["PASS_GROWTH"]


def test_new_deep_status_uses_prefix_proven_threshold_not_legacy_six():
    # 12 segments: legacy v1 would flag at >=6; Tahap 1 emits DEEP only at 30.
    result = _classify("ANCHOR_STALE_DEEP", problems=[], rc=0, seg=83, anchor=71)
    assert result["level"] == "WARN"
    assert result["reasons"] == ["ANCHOR_STALE_DEEP:12seg"]


def test_legacy_v1_gap_keeps_six_segment_threshold():
    result = _classify("PASS", problems=[], rc=0, seg=83, anchor=71)
    assert result["level"] == "WARN"
    assert result["reasons"] == ["ANCHOR_STALE_DEEP:12seg"]


def test_timeout_is_alert_and_not_a_crash():
    result = MODULE.classify(None, 124, segment_cap=512, alarm_fraction=0.8,
                             anchor_segment_count=71, stale_segments=6,
                             timed_out=True)
    assert result["level"] == "ALERT"
    assert result["reasons"] == ["SCRUB_TIMEOUT"]


def test_run_scrub_timeout_returns_sentinel_and_reaps_child(monkeypatch, tmp_path):
    rel = tmp_path / "rel"
    (rel / "venv/bin").mkdir(parents=True)
    (rel / "venv/bin/python").write_text("", encoding="utf-8")
    (rel / "app/scripts/ops").mkdir(parents=True)
    (rel / "app/scripts/ops/spot_v4_native_ledger_scrub_v1.py").write_text(
        "", encoding="utf-8")
    monkeypatch.delenv("SPOT_V4_RELEASE_ROOT", raising=False)

    def _timeout(*_args, **_kwargs):
        raise MODULE.subprocess.TimeoutExpired(cmd="scrub", timeout=600)

    monkeypatch.setattr(MODULE.subprocess, "run", _timeout)
    args = argparse.Namespace(release_root=rel, root=tmp_path, anchor_dir=tmp_path,
                              timeout_seconds=600)
    assert MODULE.run_scrub(args) == (None, 124, True)


def test_wrapper_does_not_import_a_real_send_path():
    source = (ROOT / "scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py"
              ).read_text(encoding="utf-8")
    for line in source.splitlines():
        stripped = line.strip()
        if stripped.startswith(("import ", "from ")):
            assert "screener_v33" not in stripped
            assert "telegram_notifier" not in stripped
