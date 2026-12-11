#!/usr/bin/env python3
"""H3 ledger ops runner: the only local AI entry point.

Commands are fixed argv templates. There is no free-form shell and no way to
reach ``--acknowledge-loss``, manifest initialisation, ledger deletion,
credentials, hosts, live trading, or policy edits. Every argument is validated
against the H1 policy, every run appends to an audit JSONL, and a frozen kill
switch blocks all non-read-only commands.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

DEFAULT_RELEASE = "/opt/bottrade-spot/releases/3e332175bcf0511cc6fc09a64f79e94f1f82b7b9"
READ_ONLY = {"status", "verify"}
COMMANDS = ("status", "scrub-compare", "backup-local", "verify", "health")
MODEL = "SPOT_V4_LEDGER_OPS_RUNNER_V1"


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def _load_policy(path: Path) -> dict:
    policy = json.loads(path.read_text())
    if not isinstance(policy, dict) or policy.get("model") != "SPOT_V4_LEDGER_OPS_POLICY_V1":
        raise ValueError("unexpected policy model")
    return policy


def _under(path: Path, roots: list[Path]) -> bool:
    resolved = path.resolve()
    return any(resolved == root.resolve() or root.resolve() in resolved.parents
               for root in roots)


def validate_paths(argv: list[str], roots: list[Path]) -> None:
    for index, item in enumerate(argv):
        if item.startswith("/") or item.startswith("./"):
            if not _under(Path(item), roots):
                raise ValueError(f"PATH_OUTSIDE_ALLOWED_ROOTS:{item}")


def build_argv(command: str, release: Path, ledger: Path, anchor: Path,
               dest: Path, state_dir: Path,
               ops_dir: Path | None = None) -> list[str]:
    python = str(release / "venv/bin/python")
    ops = release / "app/scripts/ops"
    local_ops = ops_dir or Path(__file__).resolve().parent
    if command == "status":
        return [python, str(ops / "spot_v4_native_ledger_status_v1.py"),
                "--root", str(ledger), "--anchor-dir", str(anchor),
                "--state-file", str(state_dir / "status.json")]
    if command == "scrub-compare":
        return [python, str(ops / "spot_v4_native_ledger_scrub_v1.py"),
                "--root", str(ledger), "--anchor-dir", str(anchor)]
    if command == "backup-local":
        return [python, str(ops / "spot_v4_native_ledger_backup_v1.py"),
                "--root", str(ledger), "--anchor-dir", str(anchor),
                "--dest", str(dest), "--status-dir", str(state_dir),
                "--local-only"]
    if command == "verify":
        return [python, str(local_ops / "spot_v4_ledger_verifier_independent_v1.py"),
                "--root", str(ledger)]
    if command == "health":
        return [python, str(local_ops / "spot_v4_ledger_health_monitor_v1.py"),
                "--ledger-root", str(ledger), "--anchor-dir", str(anchor),
                "--state-dir", str(state_dir), "--no-notify"]
    raise ValueError(f"UNKNOWN_COMMAND:{command}")


def _audit(audit_dir: Path, record: dict) -> None:
    audit_dir.mkdir(parents=True, exist_ok=True)
    path = audit_dir / "ledger_ops_audit.jsonl"
    with path.open("a") as handle:
        handle.write(json.dumps(record, sort_keys=True) + "\n")
    path.chmod(0o600)


def run(command: str, *, policy: dict, release: Path, ledger: Path,
        anchor: Path, dest: Path, state_dir: Path, audit_dir: Path,
        freeze_state: Path, timeout: int,
        ops_dir: Path | None = None) -> tuple[int, dict]:
    from spot_v4_ledger_ops_kill_switch_v1 import is_frozen, record_failure, record_success

    roots = [Path(item) for item in policy["allowed_roots"]]
    for label, path in (("ledger", ledger), ("anchor", anchor), ("dest", dest),
                        ("state-dir", state_dir), ("release", release)):
        if not _under(path, roots):
            raise ValueError(f"PATH_OUTSIDE_ALLOWED_ROOTS:{label}:{path}")

    argv = build_argv(command, release, ledger, anchor, dest, state_dir, ops_dir)
    lowered = [item.lower() for item in argv]
    for token in policy.get("forbidden_arg_tokens", []):
        if any(token.lower() in item for item in lowered):
            raise ValueError(f"FORBIDDEN_ARGUMENT:{token}")
    if command not in policy.get("allowed_commands", []):
        raise ValueError(f"COMMAND_NOT_ALLOWED:{command}")

    if is_frozen(freeze_state) and command not in READ_ONLY:
        record = {"at": _now(), "command": command, "argv": argv,
                  "outcome": "REFUSED_FROZEN"}
        _audit(audit_dir, record)
        return 1, record

    environment = dict(os.environ)
    environment["PYTHONPATH"] = str(release / "app")
    environment.pop("TELEGRAM_BOT_TOKEN", None)
    environment.pop("TELEGRAM_TOKEN", None)
    started = _now()
    try:
        completed = subprocess.run(argv, capture_output=True, text=True,
                                   timeout=timeout, env=environment,
                                   cwd=str(release / "app"))
        stdout, stderr, code = completed.stdout, completed.stderr, completed.returncode
    except subprocess.TimeoutExpired as exc:
        stdout, stderr, code = "", f"TIMEOUT after {timeout}s", -1
    except OSError as exc:
        stdout, stderr, code = "", f"OSError: {exc}", -1

    if code == 0:
        record_success(freeze_state)
    else:
        record_failure(freeze_state, command)

    record = {
        "model": MODEL,
        "at": started,
        "command": command,
        "argv": argv,
        "returncode": code,
        "stdout_sha256": hashlib.sha256(stdout.encode()).hexdigest(),
        "stdout": stdout[-int(policy.get("audit", {}).get("max_stdout_chars", 4000)):],
        "stderr": stderr[-2000:],
        "paper_only": True,
    }
    _audit(audit_dir, record)
    print(json.dumps(record, sort_keys=True))
    return code, record


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--policy", required=True, type=Path)
    parser.add_argument("--audit-dir", required=True, type=Path)
    parser.add_argument("--freeze-state", required=True, type=Path)
    parser.add_argument("--release-root", type=Path, default=Path(DEFAULT_RELEASE))
    parser.add_argument("--ledger-root", type=Path, default=None)
    parser.add_argument("--anchor-dir", type=Path, default=None)
    parser.add_argument("--dest", type=Path, default=Path("/mnt/spot/backup/native-ledger"))
    parser.add_argument("--state-dir", type=Path,
                        default=Path("/var/lib/bottrade-spot-ledger-backup"))
    parser.add_argument("--timeout", type=int, default=900)
    parser.add_argument("command", choices=COMMANDS)
    args = parser.parse_args(argv)
    try:
        policy = _load_policy(args.policy)
        ledger = args.ledger_root or Path(policy["ledger_root"])
        anchor = args.anchor_dir or Path(policy["anchor_dir"])
        code, _record = run(args.command, policy=policy,
                            release=args.release_root, ledger=ledger,
                            anchor=anchor, dest=args.dest,
                            state_dir=args.state_dir, audit_dir=args.audit_dir,
                            freeze_state=args.freeze_state, timeout=args.timeout)
        return code
    except (OSError, ValueError, KeyError) as exc:
        print(f"runner refused: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
