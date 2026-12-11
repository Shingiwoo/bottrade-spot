#!/usr/bin/env python3
"""Scheduled native-ledger scrub with SYSTEM-channel alerting (Class D, ops glue).

Runs the *existing* read-only scrub (`--advance-anchor` is never passed here),
classifies the result, writes a status snapshot, and — only on a real change of
state, or after a cooldown for a persisting condition — sends one alert to the
existing Telegram **SYSTEM** route. It never falls back to the generic/signal
chat: if no SYSTEM route is configured it records `TELEGRAM_SYSTEM_ROUTE_MISSING`
and sends nothing.

No trading authority, no ledger writes, no anchor writes.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

MODEL = "SPOT_V4_NATIVE_LEDGER_SCRUB_SCHEDULED_V1"
DEFAULT_RELEASE_ROOT = Path("/opt/bottrade-spot/releases/eb93c4885e8cd2b136fc2916d23448a85446ea60")
DEFAULT_ENV_FILE = Path("/home/coin_screener_v4_0_0_rc1_1/.env")
DEFAULT_LEDGER = Path("/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1")
DEFAULT_ANCHOR_DIR = Path("/mnt/spot/research/ops_audit_receipts")
ANCHOR_NAME = "native-ledger-manifest-anchor.json"

# Write/notify guard (2026-12-12): a sandbox run without --state-dir once
# overwrote the production scrub status and sent a Telegram alert. The wrapper
# now never writes production state or notifies unless --root is the production
# ledger; --state-dir is explicit or auto-created under /tmp, and notification
# is opt-in (--notify).
PRODUCTION_LEDGER_ROOT = Path("/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1")
PRODUCTION_STATE_PREFIXES = (
    Path("/var/lib/bottrade-spot-ledger-scrub"),
    Path("/var/lib/bottrade-spot-ledger-health"),
    Path("/var/lib/bottrade-spot-ledger-backup"),
    Path("/var/lib/bottrade-spot-ledger-backup-remote"),
    Path("/mnt/spot"),
    Path("/var/lib/bottrade-spot-s8"),
)


def is_production_root(root: Path) -> bool:
    try:
        return Path(root).resolve() == PRODUCTION_LEDGER_ROOT.resolve()
    except OSError:
        return False


def _inside_production_state(path: Path) -> bool:
    try:
        resolved = Path(path).resolve()
    except OSError:
        return False
    return any(resolved == prefix or prefix in resolved.parents
               for prefix in PRODUCTION_STATE_PREFIXES)


def resolve_state_dir(root: Path, requested: Path | None) -> tuple[Path, str]:
    """Return (state_dir, guard). Explicit dirs stay; production is protected."""
    if requested is None:
        return Path(tempfile.mkdtemp(prefix="spot-ledger-scrub-state-")), "AUTO_TMP"
    if not is_production_root(root) and _inside_production_state(requested):
        return (Path(tempfile.mkdtemp(prefix="spot-ledger-scrub-state-")),
                "REDIRECTED_NON_PRODUCTION")
    return Path(requested), "EXPLICIT"
LEVELS = ("OK", "WARN", "ALERT")

# Scrub vocabulary this wrapper understands. Anything else is fail-closed:
# a new status/reason must never be silently reported as OK (D1 gap).
LEGACY_STATUSES = frozenset({"PASS", "INVALID", "UNAVAILABLE"})
WARN_STATUSES = frozenset({"PASS_GROWTH", "ANCHOR_STALE_DEEP"})
ALERT_STATUSES = frozenset({
    "ALERT_PREFIX_TAMPERED",
    "ALERT_PREFIX_MISSING_OR_GAP",
    "ALERT_LEDGER_SHORTER_THAN_ANCHOR",
    "ADVANCE_REFUSED_LEDGER_SHORTER",
    "ADVANCE_REFUSED_PREFIX_CHANGED",
    "ADVANCE_REFUSED_ANCHOR_UNREADABLE",
})
KNOWN_STATUSES = LEGACY_STATUSES | WARN_STATUSES | ALERT_STATUSES | {"OK"}
KNOWN_REASON_BASES = frozenset({
    "MANIFEST_MISSING", "MANIFEST_SEGMENT_COUNT_MISMATCH",
    "MANIFEST_ANCHOR_MISMATCH", "MANIFEST_OR_SEGMENT_MISMATCH",
    "PASS_GROWTH", "ANCHOR_STALE", "ANCHOR_STALE_DEEP", "PREFIX_VERIFIED",
    "ALERT_PREFIX_TAMPERED", "PREFIX_TAMPERED",
    "ALERT_PREFIX_MISSING_OR_GAP", "PREFIX_MISSING_OR_GAP",
    "ALERT_LEDGER_SHORTER_THAN_ANCHOR",
    "ADVANCE_REFUSED_LEDGER_SHORTER", "ADVANCE_REFUSED_PREFIX_CHANGED",
    "ADVANCE_REFUSED_ANCHOR_UNREADABLE",
})
ALERT_REASON_BASES = frozenset({
    "ALERT_PREFIX_TAMPERED", "PREFIX_TAMPERED",
    "ALERT_PREFIX_MISSING_OR_GAP", "PREFIX_MISSING_OR_GAP",
    "ALERT_LEDGER_SHORTER_THAN_ANCHOR",
    "ADVANCE_REFUSED_LEDGER_SHORTER", "ADVANCE_REFUSED_PREFIX_CHANGED",
    "ADVANCE_REFUSED_ANCHOR_UNREADABLE",
})


def _base(token) -> object:
    return token.split(":", 1)[0] if isinstance(token, str) else token


def _known_reason(reason) -> bool:
    return reason is None or (isinstance(reason, str)
                              and _base(reason) in KNOWN_REASON_BASES)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, payload: dict, mode: int = 0o600) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=1, sort_keys=True)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def classify(report: dict | None, returncode: int, *, segment_cap: int,
             alarm_fraction: float, anchor_segment_count: int | None,
             stale_segments: int, deep_segments: int = 30,
             timed_out: bool = False) -> dict:
    """Pure decision function: scrub output -> (level, reasons, info, facts).

    `reasons` drives alerting; `info` is recorded only in status.json. A
    prefix-verified growth gap below the 30-segment deep threshold is an
    everyday rotation, not a warning, so it stays OK and keeps its evidence in
    `info` (no notification). At or above the threshold it is WARN so the
    operator advances the anchor.
    """
    reasons: list[str] = []
    info: list[str] = []
    facts: dict = {"scrub_returncode": returncode}
    if timed_out:
        facts["scrub_timeout"] = True
        return {"level": "ALERT", "reasons": ["SCRUB_TIMEOUT"], "info": [],
                "facts": facts, "segment_count": None}
    if not report:
        return {"level": "ALERT", "reasons": ["SCRUB_TOOL_FAILED"], "info": [],
                "facts": facts, "segment_count": None}

    problems = list(report.get("problems") or [])
    segment_count = report.get("segment_count")
    status = report.get("status")
    reason = report.get("reason")
    facts.update(segment_count=segment_count, record_count=report.get("record_count"),
                 status=status, reason=reason, problems=problems,
                 anchor_segment_count=anchor_segment_count)
    gap = None
    if isinstance(segment_count, int) and isinstance(anchor_segment_count, int):
        gap = segment_count - anchor_segment_count
        facts["anchor_segment_gap"] = gap

    data_problems = [p for p in problems if p != "ANCHOR_MISMATCH"]
    if "ANCHOR_UNREADABLE" in problems:
        reasons.append("ANCHOR_UNREADABLE")
    if data_problems:
        reasons.extend(data_problems)
    if returncode not in (0, 2):
        reasons.append(f"SCRUB_EXIT_{returncode}")
    if not problems and returncode != 0:
        reasons.append("SCRUB_NONZERO_WITHOUT_PROBLEMS")

    # D1 gap: v1 only looked at `problems`. A new status/reason with
    # problems=[] and rc=0 used to be silent OK; fail closed instead.
    # INVALID/UNAVAILABLE keep their free-form exception reason (rc=2 already
    # maps to ALERT), so existing v1 output is unchanged.
    if status not in KNOWN_STATUSES:
        reasons.append(f"SCRUB_UNKNOWN_STATUS:{status}")
    elif status not in ("INVALID", "UNAVAILABLE") and not _known_reason(reason):
        reasons.append(f"SCRUB_UNKNOWN_STATUS:{reason}")

    # B2 vocabulary can also arrive as a reason/problem on a legacy status.
    for token in list(problems) + ([reason] if isinstance(reason, str) else []):
        if _base(token) in ALERT_REASON_BASES and token not in reasons:
            reasons.append(token)

    # Match the shared limits constant: round(2048 * 0.8) = 1638. ceil()
    # would give 1639 because 2048 * 0.8 is 1638.4000000000001 in binary.
    alarm_at = round(segment_cap * alarm_fraction)
    facts["capacity_alarm_segments"] = alarm_at
    if isinstance(segment_count, int) and segment_count >= alarm_at:
        reasons.append(f"CAPACITY_ALARM:{segment_count}/{segment_cap}")

    level = "ALERT" if reasons else "OK"
    if level == "OK" and status in LEGACY_STATUSES:
        # Legacy v1 threshold stays gap>=6: v1 does not prove the prefix, so
        # the new 30-segment threshold must NOT be applied to its output.
        if problems == ["ANCHOR_MISMATCH"]:
            level = "WARN"
            reasons.append("ANCHOR_STALE")
            if gap is not None and gap >= stale_segments:
                reasons.append(f"ANCHOR_STALE_DEEP:{gap}seg")
        elif gap is not None and gap >= stale_segments:
            level = "WARN"
            reasons.append(f"ANCHOR_STALE_DEEP:{gap}seg")
    elif level == "OK" and status == "PASS_GROWTH":
        info.append("PASS_GROWTH")
        if gap is not None and gap > 0:
            info.append(f"ANCHOR_STALE:{gap}seg")
        # Prefix verified + tail valid. A shallow gap is normal rotation: OK
        # with INFO only. Without a readable gap we cannot prove < threshold,
        # so keep the conservative WARN.
        if gap is None:
            level = "WARN"
            reasons.append("PASS_GROWTH")
        elif gap >= deep_segments:
            level = "WARN"
            reasons.append(f"ANCHOR_STALE_DEEP:{gap}seg")
    elif level == "OK" and status == "ANCHOR_STALE_DEEP":
        level = "WARN"
        reasons.append("ANCHOR_STALE_DEEP" if gap is None
                       else f"ANCHOR_STALE_DEEP:{gap}seg")
    elif level == "OK" and status in ALERT_STATUSES:
        level = "ALERT"
        reasons.append(status)
    return {"level": level, "reasons": reasons, "info": info, "facts": facts,
            "segment_count": segment_count}


def _load_env_file(path: Path) -> None:
    """Same contract as `screener_v33.telegram_notifier.load_env_file`.

    Existing environment variables always win, and values are never logged.
    """
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return
    for raw in lines:
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and not os.environ.get(key, "").strip():
            os.environ[key] = value


def _route_system(env_file: Path | None = None) -> tuple[str, str, int | None] | None:
    """Resolve ONLY the SYSTEM topic of the existing group.

    The SYSTEM destination is the family thread (`TELEGRAM_THREAD_SYSTEM` /
    `TELEGRAM_SYSTEM_THREAD_ID`) inside the existing chat. Without an explicit
    SYSTEM thread there is no guarantee the message lands in System rather than
    General or a signal/dev topic, so nothing is sent.
    """
    if env_file is not None:
        _load_env_file(env_file)
    token = (os.environ.get("TELEGRAM_BOT_TOKEN")
             or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
             or os.environ.get("TELEGRAM_TOKEN") or "").strip()
    chat = (os.environ.get("TELEGRAM_CHAT_SYSTEM")
            or os.environ.get("TELEGRAM_SYSTEM_CHAT_ID")
            or os.environ.get("TELEGRAM_CHAT_ID")
            or os.environ.get("TELEGRAM_SPOT_CHAT_ID") or "").strip()
    raw = (os.environ.get("TELEGRAM_THREAD_SYSTEM")
           or os.environ.get("TELEGRAM_SYSTEM_THREAD_ID") or "").strip()
    if not token or not chat or not raw:
        return None
    try:
        thread = int(raw)
    except ValueError:
        return None
    return token, chat, thread


def build_payload(chat_id: str, text: str, thread_id: int | None) -> dict:
    """Telegram Bot API payload: HTML parse mode, no link preview, ≤4096 chars."""
    payload = {"chat_id": chat_id, "text": text[:4096], "parse_mode": "HTML",
               "disable_web_page_preview": True}
    if thread_id is not None:
        payload["message_thread_id"] = thread_id
    return payload


def send_system_message(text: str, timeout: int = 15,
                        env_file: Path | None = None) -> dict:
    route = _route_system(env_file)
    if route is None:
        return {"ok": False, "reason": "TELEGRAM_SYSTEM_ROUTE_MISSING"}
    token, chat, thread = route
    payload = build_payload(chat, text, thread)
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = json.loads(response.read())
    except (urllib.error.URLError, ValueError, OSError) as exc:
        return {"ok": False, "reason": f"TELEGRAM_SEND_ERROR:{type(exc).__name__}"}
    if not body.get("ok"):
        return {"ok": False, "reason": "TELEGRAM_API_REJECTED"}
    return {"ok": True, "reason": "DELIVERED",
            "message_id": (body.get("result") or {}).get("message_id"),
            "chat_id_suffix": str(chat)[-4:], "message_thread_id": thread}


def _cooldown_hours(level: str, args) -> float:
    return args.warn_cooldown_hours if level == "WARN" else args.alert_cooldown_hours


def _benign_warn(reasons) -> bool:
    """True when a WARN carried no actionable condition (rotation INFO).

    v2 briefly mapped PASS_GROWTH to WARN. Those notifications, and the shallow
    legacy ANCHOR_STALE one, are not worth a RECOVERY message when the state
    falls back to OK; an ALERT or a deep gap is.
    """
    if not reasons:
        return False
    if any(str(r).startswith("ANCHOR_STALE_DEEP") for r in reasons):
        return False
    return all(str(r) in ("PASS_GROWTH", "ANCHOR_STALE")
               or str(r).startswith("ANCHOR_STALE:") for r in reasons)


def should_notify(result: dict, state: dict, *, now: datetime, args) -> dict:
    """Decide whether to send, keeping notifications change-driven (no spam)."""
    level = result["level"]
    signature = f"{level}|" + ",".join(sorted(result["reasons"]))
    notified_signature = state.get("last_notified_signature")
    last_level = state.get("last_level")
    decision = {"notify": False, "kind": None, "signature": signature}

    if level == "OK":
        if not state.get("last_notified_reasons"):
            return decision
        if last_level == "ALERT" or (last_level == "WARN"
                                      and not _benign_warn(state["last_notified_reasons"])):
            decision.update(notify=True, kind="RECOVERY")
        return decision

    if signature != notified_signature:
        decision.update(notify=True, kind="NEW_" + level)
        return decision

    if level == "WARN" and not any(r.startswith("ANCHOR_STALE_DEEP") for r in result["reasons"]):
        # Benign rotation with a shallow anchor gap: one message per change only.
        return decision

    sent_at = state.get("last_notified_at")
    if sent_at:
        try:
            previous = datetime.fromisoformat(sent_at)
            if previous.tzinfo is None:
                previous = previous.replace(tzinfo=timezone.utc)
            if now - previous < timedelta(hours=_cooldown_hours(level, args)):
                return decision
        except ValueError:
            pass
    decision.update(notify=True, kind="REMINDER_" + level)
    return decision


def format_message(result: dict, decision: dict) -> str:
    level = result["level"]
    reasons = ", ".join(html.escape(r) for r in result["reasons"])
    facts = result["facts"]
    kind = decision["kind"]
    if kind == "RECOVERY":
        head = "✅ <b>Native ledger scrub pulih</b>"
    elif level == "ALERT":
        head = "🚨 <b>Native ledger scrub ALERT</b>"
    else:
        head = "⚠️ <b>Native ledger scrub WARN</b>"
    lines = [head, f"• Alasan: <code>{reasons}</code>"]
    if facts.get("segment_count") is not None:
        lines.append(f"• Segmen: {facts['segment_count']} · record: {facts.get('record_count')}")
    if facts.get("anchor_segment_count") is not None:
        lines.append(f"• Anchor: seg-{facts['anchor_segment_count']}"
                     f" · selisih: {facts.get('anchor_segment_gap')}")
    if facts.get("capacity_alarm_segments"):
        lines.append(f"• Kapasitas: alarm di {facts['capacity_alarm_segments']} segmen")
    if kind and kind.startswith("REMINDER"):
        lines.append("<i>Peringatan berulang (cooldown); bukan pesan baru.</i>")
    if level == "WARN" and any(r.startswith("ANCHOR_STALE") for r in result["reasons"]):
        lines.append("Rotasi sah: jalankan scrub bersih lalu "
                     "<code>--advance-anchor</code>.")
    lines.append(f"<i>{MODEL}</i>")
    return "\n".join(lines)


def run_scrub(args) -> tuple[dict | None, int, bool]:
    """Run the read-only scrub. Returns (report, returncode, timed_out).

    `subprocess.run(timeout=...)` kills and reaps the child before raising
    `TimeoutExpired`, so no scrub process is left behind.
    """
    release_root = Path(os.environ.get("SPOT_V4_RELEASE_ROOT",
                                       str(args.release_root))).resolve()
    python = release_root / "venv/bin/python"
    tool = release_root / "app/scripts/ops/spot_v4_native_ledger_scrub_v1.py"
    if not python.exists() or not tool.exists():
        return None, 127, False
    command = [str(python), str(tool), "--root", str(args.root),
               "--anchor-dir", str(args.anchor_dir)]
    env = dict(os.environ)
    env["PYTHONPATH"] = str(release_root / "app")
    try:
        completed = subprocess.run(command, capture_output=True, text=True,
                                   timeout=args.timeout_seconds, env=env)
    except subprocess.TimeoutExpired:
        return None, 124, True
    report = None
    for line in reversed((completed.stdout or "").strip().splitlines()):
        line = line.strip()
        if line.startswith("{") and line.endswith("}"):
            try:
                report = json.loads(line)
                break
            except ValueError:
                continue
    return report, completed.returncode, False


def read_anchor_segment_count(anchor_dir: Path) -> int | None:
    try:
        payload = json.loads((anchor_dir / ANCHOR_NAME).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    value = payload.get("segment_count")
    return value if isinstance(value, int) else None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=DEFAULT_LEDGER)
    parser.add_argument("--anchor-dir", type=Path, default=DEFAULT_ANCHOR_DIR)
    parser.add_argument("--state-dir", type=Path, default=None,
                        help="explicit state dir; omit to auto-create under /tmp")
    parser.add_argument("--release-root", type=Path, default=DEFAULT_RELEASE_ROOT)
    parser.add_argument("--segment-cap", type=int, default=512)
    parser.add_argument("--alarm-fraction", type=float, default=0.8)
    parser.add_argument("--stale-segments", type=int, default=6)
    parser.add_argument("--alert-cooldown-hours", type=float, default=12.0)
    parser.add_argument("--warn-cooldown-hours", type=float, default=24.0)
    parser.add_argument("--timeout-seconds", type=int, default=600)
    parser.add_argument("--env-file", type=Path, default=DEFAULT_ENV_FILE)
    parser.add_argument("--notify", action="store_true",
                        help="opt in to SYSTEM alerts (production root only)")
    parser.add_argument("--no-notify", action="store_true",
                        help="kept for compatibility; notifications are off by default")
    args = parser.parse_args(argv)
    args.state_dir, state_guard = resolve_state_dir(args.root, args.state_dir)

    report, returncode, timed_out = run_scrub(args)
    result = classify(report, returncode, segment_cap=args.segment_cap,
                      alarm_fraction=args.alarm_fraction,
                      anchor_segment_count=read_anchor_segment_count(args.anchor_dir),
                      stale_segments=args.stale_segments, timed_out=timed_out)

    now = datetime.now(timezone.utc)
    state_path = args.state_dir / "notify_state.json"
    try:
        state = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        state = {}

    decision = should_notify(result, state, now=now, args=args)
    notify_allowed = (args.notify and not args.no_notify
                      and is_production_root(args.root))
    delivery = {"notify": decision["notify"], "kind": decision["kind"],
                "sent": False, "reason": "NOT_ATTEMPTED"}
    if decision["notify"] and not notify_allowed:
        delivery["reason"] = ("NOTIFY_DISABLED_DEFAULT" if not args.notify
                              else "NON_PRODUCTION_NOTIFY_SUPPRESSED")
    elif decision["notify"]:
        delivery = send_system_message(format_message(result, decision),
                                       env_file=args.env_file)
        delivery["kind"] = decision["kind"]
        if delivery.get("ok"):
            state["last_notified_signature"] = decision["signature"]
            state["last_notified_at"] = now.isoformat()
            state["last_notified_reasons"] = result["reasons"]
    elif not decision["notify"]:
        delivery["reason"] = "SUPPRESSED_NO_CHANGE_OR_COOLDOWN"

    status = {
        "model": MODEL, "evaluated_at": now.isoformat(),
        "level": result["level"], "reasons": result["reasons"],
        "info": result.get("info", []),
        "signature": decision["signature"], **result["facts"],
        "notification": delivery,
        "state_dir_guard": state_guard,
        "ledger_root": str(args.root), "anchor_dir": str(args.anchor_dir),
        "authority": "OPERATIONS_READ_ONLY", "ledger_write": False,
        "anchor_write": False, "strategy_mutation": False,
        "paper_mutation": False, "telegram_signal_mutation": False,
    }
    _atomic_json(args.state_dir / "status.json", status)
    _atomic_json(state_path, {**state, "last_level": result["level"],
                              "last_reasons": result["reasons"],
                              "last_evaluated_at": now.isoformat()})
    print(json.dumps(status, sort_keys=True))
    return 3 if result["level"] == "ALERT" else 0


if __name__ == "__main__":
    sys.exit(main())
