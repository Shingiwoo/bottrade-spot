#!/usr/bin/env python3
"""Remote backup for the native WATCH ledger — bounded, no remote deletion.

Layout (one unique copy per sealed segment, fixed slots for changing data):
  sealed/part-NNNNNN.jsonl.zst          + .sha256   (unique, --ignore-existing)
  active/active-HH.jsonl.zst             (24 fixed hour slots, overwritten)
  active/active-daily-NN.jsonl.zst       (14 fixed day slots, overwritten)
  meta/meta-<dow>.jsonl.zst              (7 fixed weekday slots, overwritten)
  meta/anchor-<dow>.jsonl.zst            (7 fixed weekday slots, overwritten)
  .healthcheck/1kb                       (1 KB round-trip probe)

There is deliberately no retention or delete logic. The budget is a hard
ceiling (default 80% of the operator quota); exceeding it fails without
deleting any unique data.

rsync is always called without --delete*, --inplace, or --remove-source-files,
with --partial-dir, --bwlimit, --timeout, StrictHostKeyChecking=yes and
IdentitiesOnly=yes. Push uses the write key; verify/list/restore uses the read
key. This tool never creates, reads, or prints key material.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MODEL = "SPOT_V4_NATIVE_LEDGER_BACKUP_REMOTE_V1"

# A sandbox --root must never push to the production off-host copy or write the
# production status file.
PRODUCTION_LEDGER_ROOT = Path("/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1")
PRODUCTION_STATUS_FILE = Path("/var/lib/bottrade-spot-ledger-backup-remote/status.json")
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
SEALED_GLOB = "native_pattern_lane_watch_receipts.part-*.jsonl"
ACTIVE_NAME = "native_pattern_lane_watch_receipts.jsonl"
MANIFEST_REL = "native_ledger_meta/segment_manifest.json"
ANCHOR_NAME = "native-ledger-manifest-anchor.json"
DEFAULT_QUOTA = 10 * 1024 ** 3
BUDGET_FRACTION = 0.80
ALARM_FRACTION = 0.80
HEALTHCHECK_BYTES = 1024

EXIT_OK = 0
EXIT_CONFIG = 2
EXIT_BUDGET = 11
EXIT_REMOTE = 15
EXIT_VERIFY = 14


class RemoteError(RuntimeError):
    def __init__(self, code: int, reason: str, detail: str = ""):
        super().__init__(reason)
        self.code, self.reason, self.detail = code, reason, detail


def _now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc)


def _iso(moment: dt.datetime) -> str:
    return moment.isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def config_from_env() -> dict:
    def need(name: str) -> str:
        value = os.environ.get(name, "").strip()
        if not value:
            raise RemoteError(EXIT_CONFIG, "REMOTE_CONFIG_MISSING", name)
        return value

    quota = int(os.environ.get("REMOTE_QUOTA_BYTES") or DEFAULT_QUOTA)
    budget = os.environ.get("REMOTE_BUDGET_BYTES")
    budget_bytes = int(budget) if budget else int(quota * BUDGET_FRACTION)
    if budget_bytes > quota:
        raise RemoteError(EXIT_CONFIG, "REMOTE_BUDGET_ABOVE_QUOTA")
    return {
        "host": need("REMOTE_HOST"),
        "path": need("REMOTE_PATH").rstrip("/"),
        "write_key": need("REMOTE_WRITE_KEY"),
        "read_key": need("REMOTE_READ_KEY"),
        "quota_bytes": quota,
        "budget_bytes": budget_bytes,
        "bwlimit_kbps": int(os.environ.get("REMOTE_BWLIMIT_KBPS") or 0),
        "sandbox_root": os.environ.get("REMOTE_SANDBOX_ROOT", "").strip(),
    }


def _ssh(config: dict, key: str) -> list[str]:
    return ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "IdentitiesOnly=yes", "-i", key, config["host"]]


def _rsync_shell(config: dict, key: str) -> list[str]:
    return ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
            "-o", "IdentitiesOnly=yes", "-i", key]


def _rsync_common(config: dict, key: str) -> list[str]:
    argv = ["rsync", "-a", "--timeout=120", "--partial-dir=.partial",
            "-e", " ".join(_rsync_shell(config, key))]
    if config["bwlimit_kbps"]:
        argv += ["--bwlimit", str(config["bwlimit_kbps"])]
    return argv


def _target(config: dict, relative: str) -> str:
    if config["sandbox_root"]:
        return str(Path(config["sandbox_root"]) / relative)
    # The account is restricted to `rrsync <root>`, which anchors every path at
    # that root and rejects absolute paths, so the client always sends paths
    # relative to REMOTE_PATH.
    return f"{config['host']}:{relative}"


def remote_list(config: dict, relative: str, *, read_key: bool = True) -> dict[str, int]:
    """Return {name: size} for a remote directory (read key, --list-only)."""
    key = config["read_key"] if read_key else config["write_key"]
    if config["sandbox_root"]:
        directory = Path(config["sandbox_root"]) / relative
        if not directory.exists():
            return {}
        return {path.name: path.stat().st_size
                for path in directory.iterdir() if path.is_file()}
    # rrsync forbids out-of-band commands, so list through rsync itself. Paths
    # are relative to the restricted root (see _target).
    completed = subprocess.run(
        ["rsync", "--list-only", "--no-human-readable",
         "-e", " ".join(_rsync_shell(config, key)),
         f"{config['host']}:{relative.rstrip('/')}/"],
        capture_output=True, text=True, timeout=120)
    if completed.returncode != 0:
        raise RemoteError(EXIT_REMOTE, "REMOTE_LIST_FAILED",
                          (completed.stderr or "").strip()[:200])
    sizes: dict[str, int] = {}
    for line in completed.stdout.splitlines():
        parts = line.split(None, 4)
        if len(parts) == 5 and parts[0][0] in "-d" and parts[4] not in (".", ".."):
            sizes[parts[4]] = int(parts[1])
    return sizes


def upload(config: dict, source: Path, relative: str, *, key: str,
           ignore_existing: bool = False) -> None:
    if config["sandbox_root"]:
        target = Path(config["sandbox_root"]) / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        if ignore_existing and target.exists():
            return
        shutil.copy2(source, target)
        return
    argv = _rsync_common(config, key)
    if ignore_existing:
        argv.append("--ignore-existing")
    directory = str(Path(relative).parent)
    # The backup account is locked to rrsync via authorized_keys, which rejects
    # every out-of-band command, including this mkdir. The remote layout
    # (sealed/, active/, meta/, .healthcheck/) is provisioned when the account
    # is set up, so a rejected mkdir is expected. If a directory is genuinely
    # missing, the rsync below fails with a precise change_dir error.
    subprocess.run(_ssh(config, key) + ["mkdir", "-p", directory],
                   capture_output=True, text=True, timeout=60)
    argv += [str(source), _target(config, relative)]
    completed = subprocess.run(argv, capture_output=True, text=True, timeout=3600)
    if completed.returncode != 0:
        raise RemoteError(EXIT_REMOTE, "REMOTE_RSYNC_FAILED",
                          (completed.stderr or "").strip()[:300])


def download(config: dict, relative: str, destination: Path) -> None:
    if config["sandbox_root"]:
        shutil.copy2(Path(config["sandbox_root"]) / relative, destination)
        return
    completed = subprocess.run(
        _rsync_common(config, config["read_key"]) + [
            _target(config, relative), str(destination)],
        capture_output=True, text=True, timeout=600)
    if completed.returncode != 0:
        raise RemoteError(EXIT_REMOTE, "REMOTE_DOWNLOAD_FAILED",
                          (completed.stderr or "").strip()[:300])


def compress(source: Path, destination: Path, level: int = 3) -> None:
    with destination.open("wb") as handle:
        completed = subprocess.run(["zstd", f"-{level}", "-c", str(source)],
                                   stdout=handle, stderr=subprocess.PIPE)
    if completed.returncode != 0:
        raise RemoteError(EXIT_VERIFY, "ZSTD_FAILED",
                          completed.stderr.decode("utf-8", "replace")[:200])


def _sealed(root: Path) -> list[Path]:
    return sorted(root.glob(SEALED_GLOB))


def _slot(now: dt.datetime, *, daily: bool = False) -> str:
    if daily:
        return f"active-daily-{now.timetuple().tm_yday % 14:02d}"
    return f"active-{now.hour:02d}"


def _dow(now: dt.datetime) -> str:
    return ["mon", "tue", "wed", "thu", "fri", "sat", "sun"][now.weekday()]


def _planned_remote_bytes(config: dict, root: Path, staging: Path) -> tuple[int, dict]:
    sealed_remote = remote_list(config, "sealed")
    active_remote = remote_list(config, "active")
    meta_remote = remote_list(config, "meta")
    existing = sum(sealed_remote.values()) + sum(active_remote.values()) + sum(meta_remote.values())
    staged = {path.name: path.stat().st_size for path in staging.rglob("*") if path.is_file()}
    new_sealed = sum(size for name, size in staged.items()
                     if name.startswith("part-") and name not in sealed_remote)
    slots = sum(size for name, size in staged.items()
                if not name.startswith("part-"))
    return existing + new_sealed + slots, {"sealed": sealed_remote,
                                           "active": active_remote,
                                           "meta": meta_remote,
                                           "new_sealed": new_sealed,
                                           "slots": slots}


def _projection(root: Path, config: dict, used: int) -> dict:
    sealed = _sealed(root)
    now = _now()
    cutoff = now - dt.timedelta(days=7)
    recent = [p for p in sealed
              if dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc) >= cutoff]
    if len(recent) < 2:
        return {"reason": "GROWTH_RATE_UNAVAILABLE"}
    span = (max(p.stat().st_mtime for p in recent)
            - min(p.stat().st_mtime for p in recent))
    if span <= 0:
        return {"reason": "GROWTH_RATE_UNAVAILABLE"}
    compressed_avg = sum(p.stat().st_size for p in recent) / len(recent) / 38.0
    bytes_per_day = compressed_avg * (len(recent) - 1) / (span / 86400.0)
    result = {"bytes_per_day": round(bytes_per_day, 2)}
    for key, target in (("to_80_percent", config["budget_bytes"] * ALARM_FRACTION),
                        ("to_100_percent", config["budget_bytes"])):
        result[key] = (_iso(now) if used >= target else
                       _iso(now + dt.timedelta(days=(target - used) / bytes_per_day)))
    return result


def push(config: dict, root: Path, anchor_dir: Path, *, dry_run: bool = False) -> dict:
    now = _now()
    staging = Path(tempfile.mkdtemp(prefix="ledger-remote-"))
    report = {"model": MODEL, "action": "push", "at": _iso(now),
              "budget_bytes": config["budget_bytes"],
              "quota_bytes": config["quota_bytes"], "uploaded": [], "skipped": 0,
              "problems": []}
    try:
        (staging / "sealed").mkdir()
        remote_sealed = remote_list(config, "sealed")
        for path in _sealed(root):
            name = path.name
            if f"{name}.zst" in remote_sealed:
                report["skipped"] += 1
                continue
            destination = staging / "sealed" / f"{name}.zst"
            compress(path, destination)
            digest = sha256_file(destination)
            (staging / "sealed" / f"{name}.zst.sha256").write_text(
                f"{sha256_file(path)}  {name}\n{digest}  {name}.zst\n")
            report["uploaded"].append(name)

        (staging / "active").mkdir()
        compress(root / ACTIVE_NAME, staging / "active" / f"{_slot(now)}.jsonl.zst")
        compress(root / ACTIVE_NAME, staging / "active" / f"{_slot(now, daily=True)}.jsonl.zst")
        (staging / "meta").mkdir()
        compress(root / MANIFEST_REL, staging / "meta" / f"meta-{_dow(now)}.jsonl.zst")
        anchor = anchor_dir / ANCHOR_NAME
        if anchor.is_file():
            compress(anchor, staging / "meta" / f"anchor-{_dow(now)}.jsonl.zst")

        projected, detail = _planned_remote_bytes(config, root, staging)
        report["projected_bytes"] = projected
        report["detail"] = {key: (len(value) if isinstance(value, dict) else value)
                            for key, value in detail.items()}
        if projected > config["budget_bytes"]:
            report["problems"].append(f"REMOTE_BUDGET_EXCEEDED:{projected}")
            raise RemoteError(EXIT_BUDGET, "REMOTE_BUDGET_EXCEEDED",
                              f"projected={projected} budget={config['budget_bytes']}")
        report["used_percent"] = round(
            100.0 * projected / config["budget_bytes"], 2)
        report["projection"] = _projection(root, config, projected)
        if report["used_percent"] >= ALARM_FRACTION * 100:
            report["alarm_80"] = True
            report["problems"].append("REMOTE_BUDGET_ALARM_80")
        if dry_run:
            report["status"] = "DRY_RUN"
            return report

        for path in sorted(staging.rglob("*")):
            if not path.is_file():
                continue
            relative = path.relative_to(staging).as_posix()
            upload(config, path, relative, key=config["write_key"],
                   ignore_existing=relative.startswith("sealed/"))
        check = _restore_check(config, root)
        report["restore_check"] = check
        if not check["ok"]:
            report["problems"].append(
                f"REMOTE_RESTORE_FAILED:{check['segment']}")
            report["status"] = "FAIL"
            return report
        report["status"] = "OK"
        return report
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _restore_check(config: dict, root: Path) -> dict:
    """Pull one random sealed segment back and compare its restored bytes."""
    sealed = _sealed(root)
    if not sealed:
        return {"segment": None, "ok": False, "reason": "NO_SEALED_SEGMENT"}
    source = random.choice(sealed)
    with tempfile.TemporaryDirectory(prefix="ledger-restore-") as directory:
        archive = Path(directory) / f"{source.name}.zst"
        restored = Path(directory) / source.name
        try:
            download(config, f"sealed/{source.name}.zst", archive)
            completed = subprocess.run(
                ["zstd", "-d", "-q", "-f", str(archive), "-o", str(restored)],
                capture_output=True, text=True, timeout=120)
            if completed.returncode != 0:
                return {"segment": source.name, "ok": False,
                        "reason": "ZSTD_FAILED"}
            ok = sha256_file(restored) == sha256_file(source)
            return {"segment": source.name, "ok": ok}
        except (OSError, subprocess.SubprocessError, RemoteError):
            return {"segment": source.name, "ok": False,
                    "reason": "RESTORE_ERROR"}


def healthcheck(config: dict) -> dict:
    prefix = b"bottrade-ledger-healthcheck\n"
    payload = prefix + b"x" * (HEALTHCHECK_BYTES - len(prefix))
    with tempfile.TemporaryDirectory(prefix="ledger-hc-") as directory:
        local = Path(directory) / "1kb"
        local.write_bytes(payload)
        upload(config, local, ".healthcheck/1kb", key=config["write_key"])
        back = Path(directory) / "back"
        download(config, ".healthcheck/1kb", back)
        ok = back.read_bytes() == payload
    return {"model": MODEL, "action": "healthcheck",
            "at": _iso(_now()), "bytes": len(payload), "ok": ok,
            "status": "PASS" if ok else "FAIL"}


def verify(config: dict, root: Path, *, sample: int = 1) -> dict:
    report = {"model": MODEL, "action": "verify", "at": _iso(_now()),
              "checked": [], "problems": []}
    remote = remote_list(config, "sealed")
    sealed = _sealed(root)
    if not sealed:
        report["problems"].append("LEDGER_HAS_NO_SEALED_SEGMENTS")
    for path in sealed:
        if f"{path.name}.zst" not in remote:
            report["problems"].append(f"REMOTE_SEGMENT_MISSING:{path.name}")
    with tempfile.TemporaryDirectory(prefix="ledger-verify-") as directory:
        for path in sealed[-sample:] if sample else []:
            relative = f"sealed/{path.name}.zst"
            local = Path(directory) / f"{path.name}.zst"
            download(config, relative, local)
            digest = sha256_file(local)
            checksum = Path(directory) / f"{path.name}.zst.sha256"
            download(config, f"{relative}.sha256", checksum)
            document = checksum.read_text().splitlines()
            ok = (len(document) == 2
                  and digest == document[1].split()[0]
                  and sha256_file(path) == document[0].split()[0])
            report["checked"].append({"segment": path.name, "ok": ok})
            if not ok:
                report["problems"].append(f"REMOTE_SEGMENT_CORRUPT:{path.name}")
    report["status"] = "FAIL" if report["problems"] else "PASS"
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("action", choices=["push", "verify", "healthcheck", "status"])
    parser.add_argument("--root", type=Path,
                        default=Path("/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1"))
    parser.add_argument("--anchor-dir", type=Path,
                        default=Path("/mnt/spot/research/ops_audit_receipts"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--sample", type=int, default=1)
    parser.add_argument("--status-file", type=Path, default=None,
                        help="explicit status file; non-production roots default to /tmp")
    parser.add_argument("--allow-non-production", action="store_true",
                        help="permit push from a non-production --root (sandbox only)")
    args = parser.parse_args(argv)
    production = is_production_root(args.root)
    if args.action == "push" and not production and not args.allow_non_production:
        print(json.dumps({"model": MODEL, "action": "push",
                          "status": "FAIL", "at": _iso(_now()),
                          "problems": ["REFUSED_NON_PRODUCTION_PUSH"]},
                         sort_keys=True))
        return 64
    if args.status_file is None:
        args.status_file = (PRODUCTION_STATUS_FILE if production
                            else Path(tempfile.mkdtemp(prefix="spot-ledger-remote-state-"))
                            / "status.json")
    elif not production and _inside_production_state(args.status_file):
        args.status_file = (Path(tempfile.mkdtemp(prefix="spot-ledger-remote-state-"))
                            / "status.json")
    try:
        config = config_from_env()
        if args.action == "push":
            report = push(config, args.root, args.anchor_dir, dry_run=args.dry_run)
        elif args.action == "verify":
            report = verify(config, args.root, sample=args.sample)
        elif args.action == "healthcheck":
            report = healthcheck(config)
        else:
            report = {"model": MODEL, "action": "status", "at": _iso(_now()),
                      "quota_bytes": config["quota_bytes"],
                      "budget_bytes": config["budget_bytes"],
                      "write_key_configured": bool(config["write_key"]),
                      "read_key_configured": bool(config["read_key"])}
        if args.status_file:
            # Keep the age of the last *successful* push across failing runs:
            # a transient network error must not hide how long the off-host
            # copy has actually been stale.
            prior = None
            try:
                prior = json.loads(args.status_file.read_text())
            except (OSError, ValueError):
                prior = None
            if report.get("status") in ("OK", "PASS", "DRY_RUN"):
                report["last_success_at"] = report.get("at")
            elif isinstance(prior, dict):
                report["last_success_at"] = (prior.get("last_success_at")
                                             or (prior.get("at")
                                                 if prior.get("status") in
                                                 ("OK", "PASS", "DRY_RUN")
                                                 else None))
            args.status_file.parent.mkdir(parents=True, exist_ok=True)
            temporary = args.status_file.with_suffix(".tmp")
            temporary.write_text(json.dumps(report, sort_keys=True))
            temporary.chmod(0o600)
            temporary.replace(args.status_file)
        print(json.dumps(report, sort_keys=True))
        return 0 if report.get("status") in ("OK", "PASS", "DRY_RUN", None) else 1
    except RemoteError as exc:
        print(json.dumps({"model": MODEL, "status": "FAIL",
                          "problems": [exc.reason], "detail": exc.detail}))
        return exc.code
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"model": MODEL, "status": "FAIL",
                          "problems": ["INTERNAL_ERROR"],
                          "detail": f"{type(exc).__name__}: {exc}"}))
        return 20


if __name__ == "__main__":
    raise SystemExit(main())
