#!/usr/bin/env python3
"""H4 read-only ledger health monitor.

Checks: scheduled scrub status, anchor gap, capacity, local + remote backup
status, disk space, and the latest writer cycle. Writes only its own verdict
(file and/or stdout) and notifies through the existing SYSTEM Telegram route.
Never writes to the ledger, anchor, backup, or units.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "SPOT_V4_LEDGER_HEALTH_MONITOR_V1"
MAX_STATUS_AGE_HOURS = 30
MAX_WRITER_AGE_MINUTES = 20
CAPACITY_ALARM_SEGMENTS = 1638
MAX_SEGMENTS = 2048


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _read_json(path: Path) -> dict | None:
    try:
        document = json.loads(path.read_text())
        return document if isinstance(document, dict) else None
    except (OSError, ValueError):
        return None


def _age_hours(document: dict | None) -> float | None:
    if not document:
        return None
    stamp = (document.get("evaluated_at") or document.get("generated_at")
             or document.get("at"))
    if not stamp:
        return None
    try:
        moment = dt.datetime.fromisoformat(str(stamp).replace("Z", "+00:00"))
    except ValueError:
        return None
    return round((_now() - moment).total_seconds() / 3600.0, 3)


def _telegram_route() -> tuple[str, str, int | None] | None:
    token = (os.environ.get("TELEGRAM_BOT_TOKEN")
             or os.environ.get("TELEGRAM_SPOT_BOT_TOKEN")
             or os.environ.get("TELEGRAM_TOKEN") or "").strip()
    chat = (os.environ.get("TELEGRAM_CHAT_SYSTEM")
            or os.environ.get("TELEGRAM_SYSTEM_CHAT_ID")
            or os.environ.get("TELEGRAM_CHAT_ID") or "").strip()
    raw = (os.environ.get("TELEGRAM_THREAD_SYSTEM")
           or os.environ.get("TELEGRAM_SYSTEM_THREAD_ID") or "").strip()
    if not (token and chat and raw):
        return None
    try:
        return token, chat, int(raw)
    except ValueError:
        return None


def notify(text: str) -> dict:
    route = _telegram_route()
    if route is None:
        return {"sent": False, "reason": "TELEGRAM_SYSTEM_ROUTE_MISSING"}
    token, chat, thread = route
    payload = {"chat_id": chat, "text": text[:4096], "parse_mode": "HTML",
               "disable_web_page_preview": True}
    if thread is not None:
        payload["message_thread_id"] = thread
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=json.dumps(payload).encode(), method="POST",
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = json.loads(response.read())
    except (urllib.error.URLError, ValueError, OSError) as exc:
        return {"sent": False, "reason": f"SEND_ERROR:{type(exc).__name__}"}
    return {"sent": bool(body.get("ok")),
            "reason": "DELIVERED" if body.get("ok") else "API_REJECTED"}


def collect(*, ledger_root: Path, anchor_dir: Path, state_dir: Path,
            backup_status: Path, scrub_status: Path,
            writer_diag: Path, remote_configured: bool,
            remote_status: Path | None = None) -> dict:
    problems: list[str] = []
    warnings: list[str] = []
    info: dict = {}
    scrub = _read_json(scrub_status)
    if scrub is None:
        problems.append("SCRUB_STATUS_MISSING")
    else:
        info["scrub"] = {"level": scrub.get("level"),
                         "status": scrub.get("status"),
                         "age_hours": _age_hours(scrub),
                         "problems": scrub.get("problems", [])}
        if scrub.get("level") in ("ALERT", "WARN"):
            problems.append(f"SCRUB_{scrub.get('level')}")
        age = info["scrub"]["age_hours"]
        if age is not None and age > MAX_STATUS_AGE_HOURS:
            problems.append(f"SCRUB_STATUS_STALE:{age}h")

    status = _read_json(ledger_root / "native_ledger_meta/segment_manifest.json")
    segments = len(status.get("segments", [])) if status else None
    anchor = _read_json(anchor_dir / "native-ledger-manifest-anchor.json")
    anchor_segments = anchor.get("segment_count") if anchor else None
    info["segment_count"] = segments
    info["anchor_segment_count"] = anchor_segments
    if segments is None:
        problems.append("MANIFEST_UNREADABLE")
    else:
        if segments >= MAX_SEGMENTS:
            problems.append(f"CAPACITY_FULL:{segments}/{MAX_SEGMENTS}")
        elif segments >= CAPACITY_ALARM_SEGMENTS:
            problems.append(f"CAPACITY_ALARM:{segments}/{MAX_SEGMENTS}")
        info["capacity"] = {"segments": segments, "alarm": CAPACITY_ALARM_SEGMENTS,
                            "max": MAX_SEGMENTS}
        if isinstance(anchor_segments, int):
            gap = segments - anchor_segments
            info["anchor_gap"] = gap
            if gap < 0:
                problems.append("LEDGER_SHORTER_THAN_ANCHOR")
            elif gap >= 30:
                problems.append(f"ANCHOR_STALE_DEEP:{gap}seg")

    try:
        usage = shutil.disk_usage(ledger_root)
        free_percent = round(100.0 * usage.free / usage.total, 2)
        info["disk"] = {"free_bytes": usage.free, "total_bytes": usage.total,
                        "free_percent": free_percent}
        if free_percent < 10:
            problems.append(f"DISK_LOW:{free_percent}%")
    except OSError:
        problems.append("DISK_UNREADABLE")

    backup = _read_json(backup_status)
    if backup is None:
        problems.append("BACKUP_STATUS_MISSING")
    else:
        info["backup"] = {"level": backup.get("level"),
                          "used_percent": backup.get("used_percent"),
                          "alarm_80": backup.get("alarm_80"),
                          "age_hours": _age_hours(backup),
                          "mode": backup.get("mode")}
        if backup.get("level") == "FAIL":
            problems.append("BACKUP_FAILED")
        if backup.get("alarm_80"):
            # The budget alarm is not a failure (the backup exit code is 0).
            warnings.append("BACKUP_ALARM_80")
        age = info["backup"]["age_hours"]
        if age is not None and age > MAX_STATUS_AGE_HOURS:
            problems.append(f"BACKUP_STATUS_STALE:{age}h")
    info["backup_remote"] = "configured" if remote_configured else "not_configured"
    if remote_configured:
        # Remote problems are warnings only: a network or off-host failure must
        # never turn a healthy writer/scrub into a ledger failure.
        remote = _read_json(remote_status) if remote_status else None
        if remote is None:
            info["remote"] = {"status": "MISSING"}
            warnings.append("REMOTE_STATUS_MISSING")
        else:
            check = remote.get("restore_check") or {}
            used = remote.get("used_percent")
            info["remote"] = {
                "status": remote.get("status"),
                "age_hours": _age_hours(remote),
                "used_percent": used,
                "restore_segment": check.get("segment"),
                "restore_ok": check.get("ok"),
                "problems": remote.get("problems", []),
            }
            if remote.get("status") == "FAIL":
                warnings.append("REMOTE_BACKUP_FAILED")
            if isinstance(used, (int, float)):
                if used > 100:
                    warnings.append(f"REMOTE_BUDGET_FULL:{used}%")
                elif used >= 80:
                    warnings.append(f"REMOTE_BUDGET_ALARM_80:{used}%")
            if "restore_check" in remote and check.get("ok") is False:
                warnings.append("REMOTE_RESTORE_FAILED")
            age = info["remote"]["age_hours"]
            if age is not None and age > MAX_STATUS_AGE_HOURS:
                warnings.append(f"REMOTE_STATUS_STALE:{age}h")

    writer = _read_json(writer_diag)
    if writer is None:
        problems.append("WRITER_DIAGNOSTICS_MISSING")
    else:
        info["writer"] = {"status": writer.get("status"),
                          "age_hours": _age_hours(writer),
                          "segment_count": writer.get("native_watch_segment_count")}
        if writer.get("status") != "PASS_RESEARCH_STAGE_RECEIPT_CYCLE":
            problems.append(f"WRITER_CYCLE:{writer.get('status')}")
        age = info["writer"]["age_hours"]
        if age is not None and age * 60 > MAX_WRITER_AGE_MINUTES:
            problems.append(f"WRITER_STALE:{age}h")
        if (isinstance(segments, int)
                and isinstance(writer.get("native_watch_segment_count"), int)
                and writer["native_watch_segment_count"] < segments - 1):
            problems.append("WRITER_SEGMENT_COUNT_REGRESSION")

    return {
        "model": MODEL,
        "evaluated_at": _now().isoformat().replace("+00:00", "Z"),
        "status": "FAIL" if problems else "PASS",
        "problems": problems,
        "warnings": warnings,
        "info": info,
        "authority": "OPERATIONS_READ_ONLY",
        "ledger_write": False,
        "anchor_write": False,
        "paper_only": True,
        "state_dir": str(state_dir),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--ledger-root", required=True, type=Path)
    parser.add_argument("--anchor-dir", required=True, type=Path)
    parser.add_argument("--state-dir", required=True, type=Path)
    parser.add_argument("--backup-status-dir", type=Path,
                        default=Path("/var/lib/bottrade-spot-ledger-backup"))
    parser.add_argument("--scrub-status-dir", type=Path,
                        default=Path("/var/lib/bottrade-spot-ledger-scrub"))
    parser.add_argument("--remote-configured", action="store_true")
    parser.add_argument("--remote-status-file", type=Path,
                        default=Path("/var/lib/bottrade-spot-ledger-backup-remote/status.json"))
    parser.add_argument("--no-notify", action="store_true")
    args = parser.parse_args(argv)
    result = collect(
        ledger_root=args.ledger_root, anchor_dir=args.anchor_dir,
        state_dir=args.state_dir,
        backup_status=args.backup_status_dir / "status.json",
        scrub_status=args.scrub_status_dir / "status.json",
        writer_diag=args.ledger_root / "stage_provenance_cycle_diagnostics.json",
        remote_configured=args.remote_configured,
        remote_status=args.remote_status_file)
    args.state_dir.mkdir(parents=True, exist_ok=True)
    verdict_path = args.state_dir / "health_verdict.json"
    temporary = verdict_path.with_suffix(".tmp")
    temporary.write_text(json.dumps(result, sort_keys=True, indent=2))
    temporary.chmod(0o600)
    temporary.replace(verdict_path)
    if not args.no_notify and result["status"] == "FAIL":
        result["notification"] = notify(
            "<b>ledger health FAIL</b>\n" + ", ".join(result["problems"]))
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
