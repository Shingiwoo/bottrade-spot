"""Offline tests for the restore-from-remote tool (N3)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "restore_remote", ROOT / "scripts/ops/spot_v4_restore_from_remote_v1.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def _fake_release(tmp_path: Path) -> Path:
    release = tmp_path / "release"
    (release / "app/scripts/ops").mkdir(parents=True)
    (release / "venv/bin").mkdir(parents=True)
    (release / "venv/bin/python").symlink_to(sys.executable)
    (release / "app/scripts/ops/spot_v4_native_ledger_scrub_v1.py").write_text(
        "import json,sys\n"
        "print(json.dumps({'status':'PASS','problems':[],"
        "'segment_count':1}))\n")
    (release / "app/screener_v33").mkdir(parents=True)
    return release


def _source(tmp_path: Path, *, corrupt: bool = False) -> Path:
    source = tmp_path / "source"
    (source / "sealed").mkdir(parents=True)
    (source / "meta").mkdir()
    (source / "sha").mkdir()
    payload = b'{"receipt":1}\n'
    plain = source / "sealed" / "native_pattern_lane_watch_receipts.part-000001.jsonl"
    plain.write_bytes(payload)
    compressed = source / "sealed" / (plain.name + ".zst")
    subprocess.run(["zstd", "-q", "-f", str(plain), "-o", str(compressed)],
                   check=True)
    good = hashlib.sha256(payload).hexdigest()
    zst_sha = hashlib.sha256(compressed.read_bytes()).hexdigest()
    if corrupt:
        zst_sha = "0" * 64
    (source / "sealed" / (plain.name + ".zst.sha256")).write_text(
        f"{good}  {plain.name}\n{zst_sha}  {compressed.name}\n")
    shutil.copy2(source / "sealed" / (plain.name + ".zst.sha256"),
                 source / "sha" / (plain.name + ".zst.sha256"))
    plain.unlink()
    return source


def test_parse_sha_file_reads_both_lines(tmp_path):
    path = tmp_path / "x.sha256"
    path.write_text(f"{'a' * 64}  f.jsonl\n{'b' * 64}  f.jsonl.zst\n")
    entries = MODULE.parse_sha_file(path)
    assert entries[-1] == ("b" * 64, "f.jsonl.zst")


def test_workspace_inside_production_is_refused(tmp_path, capsys):
    work = tmp_path / "work"
    code = MODULE.main(["--work", "/var/lib/bottrade-spot-s8/evil",
                        "--release-root", str(tmp_path)])
    assert code == MODULE.EXIT_CONFIG
    assert "WORK_DIR_INSIDE_PRODUCTION" in capsys.readouterr().out


def test_offline_restore_reaches_ready_state(tmp_path):
    release = _fake_release(tmp_path)
    source = _source(tmp_path)
    work = tmp_path / "work"
    code = MODULE.main(["--work", str(work), "--release-root", str(release),
                        "--source-dir", str(source)])
    result = json.loads((work / "remote-restore-result.json").read_text())
    assert code == MODULE.EXIT_OK
    assert result["status"] == "READY_FOR_OPERATOR_SWAP"
    assert result["verify"]["checked"] == 1
    assert result["verify"]["mismatched"] == []
    assert (work / "staging" /
            "native_pattern_lane_watch_receipts.part-000001.jsonl").read_text() \
        == '{"receipt":1}\n'


def test_sha_mismatch_aborts_before_staging(tmp_path):
    release = _fake_release(tmp_path)
    source = _source(tmp_path, corrupt=True)
    work = tmp_path / "work"
    code = MODULE.main(["--work", str(work), "--release-root", str(release),
                        "--source-dir", str(source)])
    result = json.loads((work / "remote-restore-result.json").read_text())
    assert code == MODULE.EXIT_VERIFY
    assert result["status"] == "VERIFY_FAILED"
    assert result["verify"]["mismatched"]
    assert not (work / "staging" / "native_pattern_lane_watch_receipts.part-000001.jsonl").exists()
