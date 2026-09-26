from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_phase_b_40_monthly_guarded_daemon_v1.py"
spec = importlib.util.spec_from_file_location("phase_b_guarded_daemon_tested", SCRIPT)
assert spec and spec.loader
MOD = importlib.util.module_from_spec(spec)
spec.loader.exec_module(MOD)


def test_daemon_lock_is_exclusive():
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / "daemon.lock"
        first = MOD.acquire_lock(path)
        assert first is not None
        try:
            second = MOD.acquire_lock(path)
            assert second is None
        finally:
            first.close()
        third = MOD.acquire_lock(path)
        assert third is not None
        third.close()


def test_parse_last_json_uses_last_nonempty_line():
    value = MOD.parse_last_json('noise\n{"status":"A"}\n\n{"status":"B"}\n')
    assert value["status"] == "B"


def write_fake_runner(repo_root: Path, payload: dict, returncode: int = 0) -> None:
    scripts = repo_root / "scripts"
    scripts.mkdir(parents=True, exist_ok=True)
    runner = scripts / "spot_v4_phase_b_40_monthly_runner_v1.py"
    runner.write_text(
        "import json,sys\n"
        f"print(json.dumps({payload!r}, sort_keys=True))\n"
        f"raise SystemExit({returncode})\n",
        encoding="utf-8",
    )


def daemon_cmd(repo_root: Path, cache: Path, state: Path, lock: Path, stop: Path) -> list[str]:
    return [
        sys.executable,
        str(SCRIPT),
        "--repo-root", str(repo_root),
        "--cache-dir", str(cache),
        "--state-file", str(state),
        "--daemon-lock-file", str(lock),
        "--stop-file", str(stop),
        "--guard-wait-seconds", "0.01",
        "--cycle-wait-seconds", "0",
        "--transient-wait-seconds", "0.01",
        "--max-load1", "9999",
    ]


def test_daemon_terminal_complete_exits_zero():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        repo = root / "repo"
        cache = root / "cache"
        cache.mkdir()
        state = root / "state.json"
        lock = root / "daemon.lock"
        stop = root / "stop"
        payload = {
            "status": "COMPLETE",
            "prefilter": {"prefilter_digest_sha256": MOD.EXPECTED_PREFILTER_DIGEST},
            "monthly_audit": {
                "total_period_tasks": 3960,
                "cached_period_tasks": 3960,
                "remaining_period_tasks": 0,
                "completed_symbol_count": 120,
                "transient_error_count": 0,
                "resource_guard": {"load1": 0.1, "reasons": []},
            },
        }
        write_fake_runner(repo, payload)
        proc = subprocess.run(daemon_cmd(repo, cache, state, lock, stop), text=True, capture_output=True)
        assert proc.returncode == 0, proc.stderr
        saved = json.loads(state.read_text())
        assert saved["status"] == "COMPLETE"
        assert saved["cached_period_tasks"] == 3960
        assert saved["remaining_period_tasks"] == 0
        assert saved["decision_authority"] == "NONE"


def test_daemon_digest_mismatch_halts_fail_closed():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        repo = root / "repo"
        cache = root / "cache"
        cache.mkdir()
        state = root / "state.json"
        lock = root / "daemon.lock"
        stop = root / "stop"
        payload = {
            "status": "IN_PROGRESS_BOUNDED",
            "prefilter": {"prefilter_digest_sha256": "WRONG"},
            "monthly_audit": {
                "total_period_tasks": 3960,
                "cached_period_tasks": 323,
                "remaining_period_tasks": 3637,
                "completed_symbol_count": 9,
                "transient_error_count": 0,
                "resource_guard": {"load1": 0.1, "reasons": []},
            },
        }
        write_fake_runner(repo, payload)
        proc = subprocess.run(daemon_cmd(repo, cache, state, lock, stop), text=True, capture_output=True)
        assert proc.returncode == 5
        saved = json.loads(state.read_text())
        assert saved["status"] == "HALT_PREFILTER_DIGEST_MISMATCH"


def test_daemon_stop_file_exits_before_runner():
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        repo = root / "repo"
        cache = root / "cache"
        cache.mkdir()
        state = root / "state.json"
        lock = root / "daemon.lock"
        stop = root / "stop"
        stop.write_text("stop\n")
        (repo / "scripts").mkdir(parents=True)
        (repo / "scripts" / "spot_v4_phase_b_40_monthly_runner_v1.py").write_text(
            "raise SystemExit(99)\n", encoding="utf-8"
        )
        proc = subprocess.run(daemon_cmd(repo, cache, state, lock, stop), text=True, capture_output=True)
        assert proc.returncode == 0
        saved = json.loads(state.read_text())
        assert saved["status"] == "STOPPED_BY_STOP_FILE"
