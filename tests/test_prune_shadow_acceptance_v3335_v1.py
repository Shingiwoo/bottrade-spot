from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "prune_shadow_acceptance_v3335_v1.py"
SPEC = importlib.util.spec_from_file_location("prune_shadow_acceptance_v3335_v1_test", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _fixture_root(tmp_path: Path, *, ready_index: int = 3) -> Path:
    root = tmp_path / "shadow_acceptance_v3335"
    root.mkdir()
    rows = []
    for index in range(7):
        name = f"run_2026080{index + 1}T000000Z"
        run = root / name
        run.mkdir()
        ready = [{"signal_id": "SIG-1"}] if index == ready_index else []
        (run / "hasil_ready_signal_v3_3.json").write_text(json.dumps(ready) + "\n", encoding="utf-8")
        (run / "payload.bin").write_bytes(b"x" * (100 + index))
        (root / f"{name}.log").write_bytes(b"l" * (10 + index))
        rows.append({
            "started_at": f"2026-08-0{index + 1}T00:00:00+00:00",
            "completed_at": f"2026-08-0{index + 1}T00:01:00+00:00",
            "exit_code": 0,
            "output_dir": str(run),
        })
    (root / "runs.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
    (root / "final_acceptance_audit_v1.json").write_text(json.dumps({
        "model": "SPOT_V3335_FINAL_ACCEPTANCE_AUDIT_V1",
        "operational_acceptance_status": "PASS",
        "violations": [],
        "run_count": 7,
        "valid_run_count": 7,
    }) + "\n", encoding="utf-8")
    (root / "shadow_metadata_v3335.json").write_text('{"ok":true}\n', encoding="utf-8")
    return root


def test_plan_preserves_boundary_ready_and_neighbor_runs(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path, ready_index=3)
    plan = MOD.build_plan(root)
    preserved = [row["name"] for row in plan["preserve_runs"]]
    assert plan["run_count"] == 7
    assert plan["ready_run_count"] == 1
    assert plan["preserve_run_count"] == 5
    assert plan["delete_run_count"] == 2
    assert preserved == [
        "run_20260801T000000Z",
        "run_20260803T000000Z",
        "run_20260804T000000Z",
        "run_20260805T000000Z",
        "run_20260807T000000Z",
    ]
    assert set(plan["delete_runs"]) == {"run_20260802T000000Z", "run_20260806T000000Z"}
    assert plan["delete_log_count"] == 2
    assert plan["candidate_reclaim_bytes"] > 0


def test_plan_fails_closed_on_missing_indexed_run(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path)
    (root / "run_20260802T000000Z").rename(root / "gone")
    with pytest.raises(RuntimeError, match="INDEXED_RUN_DIRS_MISSING"):
        MOD.build_plan(root)


def test_plan_fails_closed_on_run_symlink(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path)
    victim = root / "run_20260802T000000Z"
    for child in victim.iterdir():
        child.unlink()
    victim.rmdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    victim.symlink_to(outside, target_is_directory=True)
    with pytest.raises(RuntimeError, match="RUN_SYMLINK_FORBIDDEN"):
        MOD.build_plan(root)


def test_plan_fails_closed_when_ready_file_is_not_a_list(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path)
    (root / "run_20260804T000000Z" / "hasil_ready_signal_v3_3.json").write_text('{"bad":true}\n', encoding="utf-8")
    with pytest.raises(RuntimeError, match="READY_FILE_ROOT_NOT_LIST"):
        MOD.build_plan(root)


def test_execute_prune_preserves_selected_runs_and_critical_hashes(tmp_path: Path) -> None:
    root = _fixture_root(tmp_path, ready_index=3)
    plan = MOD.build_plan(root)
    backup = tmp_path / "backup"
    result = MOD.execute_prune(root, backup, plan, {"test_guard": "PASS"})
    assert result["deletion_performed"] is True
    assert result["deleted_run_count"] == 2
    assert result["preserved_run_count"] == 5
    assert not (root / "run_20260802T000000Z").exists()
    assert not (root / "run_20260806T000000Z").exists()
    assert (root / "run_20260804T000000Z").is_dir()
    assert (backup / "core" / "runs.jsonl").is_file()
    assert (backup / "core" / "final_acceptance_audit_v1.json").is_file()
    assert (backup / "SHA256SUMS").is_file()
    assert (root / "prune_manifest_v1.json").is_file()
