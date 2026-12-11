#!/usr/bin/env python3
"""H2 deploy gate: prerequisite -> canary -> verify -> auto-rollback -> receipt.

A deploy is described by a JSON plan. Every step is an argv list; the gate
never runs a shell. Only an artifact whose SHA-256 matches the plan may be
applied, and every apply is preceded by the plan's prerequisite steps. If a
canary or verification step fails, the rollback steps run automatically and
the receipt records the failure. All runs append to an audit JSONL.

Plan schema::

    {
      "label": "t5-segment-cap-2048",
      "artifact": {"path": "...", "sha256": "<64 hex>"},
      "prerequisites": [{"argv": ["..."], "timeout": 60,
                         "expect_stdout_contains": ["..."]}],
      "apply":   [{"argv": ["..."]}],
      "canary":  [{"argv": ["..."], "timeout": 900}],
      "verify":  [{"argv": ["..."], "expect_stdout_contains": ["PASS"]}],
      "rollback": [{"argv": ["..."]}]
    }

Exit codes
----------
0  SUCCESS
2  artifact missing or SHA mismatch (nothing applied)
3  prerequisite failed (nothing applied)
4  apply step failed (rollback attempted if any step ran)
5  canary failed; rollback ran
6  verify failed; rollback ran
7  rollback failed (manual intervention required)
8  first run of the new unit failed; rollback ran
9  another gate instance holds the lock; nothing applied
10 state file is stale and the plan has no invariants re-check
20 internal error
"""
from __future__ import annotations

import argparse
import datetime as dt
import fcntl
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

MODEL = "SPOT_V4_DEPLOY_GATE_V1"
MAX_OUTPUT = 4000

EXIT_OK = 0
EXIT_ARTIFACT = 2
EXIT_PREREQ = 3
EXIT_APPLY = 4
EXIT_CANARY = 5
EXIT_VERIFY = 6
EXIT_ROLLBACK = 7
EXIT_FIRSTRUN = 8
EXIT_LOCKED = 9
EXIT_STALE_STATE = 10
EXIT_INTERNAL = 20
MAX_STATE_AGE_HOURS = 2.0


def utcnow() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _decode(value) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", "replace")
    return str(value or "")


def run_step(step: dict) -> dict:
    argv = step.get("argv")
    if not isinstance(argv, list) or not argv or not all(
            isinstance(item, str) for item in argv):
        raise ValueError("step.argv must be a non-empty list of strings")
    timeout = float(step.get("timeout", 600))
    expected_rc = int(step.get("expect_rc", 0))
    try:
        completed = subprocess.run(argv, capture_output=True, text=True,
                                   timeout=timeout)
        stdout, stderr, returncode = completed.stdout, completed.stderr, completed.returncode
    except subprocess.TimeoutExpired as exc:
        stdout = _decode(exc.stdout)
        stderr = (_decode(exc.stderr) + f"\nTIMEOUT after {timeout}s").strip()
        returncode = -1
    except OSError as exc:
        stdout, stderr, returncode = "", f"OSError: {exc}", -1

    missing = [needle for needle in step.get("expect_stdout_contains", [])
               if needle not in stdout]
    ok = returncode == expected_rc and not missing
    return {
        "argv": argv,
        "returncode": returncode,
        "expected_rc": expected_rc,
        "ok": ok,
        "missing_stdout": missing,
        "stdout": stdout[-MAX_OUTPUT:],
        "stderr": stderr[-MAX_OUTPUT:],
    }


def _steps(plan: dict, key: str) -> list[dict]:
    steps = plan.get(key, [])
    if not isinstance(steps, list):
        raise ValueError(f"{key} must be a list")
    return steps


def execute(plan: dict, receipt_dir: Path,
            state_file: Path | None = None,
            max_state_age_hours: float = MAX_STATE_AGE_HOURS) -> tuple[int, dict]:
    started = utcnow()
    label = str(plan.get("label") or "deploy")
    record = {
        "model": MODEL,
        "label": label,
        "started_at": started,
        "finished_at": None,
        "artifact": plan.get("artifact"),
        "artifact_sha_ok": False,
        "steps": {},
        "outcome": "STARTED",
        "rollback_ran": False,
    }
    applied = False

    def finish(code: int, outcome: str) -> tuple[int, dict]:
        record["outcome"] = outcome
        record["finished_at"] = utcnow()
        record["exit_code"] = code
        write_receipt(receipt_dir, record)
        return code, record

    try:
        artifact = plan.get("artifact") or {}
        path = Path(str(artifact.get("path", "")))
        wanted = str(artifact.get("sha256", "")).lower()
        if not path.is_file():
            record["steps"]["artifact"] = {"ok": False, "reason": "MISSING",
                                           "path": str(path)}
            return finish(EXIT_ARTIFACT, "ABORTED_ARTIFACT")
        actual = sha256_file(path)
        record["artifact_actual_sha256"] = actual
        if not wanted or actual != wanted:
            record["steps"]["artifact"] = {
                "ok": False, "reason": "SHA256_MISMATCH",
                "expected": wanted, "actual": actual}
            return finish(EXIT_ARTIFACT, "ABORTED_ARTIFACT")
        record["artifact_sha_ok"] = True
        record["steps"]["artifact"] = {"ok": True, "actual": actual}

        # Refuse a deploy planned against a stale state of the world unless
        # the plan re-verifies its invariants in this same run.
        if state_file is not None:
            try:
                age_hours = (dt.datetime.now().timestamp()
                             - state_file.stat().st_mtime) / 3600.0
            except OSError:
                age_hours = None
            record["state_file"] = str(state_file)
            record["state_age_hours"] = (None if age_hours is None
                                         else round(age_hours, 3))
            if age_hours is not None and age_hours > max_state_age_hours:
                invariants = _steps(plan, "invariants")
                if not invariants:
                    record["steps"]["invariants"] = {
                        "ok": False,
                        "reason": "STALE_STATE_WITHOUT_INVARIANTS",
                        "state_age_hours": round(age_hours, 3)}
                    return finish(EXIT_STALE_STATE, "ABORTED_STALE_STATE")
                results = []
                for step in invariants:
                    result = run_step(step)
                    results.append(result)
                    if not result["ok"]:
                        record["steps"]["invariants"] = results
                        return finish(EXIT_STALE_STATE,
                                      "ABORTED_INVARIANTS_FAILED")
                record["steps"]["invariants"] = results

        for key, code, outcome in (
                ("prerequisites", EXIT_PREREQ, "ABORTED_PREREQ"),
                ("apply", EXIT_APPLY, "APPLY_FAILED")):
            results = []
            for step in _steps(plan, key):
                result = run_step(step)
                results.append(result)
                if key == "apply" and result["returncode"] != -1:
                    # The command was attempted, so a partial change may exist.
                    applied = True
                if not result["ok"]:
                    record["steps"][key] = results
                    if key == "apply" and applied:
                        rollback(plan, record, receipt_dir)
                        return finish(EXIT_ROLLBACK if record["rollback_failed"]
                                      else code, outcome + "_ROLLED_BACK")
                    return finish(code, outcome)
            record["steps"][key] = results

        # A brand-new unit must complete one successful run before the deploy
        # is allowed to continue; a unit that starts but immediately fails is
        # exactly what this catches.
        first_run = _steps(plan, "first_run")
        if first_run:
            results = []
            for step in first_run:
                result = run_step(step)
                results.append(result)
                if not result["ok"]:
                    record["steps"]["first_run"] = results
                    rollback(plan, record, receipt_dir)
                    return finish(EXIT_ROLLBACK if record["rollback_failed"]
                                  else EXIT_FIRSTRUN,
                                  "FIRST_RUN_FAILED_ROLLED_BACK")
            record["steps"]["first_run"] = results

        for key, code, outcome in (
                ("canary", EXIT_CANARY, "CANARY_FAILED"),
                ("verify", EXIT_VERIFY, "VERIFY_FAILED")):
            results = []
            for step in _steps(plan, key):
                result = run_step(step)
                results.append(result)
                if not result["ok"]:
                    record["steps"][key] = results
                    rollback(plan, record, receipt_dir)
                    return finish(EXIT_ROLLBACK if record["rollback_failed"]
                                  else code, outcome + "_ROLLED_BACK")
            record["steps"][key] = results

        return finish(EXIT_OK, "SUCCESS")
    except Exception as exc:  # noqa: BLE001 - always write a receipt
        record["steps"]["internal_error"] = f"{type(exc).__name__}: {exc}"
        if applied:
            try:
                rollback(plan, record, receipt_dir)
            except Exception:  # noqa: BLE001
                pass
        return finish(EXIT_INTERNAL, "INTERNAL_ERROR")


def rollback(plan: dict, record: dict, receipt_dir: Path) -> None:
    record["rollback_ran"] = True
    record["rollback_failed"] = False
    results = []
    for step in _steps(plan, "rollback"):
        result = run_step(step)
        results.append(result)
        if not result["ok"]:
            record["rollback_failed"] = True
            break
    record["steps"]["rollback"] = results


def write_receipt(receipt_dir: Path, record: dict) -> None:
    receipt_dir.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    safe = "".join(ch if ch.isalnum() or ch in "-_" else "_"
                   for ch in record.get("label", "deploy"))
    path = receipt_dir / f"{stamp}-{safe}.json"
    document = json.dumps(record, sort_keys=True, indent=2)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(document)
    temporary.chmod(0o600)
    temporary.replace(path)
    with (receipt_dir / "audit.jsonl").open("a") as handle:
        handle.write(json.dumps({
            "at": record.get("finished_at"), "label": record.get("label"),
            "outcome": record.get("outcome"),
            "exit_code": record.get("exit_code"),
            "artifact_sha_ok": record.get("artifact_sha_ok"),
            "rollback_ran": record.get("rollback_ran")}) + "\n")
    (receipt_dir / "audit.jsonl").chmod(0o600)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--receipt-dir", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true",
                        help="validate the plan and SHA, run no step")
    parser.add_argument("--state-file", type=Path, default=None,
                        help="canonical state file; older than --max-state-age-hours "
                             "forces an invariants re-check")
    parser.add_argument("--max-state-age-hours", type=float,
                        default=MAX_STATE_AGE_HOURS)
    args = parser.parse_args(argv)
    try:
        plan = json.loads(args.plan.read_text())
    except (OSError, ValueError) as exc:
        print(f"plan unreadable: {exc}", file=sys.stderr)
        return EXIT_INTERNAL
    if args.dry_run:
        artifact = plan.get("artifact") or {}
        path = Path(str(artifact.get("path", "")))
        if not path.is_file():
            print("artifact missing", file=sys.stderr)
            return EXIT_ARTIFACT
        actual = sha256_file(path)
        if actual != str(artifact.get("sha256", "")).lower():
            print(f"sha mismatch: {actual}", file=sys.stderr)
            return EXIT_ARTIFACT
        print(json.dumps({"ok": True, "label": plan.get("label"),
                          "sha256": actual, "keys": sorted(plan)}))
        return EXIT_OK
    args.receipt_dir.mkdir(parents=True, exist_ok=True)
    lock_path = args.receipt_dir / ".gate.lock"
    lock_handle = lock_path.open("a+")
    try:
        fcntl.flock(lock_handle.fileno(),
                    fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        record = {
            "model": MODEL, "label": str(plan.get("label") or "deploy"),
            "started_at": utcnow(), "finished_at": utcnow(),
            "outcome": "ABORTED_LOCK_HELD", "exit_code": EXIT_LOCKED,
            "lock": str(lock_path), "pid": os.getpid(),
            "steps": {}, "rollback_ran": False, "artifact_sha_ok": False,
        }
        write_receipt(args.receipt_dir, record)
        print(json.dumps(record, sort_keys=True))
        return EXIT_LOCKED
    try:
        code, record = execute(plan, args.receipt_dir,
                               args.state_file, args.max_state_age_hours)
    finally:
        fcntl.flock(lock_handle.fileno(), fcntl.LOCK_UN)
        lock_handle.close()
    print(json.dumps(record, sort_keys=True))
    return code


if __name__ == "__main__":
    raise SystemExit(main())
