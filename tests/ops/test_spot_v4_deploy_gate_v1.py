"""Tests for the H2 deploy gate (SHA, prerequisites, canary, rollback)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "deploy_gate", ROOT / "scripts/ops/spot_v4_deploy_gate_v1.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)

PY = sys.executable


def _step(code: str, marker: Path | None = None) -> dict:
    # A tiny python program; optionally records that it ran.
    if marker is not None:
        program = ("import pathlib,sys;"
                   f"pathlib.Path({str(marker)!r}).write_text('ran');"
                   f"sys.exit({code})")
    else:
        program = f"import sys;sys.exit({code})"
    return {"argv": [PY, "-c", program], "timeout": 20}


def _plan(tmp_path: Path, *, sha: str | None = None, canary: int = 0,
          verify: int = 0, prereq: int = 0) -> tuple[Path, dict]:
    artifact = tmp_path / "artifact.txt"
    artifact.write_text("deployable\n")
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    plan = {
        "label": "unit-test",
        "artifact": {"path": str(artifact), "sha256": sha or digest},
        "prerequisites": [_step(prereq)],
        "apply": [_step(0, tmp_path / "applied")],
        "canary": [_step(canary)],
        "verify": [_step(verify)],
        "rollback": [_step(0, tmp_path / "rolled_back")],
    }
    path = tmp_path / "plan.json"
    path.write_text(json.dumps(plan))
    return path, plan


def _run(tmp_path: Path, path: Path) -> tuple[int, dict]:
    records = tmp_path / "receipts"
    code = MODULE.main(["--plan", str(path), "--receipt-dir", str(records)])
    receipts = sorted(records.glob("*-unit-test.json"))
    assert receipts, "no receipt written"
    return code, json.loads(receipts[-1].read_text())


def test_success_apply_and_receipt(tmp_path):
    path, _plan_doc = _plan(tmp_path)
    code, record = _run(tmp_path, path)
    assert code == MODULE.EXIT_OK
    assert record["outcome"] == "SUCCESS"
    assert (tmp_path / "applied").exists()
    assert not (tmp_path / "receipts" / "audit.jsonl").read_text().strip() == ""


def test_sha_mismatch_never_applies(tmp_path):
    path, _plan_doc = _plan(tmp_path, sha="0" * 64)
    code, record = _run(tmp_path, path)
    assert code == MODULE.EXIT_ARTIFACT
    assert not (tmp_path / "applied").exists()
    assert not (tmp_path / "rolled_back").exists()


def test_prerequisite_failure_never_applies(tmp_path):
    path, _plan_doc = _plan(tmp_path, prereq=3)
    code, record = _run(tmp_path, path)
    assert code == MODULE.EXIT_PREREQ
    assert not (tmp_path / "applied").exists()


def test_canary_failure_rolls_back(tmp_path):
    path, _plan_doc = _plan(tmp_path, canary=5)
    code, record = _run(tmp_path, path)
    assert code == MODULE.EXIT_CANARY
    assert (tmp_path / "applied").exists()
    assert (tmp_path / "rolled_back").exists()
    assert record["rollback_ran"] is True


def test_verify_failure_rolls_back(tmp_path):
    path, _plan_doc = _plan(tmp_path, verify=6)
    code, record = _run(tmp_path, path)
    assert code == MODULE.EXIT_VERIFY
    assert (tmp_path / "rolled_back").exists()


def test_dry_run_does_not_execute(tmp_path):
    path, _plan_doc = _plan(tmp_path)
    code = MODULE.main(["--plan", str(path), "--receipt-dir",
                        str(tmp_path / "receipts"), "--dry-run"])
    assert code == MODULE.EXIT_OK
    assert not (tmp_path / "applied").exists()
    assert not (tmp_path / "receipts").exists()


def test_first_run_failure_rolls_back(tmp_path):
    path, plan_doc = _plan(tmp_path)
    plan_doc["first_run"] = [_step(7)]
    path.write_text(json.dumps(plan_doc))
    code, record = _run(tmp_path, path)
    assert code == MODULE.EXIT_FIRSTRUN
    assert record["outcome"] == "FIRST_RUN_FAILED_ROLLED_BACK"
    assert (tmp_path / "rolled_back").exists()


def test_second_concurrent_gate_is_refused(tmp_path):
    import fcntl

    path, _plan_doc = _plan(tmp_path)
    receipts = tmp_path / "receipts"
    receipts.mkdir()
    holder = (receipts / ".gate.lock").open("a+")
    fcntl.flock(holder.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        code = MODULE.main(["--plan", str(path), "--receipt-dir", str(receipts)])
    finally:
        fcntl.flock(holder.fileno(), fcntl.LOCK_UN)
        holder.close()
    assert code == MODULE.EXIT_LOCKED
    assert not (tmp_path / "applied").exists()
    receipts_written = sorted(receipts.glob("*-unit-test.json"))
    assert receipts_written
    assert json.loads(receipts_written[-1].read_text())["outcome"] == "ABORTED_LOCK_HELD"


def test_stale_state_without_invariants_is_refused(tmp_path):
    import os
    import time

    path, _plan_doc = _plan(tmp_path)
    state = tmp_path / "state.json"
    state.write_text("{}")
    old = time.time() - 3 * 3600
    os.utime(state, (old, old))
    receipts = tmp_path / "receipts"
    code = MODULE.main(["--plan", str(path), "--receipt-dir", str(receipts),
                        "--state-file", str(state)])
    assert code == MODULE.EXIT_STALE_STATE
    assert not (tmp_path / "applied").exists()


def test_stale_state_with_passing_invariants_proceeds(tmp_path):
    import os
    import time

    path, plan_doc = _plan(tmp_path)
    plan_doc["invariants"] = [_step(0)]
    path.write_text(json.dumps(plan_doc))
    state = tmp_path / "state.json"
    state.write_text("{}")
    old = time.time() - 3 * 3600
    os.utime(state, (old, old))
    code, _record = _run_with_state(tmp_path, path, state)
    assert code == MODULE.EXIT_OK
    assert (tmp_path / "applied").exists()


def test_stale_state_with_failing_invariants_is_refused(tmp_path):
    import os
    import time

    path, plan_doc = _plan(tmp_path)
    plan_doc["invariants"] = [_step(5)]
    path.write_text(json.dumps(plan_doc))
    state = tmp_path / "state.json"
    state.write_text("{}")
    old = time.time() - 3 * 3600
    os.utime(state, (old, old))
    code, _record = _run_with_state(tmp_path, path, state)
    assert code == MODULE.EXIT_STALE_STATE
    assert not (tmp_path / "applied").exists()


def _run_with_state(tmp_path: Path, path: Path, state: Path) -> tuple[int, dict]:
    records = tmp_path / "receipts-state"
    code = MODULE.main(["--plan", str(path), "--receipt-dir", str(records),
                        "--state-file", str(state)])
    receipts = sorted(records.glob("*-unit-test.json"))
    return code, json.loads(receipts[-1].read_text())
