"""Fixture-only, zero real S8 writes archive/restore regression."""
import importlib.util
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tarfile
import pytest

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/ops/spot_v4_s8_discovery_archive_v1.py"
spec = importlib.util.spec_from_file_location("s8_discovery_archive", SOURCE)
mod = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(mod)


def fixture(tmp_path, count=27):
    root = tmp_path / "discovery_fixture" / "runs"
    dest = tmp_path / "archive_fixture" / "dest"
    root.mkdir(parents=True)
    dest.mkdir(parents=True)
    for day in range(1, count+1):
        run = root / f"run_202610{day:02d}T120000Z"
        run.mkdir()
        (run / "scan_incremental_v3_3.jsonl").write_bytes(b'{"symbol":"BTCUSDT"}\n' * 320)
        (run / "hasil_ready_signal_v3_3.json").write_text("[]")
    return root, dest


def test_default_production_rejects_same_root_volume(tmp_path):
    root, dest = fixture(tmp_path)
    output = mod.plan(mod.SOURCE if mod.SOURCE.exists() else root, dest, 24, 7, 2,
                      datetime(2026, 11, 1, tzinfo=timezone.utc), fixture=False)
    assert output["status"] == "NO_GO_DESTINATION_NOT_INDEPENDENT"
    assert not list(dest.iterdir())


def test_fixture_archive_streams_and_restores_exact_content(tmp_path):
    root, dest = fixture(tmp_path)
    run = root / "run_20261001T120000Z"
    original = {p.name: p.read_bytes() for p in run.iterdir()}
    plan = mod.plan(root, dest, 24, 7, 1, datetime(2026,11,1,tzinfo=timezone.utc), fixture=True)
    assert plan["status"] == "READY_TO_ARCHIVE"
    assert len(plan["runs"]) == 1
    completed = mod._write_archive(root, dest, plan["runs"][0])
    assert completed["restored_verified"]
    assert completed["archive_size"] < completed["source_size"]
    check = mod.verify_archive(Path(completed["archive"]), Path(completed["manifest"]))
    assert check["status"] == "ARCHIVE_RESTORE_VERIFIED"
    with tarfile.open(completed["archive"],"r:gz") as f:
        assert {x.name:f.extractfile(x).read() for x in f.getmembers()} == original
    assert {p.name:p.read_bytes() for p in run.iterdir()} == original
    assert len(list(root.iterdir())) == 27
    with pytest.raises(ValueError,match="ARCHIVE_ALREADY_PRESENT"):
        mod._write_archive(root, dest, plan["runs"][0])


def test_refuse_symlink_or_hardlink(tmp_path):
    root, dest = fixture(tmp_path)
    first = root / "run_20261001T120000Z"
    (first / "linked").symlink_to(first / "scan_incremental_v3_3.jsonl")
    with pytest.raises(ValueError, match="UNSAFE_CHILD"):
        mod.plan(root,dest,24,7,1,datetime(2026,11,1,tzinfo=timezone.utc),fixture=True)
    (first/"linked").unlink()
    (first/"hardlink").hardlink_to(first/"scan_incremental_v3_3.jsonl")
    with pytest.raises(ValueError,match="UNSAFE_CHILD"):
        mod.plan(root,dest,24,7,1,datetime(2026,11,1,tzinfo=timezone.utc),fixture=True)


def test_never_loosen_retention_or_over_batch(tmp_path):
    root,dest=fixture(tmp_path)
    for keep,days,maxruns in [(23,7,1),(24,6,1),(24,7,3)]:
        with pytest.raises(ValueError,match="UNSAFE_POLICY"):
            mod.plan(root,dest,keep,days,maxruns,datetime(2026,11,1,tzinfo=timezone.utc),fixture=True)


def test_detect_tamper_archive(tmp_path):
    root,dest=fixture(tmp_path)
    p=mod.plan(root,dest,24,7,1,datetime(2026,11,1,tzinfo=timezone.utc),fixture=True)
    x=mod._write_archive(root,dest,p["runs"][0])
    with open(x["archive"],"ab") as f:f.write(b"tamper")
    with pytest.raises(ValueError,match="ARCHIVE_SHA_MISMATCH"):
        mod.verify_archive(Path(x["archive"]),Path(x["manifest"]))


def test_source_mutation_after_preflight_fails(tmp_path):
    root,dest=fixture(tmp_path)
    p=mod.plan(root,dest,24,7,1,datetime(2026,11,1,tzinfo=timezone.utc),fixture=True)
    with open(root/p["runs"][0]["name"]/"hasil_ready_signal_v3_3.json","a") as f:f.write("diff")
    with pytest.raises(ValueError,match="SOURCE_CHANGED_BEFORE_ARCHIVING"):
        mod._write_archive(root,dest,p["runs"][0])
    assert not list(dest.iterdir())


def test_cli_same_device_fail_closed(tmp_path):
    root, dest=fixture(tmp_path)
    run=subprocess.run([sys.executable,str(SOURCE),"--source",str(root),"--destination",str(dest),
                        "--execute"],capture_output=True,text=True,check=False)
    assert run.returncode == 4
    obj=json.loads(run.stdout)
    assert obj["status"] in ("NO_GO_DESTINATION_NOT_INDEPENDENT",
                             "NO_GO_EXECUTION_OWNER", "NO_GO_ERROR")
    assert obj["source_deleted"] is False
    assert not list(dest.iterdir())
