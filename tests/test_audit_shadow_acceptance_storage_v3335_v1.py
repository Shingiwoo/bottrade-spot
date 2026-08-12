from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "audit_shadow_acceptance_storage_v3335_v1.py"
SPEC = importlib.util.spec_from_file_location("audit_shadow_acceptance_storage_v3335_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def test_inventory_classifies_run_dirs_logs_and_core_files(tmp_path: Path) -> None:
    root = tmp_path / "shadow_acceptance_v3335"
    root.mkdir()
    run = root / "run_20260812T000000Z"
    run.mkdir()
    (run / "hasil_ready_signal_v3_3.json").write_bytes(b"x" * 100)
    (root / "run_20260812T000000Z.log").write_bytes(b"y" * 50)
    (root / "runs.jsonl").write_bytes(b"z" * 25)
    (root / "misc.bin").write_bytes(b"m" * 10)

    report = MOD.audit(root)

    assert report["read_only"] is True
    assert report["run_directory_count"] == 1
    assert report["run_directory_bytes"] == 100
    assert report["run_log_count"] == 1
    assert report["run_log_bytes"] == 50
    assert report["candidate_transient_bytes"] == 150
    assert report["core_file_count"] == 1
    assert report["core_file_bytes"] == 25
    assert report["total_bytes"] == 185
    assert report["deletion_performed"] is False
    assert report["production_gate_change"] == "NO"


def test_symlinks_are_not_followed(tmp_path: Path) -> None:
    root = tmp_path / "shadow_acceptance_v3335"
    root.mkdir()
    outside = tmp_path / "outside.bin"
    outside.write_bytes(b"q" * 1000)
    (root / "run_link").symlink_to(outside)

    report = MOD.audit(root)

    assert report["total_bytes"] == 0


def test_human_format() -> None:
    assert MOD.human(1024) == "1.00KiB"
    assert MOD.human(1024 * 1024) == "1.00MiB"
