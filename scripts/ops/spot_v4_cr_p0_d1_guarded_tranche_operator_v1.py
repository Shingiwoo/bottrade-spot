#!/usr/bin/env python3
"""Operator-gated, one-tranche D1 recovery in the EXISTING Capital Rotation owner.

Preview is read-only. Actual writes require explicit root, verified protected
Git release, exact commit, passing ORIGINAL resource limits and a backup.
Never schedules or mutates canonical PAPER/READY/BE/Telegram/live trading.
"""
from __future__ import annotations

import argparse
from datetime import UTC, date, datetime, timedelta
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import uuid

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.spot_v4_capital_rotation_dq1b_bounded_resume_v1 import (
    DEFAULT_DATA_ROOT, MAX_MISSING_DAYS, MAX_SYMBOLS, DAY_MS,
    SYMBOL_RE, _read_current_daily_cutoffs, _day_from_cutoff,
    check_host_resources, verify_recovered,
)

MODEL = "SPOT_V4_CR_D1_GUARDED_TRANCHE_OPERATOR_V1"
TRUSTED_PREFIX = Path("/opt/spot-v4-trusted-releases")
TRUSTED_PRODUCER_VENV = Path("/home/coin_screener_v4_0_0_rc1_1/.venv")
TRUSTED_PRODUCER_PYTHON = TRUSTED_PRODUCER_VENV / "bin/python"


def _trusted_producer_python(repo: Path) -> str:
    """Audit root-owned interpreter/site-packages before any D1 write."""
    if os.geteuid() != 0:
        raise RuntimeError("EXECUTION_REFUSED_ROOT_REQUIRED")
    venv = TRUSTED_PRODUCER_VENV
    exe = TRUSTED_PRODUCER_PYTHON
    if not exe.exists() or not exe.resolve().is_file():
        raise RuntimeError("EXECUTION_REFUSED_PRODUCER_INTERPRETER_MISSING")
    # The trusted venv is root-owned and nonroot cannot replace its contents
    # or any parent directory; python itself resolves to root-owned /usr/bin.
    for parent in [venv, *venv.parents, exe.resolve(), *exe.resolve().parents]:
        st = parent.stat()
        if st.st_uid != 0 or st.st_mode & 0o022:
            raise RuntimeError("EXECUTION_REFUSED_WRITABLE_INTERPRETER_ANCESTOR")
    for item in venv.rglob("*"):
        if item.is_symlink():
            dest = item.resolve()
            if not (dest.is_relative_to(venv) or dest.is_relative_to(Path("/usr/bin"))):
                raise RuntimeError("EXECUTION_REFUSED_EXTERNAL_PYTHON_DEPENDENCY_LINK")
        st = item.stat()
        if st.st_uid != 0 or st.st_mode & 0o022:
            raise RuntimeError("EXECUTION_REFUSED_WRITABLE_PYTHON_DEPENDENCY")
    probe = (
        "import sys;sys.path.insert(0,sys.argv[1]);"
        "import pandas,requests;"
        "from screener_v33.spot_v4.capital_rotation_history_v1 "
        "import backfill_symbol_interval;"
        "print('PRODUCER_IMPORT_READY')"
    )
    proc = subprocess.run(
        [str(exe), "-I", "-c", probe, str(repo)],
        capture_output=True, text=True, timeout=25,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if proc.returncode != 0 or "PRODUCER_IMPORT_READY" not in proc.stdout:
        raise RuntimeError("EXECUTION_REFUSED_PRODUCER_DEPENDENCIES_NOT_READY")
    return str(exe)



BACKUP_PREFIX = Path("/var/backups/spot-v4-cr-d1-tranches/d1-operator-private-backups-v1")
LOCK_PATH = Path("/run/lock/spot-v4-cr-d1-tranche.lock")


def build_batch_plan(
    root: Path, symbols: list[str], expected: date, end: date,
    now: datetime, resources: dict,
) -> dict:
    if now.tzinfo is None:
        raise ValueError("UTC_TIMEZONE_REQUIRED")
    current = now.astimezone(UTC)
    if not 1 <= len(symbols) <= MAX_SYMBOLS or len(set(symbols)) != len(symbols):
        raise ValueError("SYMBOLS_MUST_BE_UNIQUE_1_TO_10")
    if any(not isinstance(s, str) or SYMBOL_RE.fullmatch(s) is None for s in symbols):
        raise ValueError("INVALID_SYMBOL")
    days = (end - expected).days
    if days < 1 or days > MAX_MISSING_DAYS:
        raise ValueError("CHUNK_DAYS_MUST_BE_1_TO_4")
    if end >= current.date():
        raise ValueError("TARGET_CANDLE_MUST_BE_CLOSED_UTC")

    issues = []
    checks = []
    for symbol in symbols:
        try:
            bars = _read_current_daily_cutoffs(root, symbol, current)
            top = max(bars) if bars else None
            actual = _day_from_cutoff(top).isoformat() if top is not None else None
            connected = bool(top is not None and all(
                top - i * DAY_MS in bars for i in range(8)
            ))
            status = (
                "PASS" if actual == expected.isoformat() and connected
                else "CUTOFF_MISMATCH" if actual != expected.isoformat()
                else "EIGHT_D1_HISTORY_NOT_CONTIGUOUS"
            )
            if status != "PASS":
                issues.append(symbol + ":" + status)
            checks.append({"symbol": symbol, "current_last_closed": actual,
                           "eight_prior_candles_contiguous": connected,
                           "status": status})
        except (OSError, ValueError, KeyError, OverflowError) as exc:
            issues.append(symbol + ":ARCHIVE_INVALID")
            checks.append({"symbol": symbol, "status": "ARCHIVE_INVALID",
                           "error_type": type(exc).__name__})

    if resources.get("passed") is not True:
        issues.extend("RESOURCE:" + str(x) for x in
                      resources.get("reasons", ["GATE_UNAVAILABLE"]))
    return {
        "model": MODEL,
        "mode": "PREVIEW_ONLY",
        "evaluated_at": current.isoformat(),
        "symbols": symbols,
        "expected_last_closed_utc": expected.isoformat(),
        "start_utc": (expected + timedelta(days=1)).isoformat(),
        "end_utc": end.isoformat(),
        "closed_days": days,
        "max_closed_days": MAX_MISSING_DAYS,
        "symbol_preflight": checks,
        "resource_gate": resources,
        "eligible_at_preview": len(issues) == 0,
        "blocked_reasons": issues,
        "execution_allowed": False,
        "requires_root_exact_sha_ack": True,
        "writes_without_explicit_execute": False,
        "producer": "EXISTING_SPOT_V4_CAPITAL_ROTATION_BACKFILL_V1",
        "intervals": ["1d"],
        "workers": 1,
        "rest_tail": False,
        "new_collector": False,
        "new_scheduler": False,
        "trading_authority": "NONE",
    }


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _trusted_checkout(repo: Path, approved_sha: str) -> None:
    if os.geteuid() != 0:
        raise RuntimeError("EXECUTION_REFUSED_ROOT_REQUIRED")
    target = repo.resolve(strict=True)
    if not target.is_relative_to(TRUSTED_PREFIX) or target == TRUSTED_PREFIX:
        raise RuntimeError("EXECUTION_REFUSED_NONTRUSTED_GIT_SOURCE")
    # A root-only checkout prevents any lower-privileged source replacement.
    cur = target
    while True:
        st = cur.stat()
        if st.st_uid != 0 or st.st_mode & 0o077:
            raise RuntimeError("EXECUTION_REFUSED_UNTRUSTED_PARENT:" + str(cur))
        if cur == TRUSTED_PREFIX:
            break
        cur = cur.parent
    for rel in (
        "scripts/spot_v4_capital_rotation_backfill_v1.py",
        "scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py",
        "scripts/ops/spot_v4_cr_p0_d1_guarded_tranche_operator_v1.py",
        "screener_v33/spot_v4/capital_rotation_history_v1.py",
    ):
        file = target / rel
        if file.is_symlink() or file.stat().st_uid != 0 or file.stat().st_mode & 0o022:
            raise RuntimeError("EXECUTION_REFUSED_UNTRUSTED_DEPENDENCY:" + rel)
    code = subprocess.check_output(
        ["git", "-C", str(target), "rev-parse", "HEAD"],
        text=True, timeout=5,
    ).strip()
    if code != approved_sha:
        raise RuntimeError("EXECUTION_REFUSED_GIT_SHA_MISMATCH")
    dirty = subprocess.check_output(
        ["git", "-C", str(target), "status", "--porcelain", "--untracked-files=no"],
        text=True, timeout=6,
    ).strip()
    if dirty:
        raise RuntimeError("EXECUTION_REFUSED_DIRTY_RELEASE")


def _targets(root: Path, symbols: list[str], start: date, end: date) -> dict[str, Path]:
    """Include EVERY monthly partition the canonical D1 producer can touch."""
    if end < start or (end - start).days >= MAX_MISSING_DAYS:
        raise ValueError("BACKUP_WINDOW_NOT_BOUNDED")
    # Keep backup inventory independent of the market-analysis package:
    # importing its __init__ may require pandas even though date math does not.
    months = []
    month = start.replace(day=1)
    last_month = end.replace(day=1)
    while month <= last_month:
        months.append(month)
        month = date(month.year + (month.month // 12), month.month % 12 + 1, 1)
    base = root / "market/binance/spot/capital_rotation_v1"
    targets = {}
    for sym in symbols:
        for month in months:
            rel = f"normalized/1d/{sym}/{sym}-1d-{month:%Y-%m}.csv.gz"
            targets[rel] = base / rel
        rel = f"manifests/1d/{sym}.json"
        targets[rel] = base / rel
    return targets


def _backup(root: Path, symbols: list[str], start: date, end: date) -> tuple[Path, dict]:
    tx = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:10]
    # The shared 0755 receipt directory is not a valid backup target.
    # Create a dedicated root-only 0700 child; NEVER relax permissions of
    # the shared parent or silently chmod a preexisting untrusted directory.
    if BACKUP_PREFIX.is_symlink():
        raise RuntimeError("UNTRUSTED_BACKUP_ROOT")
    BACKUP_PREFIX.mkdir(parents=True, exist_ok=True, mode=0o700)
    if (BACKUP_PREFIX.is_symlink() or BACKUP_PREFIX.stat().st_uid != 0
            or BACKUP_PREFIX.stat().st_mode & 0o077):
        raise RuntimeError("UNTRUSTED_BACKUP_ROOT")
    folder = BACKUP_PREFIX / tx
    folder.mkdir(mode=0o700)
    manifest = {}
    for rel, file in _targets(root, symbols, start, end).items():
        if file.is_symlink():
            raise RuntimeError("SYMLINK_DATA_TARGET_BLOCKED")
        item = {"existed": file.is_file()}
        if file.is_file():
            if file.stat().st_size > 2_000_000:
                raise RuntimeError("ARCHIVE_TARGET_OVER_2MB_REVIEW_REQUIRED")
            item["sha256"] = _sha(file)
            item["original_uid"] = file.stat().st_uid
            item["original_gid"] = file.stat().st_gid
            item["original_mode"] = file.stat().st_mode & 0o777
            output = folder / rel
            output.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(file, output)
            if _sha(output) != item["sha256"]:
                raise RuntimeError("BACKUP_COPY_INVALID")
        manifest[rel] = item
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return folder, manifest


def _rollback(root: Path, start: date, end: date, symbols: list[str],
              backup: Path, manifest: dict) -> None:
    for rel, target in _targets(root, symbols, start, end).items():
        was = manifest[rel]
        if target.is_symlink():
            raise RuntimeError("ROLLBACK_MANUAL_SYMLINK_TARGET:" + rel)
        if was["existed"]:
            src = backup / rel
            if _sha(src) != was["sha256"]:
                raise RuntimeError("ROLLBACK_MANUAL_CORRUPT_BACKUP:" + rel)
            temporary = target.with_name("." + target.name + ".rollback")
            if temporary.exists():
                raise RuntimeError("ROLLBACK_MANUAL_TEMP_CONFLICT:" + rel)
            shutil.copy2(src, temporary)
            # Root-owned backup preserves bytes, not original file ownership.
            # Restore the original owner's metadata before the atomic swap.
            if os.geteuid() == 0:
                os.chown(temporary, was["original_uid"], was["original_gid"])
            os.chmod(temporary, was["original_mode"])
            os.replace(temporary, target)
        elif target.exists():
            target.unlink()
    for rel, target in _targets(root, symbols, start, end).items():
        item = manifest[rel]
        if item["existed"]:
            if _sha(target) != item["sha256"]:
                raise RuntimeError("ROLLBACK_HASH_VERIFICATION_FAILED:" + rel)
            if target.stat().st_mode & 0o777 != item["original_mode"]:
                raise RuntimeError("ROLLBACK_MODE_VERIFICATION_FAILED:" + rel)
            if os.geteuid() == 0 and (
                target.stat().st_uid != item["original_uid"]
                or target.stat().st_gid != item["original_gid"]
            ):
                raise RuntimeError("ROLLBACK_OWNER_VERIFICATION_FAILED:" + rel)


def _run(args: argparse.Namespace, now: datetime) -> int:
    if args.execute and (not args.ack_research_writes or not args.approved_source_sha):
        raise SystemExit("EXECUTION_REFUSED_EXPLICIT_ACK_AND_SHA_REQUIRED")
    if args.execute and args.data_root.resolve() != DEFAULT_DATA_ROOT:
        raise SystemExit("EXECUTION_REFUSED_NONCANONICAL_DATA_ROOT")

    plan = build_batch_plan(
        args.data_root, args.symbols, args.expected_last_date,
        args.tranche_end, now, check_host_resources(args.data_root),
    )
    print(json.dumps(plan, indent=2, sort_keys=True), flush=True)
    if not args.execute:
        print("NO_EXECUTION_PREVIEW_NO_NETWORK_NO_WRITES", flush=True)
        return 0
    if not plan["eligible_at_preview"]:
        raise SystemExit("EXECUTION_REFUSED_PREVIEW_GATE_HOLD")
    repo = Path(__file__).resolve().parents[2]
    _trusted_checkout(repo, args.approved_source_sha)
    if args.evaluated_at:
        raise SystemExit("EXECUTION_REFUSED_FIXTURE_TIME_ON_WRITER")
    producer_python = _trusted_producer_python(repo)
    with LOCK_PATH.open("a+") as lock:
        fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        # Natural timer and other write owners remain untouched. This shared
        # lock prevents other invocations of *this* guard from racing.
        final = build_batch_plan(
            DEFAULT_DATA_ROOT, args.symbols, args.expected_last_date,
            args.tranche_end, datetime.now(UTC),
            check_host_resources(DEFAULT_DATA_ROOT),
        )
        if not final["eligible_at_preview"]:
            raise RuntimeError("EXECUTION_REFUSED_FINAL_RESOURCE_OR_SOURCE_GATE")
        backup, originals = _backup(DEFAULT_DATA_ROOT, args.symbols,
                                    args.expected_last_date + timedelta(days=1),
                                    args.tranche_end)
        command = [
            producer_python, "-I", str(repo / "scripts/spot_v4_capital_rotation_backfill_v1.py"),
            "--data-root", str(DEFAULT_DATA_ROOT),
            "--state-root", str(backup / "producer_receipts"),
            "--start", final["start_utc"], "--archive-end", final["end_utc"],
            "--intervals", "1d", "--workers", "1", "--no-rest-tail",
            "--retries", "1", "--timeout", "20",
            "--symbols", *args.symbols,
            "--source-git-sha", args.approved_source_sha,
        ]
        try:
            produced = subprocess.run(
                command, cwd=repo, check=False, timeout=150,
                env={"PATH": "/usr/bin:/bin", "HOME": "/root",
                     "PYTHONDONTWRITEBYTECODE": "1", "LANG": "C.UTF-8"},
            )
            if produced.returncode:
                raise RuntimeError(f"EXISTING_PRODUCER_NONZERO:{produced.returncode}")
            result = verify_recovered(DEFAULT_DATA_ROOT, args.symbols,
                                      args.tranche_end, datetime.now(UTC))
            if not all(result.values()):
                raise RuntimeError("CLOSED_BAR_CHECKPOINT_FAILED")
        except BaseException:
            _rollback(DEFAULT_DATA_ROOT, args.expected_last_date + timedelta(days=1),
                      args.tranche_end, args.symbols,
                      backup, originals)
            print("ROLLED_BACK_ORIGINAL_ARCHIVE_MANIFESTS", flush=True)
            raise
        print("TRANCHE_DEPLOY_VERIFY_PASS", json.dumps(result, sort_keys=True),
              "BACKUP", backup, flush=True)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--symbols", nargs="+", required=True)
    parser.add_argument("--expected-last-date", type=date.fromisoformat,
                        required=True)
    parser.add_argument("--tranche-end", type=date.fromisoformat, required=True)
    parser.add_argument("--data-root", type=Path, default=DEFAULT_DATA_ROOT)
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--ack-research-writes", action="store_true")
    parser.add_argument("--approved-source-sha")
    parser.add_argument("--evaluated-at", help="UTC fixture-only preview timestamp")
    args = parser.parse_args()
    if args.execute and args.evaluated_at:
        raise SystemExit("EXECUTION_REFUSED_FIXTURE_TIME_ON_WRITER")
    now = (datetime.fromisoformat(args.evaluated_at.replace("Z","+00:00"))
           if args.evaluated_at else datetime.now(UTC))
    return _run(args, now)


if __name__ == "__main__":
    raise SystemExit(main())
