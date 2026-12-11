#!/usr/bin/env python3
"""Restore the native ledger from the off-host copy (runbook v3).

Fetches the sealed segments with the READ key, verifies every `.sha256`,
decompresses into a sandbox staging tree, re-seals the manifest, and runs a
read-only scrub compare. It stops before touching production and before the
anchor advance.

Guards:
  * the work dir must never be inside production state,
  * only the read key is used; rsync never deletes or writes on the remote,
  * any sha256 mismatch aborts with exit 4,
  * `--source-dir` exists for offline tests only (no ssh).

Exit codes: 0 OK, 2 config, 3 fetch, 4 verify, 5 staging/scrub, 20 internal.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

MODEL = "SPOT_V4_RESTORE_FROM_REMOTE_V1"
PRODUCTION_PREFIXES = ("/var/lib/bottrade-spot-s8", "/mnt/spot")
SSH_OPTIONS = ["-o", "IdentitiesOnly=yes", "-o", "StrictHostKeyChecking=yes",
               "-o", "BatchMode=yes"]

EXIT_OK = 0
EXIT_CONFIG = 2
EXIT_FETCH = 3
EXIT_VERIFY = 4
EXIT_STAGE = 5
EXIT_INTERNAL = 20


def _utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_sha_file(path: Path) -> list[tuple[str, str]]:
    """Return [(sha256, filename)] from an rsync-style checksum file."""
    entries = []
    for line in path.read_text(errors="replace").splitlines():
        parts = line.split()
        if len(parts) >= 2 and len(parts[0]) == 64:
            name = parts[-1].lstrip("*")
            entries.append((parts[0].lower(), name))
    return entries


def verify_sealed(sealed_dir: Path, sha_dir: Path) -> dict:
    checked = 0
    mismatched = []
    missing = []
    for sha_file in sorted(sha_dir.glob("*.sha256")):
        entries = parse_sha_file(sha_file)
        if not entries:
            mismatched.append(f"{sha_file.name}:UNPARSEABLE")
            continue
        target = entries[-1][1]
        path = sealed_dir / target
        if not path.exists():
            missing.append(target)
            continue
        if sha256_file(path) != entries[-1][0]:
            mismatched.append(target)
        checked += 1
    return {"checked": checked, "mismatched": mismatched,
            "missing": missing}


def run(argv: list[str], timeout: int = 900) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True,
                          timeout=timeout)


def run_bytes(argv: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, timeout=timeout)


def fetch(work: Path, *, source_dir: Path | None, host: str | None,
          remote_path: str | None, read_key: Path | None) -> dict:
    remote = work / "remote"
    sealed = remote / "sealed"
    sha_dir = remote / "sha"
    meta = remote / "meta"
    for path in (sealed, sha_dir, meta):
        path.mkdir(parents=True, exist_ok=True)
    if source_dir is not None:
        for name in ("sealed", "sha", "meta"):
            src = source_dir / name
            if src.exists():
                shutil.copytree(src, remote / name, dirs_exist_ok=True)
        return {"source": "local-copy", "ok": True}
    if read_key is None or not read_key.is_file():
        raise SystemExit("read key missing")
    ssh = ["ssh", "-i", str(read_key), *SSH_OPTIONS]
    # The restricted account uses rrsync, which rejects absolute paths and
    # directory-level transfers (post-realpath race). Enumerate with
    # --list-only and fetch files by relative path in one --files-from run.
    names: list[str] = []
    for subdir in ("meta", "sealed"):
        listing = run(["rsync", "--list-only", "--no-human-readable",
                       "-e", " ".join(ssh), f"{host}:{subdir}/"])
        if listing.returncode != 0:
            return {"ok": False, "rc": listing.returncode,
                    "argv": ["list", subdir],
                    "stderr": listing.stderr[-2000:]}
        for line in listing.stdout.splitlines():
            parts = line.split(None, 4)
            if len(parts) == 5 and parts[0].startswith("-"):
                name = parts[4]
                if name not in (".", ".."):
                    names.append(f"{subdir}/{name}")
    if not names:
        return {"ok": False, "rc": 1, "stderr": "remote listing empty"}
    completed = subprocess.run(
        ["rsync", "-a", "--no-links", "--files-from=-",
         "-e", " ".join(ssh), f"{host}:/", f"{remote}/"],
        input="\n".join(names) + "\n", capture_output=True, text=True,
        timeout=1800)
    if completed.returncode != 0:
        return {"ok": False, "rc": completed.returncode,
                "argv": ["files-from", f"{len(names)} files"],
                "stderr": completed.stderr[-2000:]}
    # Build sha dir from the fetched checksum files.
    for path in sealed.glob("*.sha256"):
        shutil.copy2(path, sha_dir / path.name)
    return {"source": "remote", "ok": True, "files": len(names)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--work", required=True, type=Path)
    parser.add_argument("--release-root", type=Path, required=True)
    parser.add_argument("--read-key", type=Path,
                        default=Path("/root/.ssh/bottrade_backup_r"))
    parser.add_argument("--remote-host",
                        default="bottrade-backup@217.216.109.127")
    parser.add_argument("--remote-path", default="/srv/bottrade-backup")
    parser.add_argument("--source-dir", type=Path, default=None,
                        help="offline test source with sealed/, sha/, meta/")
    parser.add_argument("--keep-fetch", action="store_true")
    args = parser.parse_args(argv)

    work = args.work.resolve()
    for prefix in PRODUCTION_PREFIXES:
        if str(work).startswith(prefix):
            print(json.dumps({"status": "REFUSED",
                              "reason": "WORK_DIR_INSIDE_PRODUCTION"}))
            return EXIT_CONFIG
    if not (args.release_root / "app/scripts/ops/"
            "spot_v4_native_ledger_scrub_v1.py").is_file():
        print(json.dumps({"status": "REFUSED",
                          "reason": "RELEASE_HAS_NO_SCRUB_MODULE"}))
        return EXIT_CONFIG

    result = {"model": MODEL, "started_at": _utcnow(), "work": str(work),
              "production_touched": False}
    try:
        work.mkdir(parents=True, exist_ok=True)
        result["fetch"] = fetch(work, source_dir=args.source_dir,
                                host=args.remote_host,
                                remote_path=args.remote_path,
                                read_key=args.read_key)
        if not result["fetch"].get("ok"):
            result["status"] = "FETCH_FAILED"
            return EXIT_FETCH

        sealed = work / "remote" / "sealed"
        verify = verify_sealed(sealed, work / "remote" / "sha")
        result["verify"] = verify
        if verify["mismatched"] or verify["missing"] or not verify["checked"]:
            result["status"] = "VERIFY_FAILED"
            return EXIT_VERIFY

        staging = work / "staging"
        staging.mkdir(mode=0o700, exist_ok=True)
        staging.chmod(0o700)
        for compressed in sorted(sealed.glob("*.zst")):
            target = staging / compressed.name[:-4]
            completed = run_bytes(["zstd", "-d", "-q", "-f", "--stdout",
                                   str(compressed)])
            if completed.returncode != 0:
                result["status"] = "DECOMPRESS_FAILED"
                result["detail"] = compressed.name
                return EXIT_STAGE
            target.write_bytes(completed.stdout)
            target.chmod(0o600)
        for name in ("native_ledger_meta/segment_manifest.json",
                     "native_ledger_meta/receipt_index.sqlite3"):
            (staging / name).unlink(missing_ok=True)

        scrub = args.release_root / "app/scripts/ops/spot_v4_native_ledger_scrub_v1.py"
        python = args.release_root / "venv/bin/python"
        env = dict(os.environ, PYTHONPATH=str(args.release_root / "app"))
        anchor = work / "anchor"
        anchor.mkdir(exist_ok=True)
        first = subprocess.run(
            [str(python), "-B", str(scrub), "--root", str(staging),
             "--anchor-dir", str(anchor), "--init-manifest"],
            capture_output=True, text=True, timeout=900, env=env)
        after = subprocess.run(
            [str(python), "-B", str(scrub), "--root", str(staging),
             "--anchor-dir", str(anchor)],
            capture_output=True, text=True, timeout=900, env=env)
        result["staging"] = {
            "init_rc": first.returncode, "compare_rc": after.returncode,
            "compare": json.loads(after.stdout or "{}"),
        }
        if first.returncode not in (0, 2) or after.returncode != 0:
            result["status"] = "STAGE_SCRUB_FAILED"
            return EXIT_STAGE
        result["status"] = "READY_FOR_OPERATOR_SWAP"
        result["next"] = [
            "review staging + compare report",
            "operator approves swapping only native files",
            "run runbook v3 section 7 advance with --acknowledge-loss",
        ]
        return EXIT_OK
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        result["status"] = "INTERNAL_ERROR"
        result["detail"] = f"{type(exc).__name__}: {exc}"
        return EXIT_INTERNAL
    finally:
        result["finished_at"] = _utcnow()
        (work / "remote-restore-result.json").write_text(
            json.dumps(result, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    raise SystemExit(main())
