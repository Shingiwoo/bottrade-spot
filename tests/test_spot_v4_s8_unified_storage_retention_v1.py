import importlib.util
import json
import os
import tarfile
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "scripts/spot_v4_research_storage_retention_v1.py"
spec = importlib.util.spec_from_file_location("retention", SRC)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)

NOW = 1_800_000_000.0
OLD = NOW - 3 * 24 * 3600
RECENT = NOW - 3600


def make_run(root: Path, name: str, when: float, *, hardlink: bool = False):
    run = root / name
    run.mkdir()
    a = run / "scan_incremental_v3_3.jsonl"
    a.write_bytes((b'{"symbol":"BTCUSDT","x":"aaaaaaaaaaaaaaaaaaaaaaaa"}\n') * 4000)
    b = run / "hasil_screener_v3_3.json"
    b.write_text(json.dumps([{"symbol": "BTCUSDT", "score": i} for i in range(2000)]))
    if hardlink:
        os.link(a, run / "signal_incremental_v3_3.jsonl")
    else:
        (run / "signal_incremental_v3_3.jsonl").write_bytes(a.read_bytes())
    for p in run.iterdir():
        os.utime(p, (when, when))
    os.utime(run, (when, when))
    return run


def test_dry_run_keeps_source(tmp_path):
    root = tmp_path / "discovery"; root.mkdir()
    backup = tmp_path / "backup"; backup.mkdir()
    make_run(root, "run_20261001T000000Z", OLD)
    make_run(root, "run_20261002T000000Z", OLD)
    make_run(root, "run_20261003T000000Z", RECENT)
    result = mod.archive_s8_discovery_runs(
        source_root=root, backup_root=backup, execute=False, now=NOW,
        hot_age_seconds=24*3600, max_runs=10, max_source_bytes=10**9)
    assert result["status"] == "PASS"
    assert len(result["archived"]) == 2
    assert all(x["action"] == "DRY_RUN_ARCHIVE" for x in result["archived"])
    assert len(list(root.iterdir())) == 3
    assert not list(backup.rglob("*.tar.gz"))


def test_execute_archives_roundtrip_then_removes_source(tmp_path):
    root = tmp_path / "discovery"; root.mkdir()
    backup = tmp_path / "backup"; backup.mkdir()
    run = make_run(root, "run_20261001T000000Z", OLD)
    originals = {p.name: p.read_bytes() for p in run.iterdir()}
    result = mod.archive_s8_discovery_runs(
        source_root=root, backup_root=backup, execute=True, now=NOW,
        hot_age_seconds=24*3600, max_runs=1, max_source_bytes=10**9)
    assert result["status"] == "PASS"
    assert not run.exists()
    archive = backup / mod.S8_DISCOVERY_ARCHIVE_REL / "run_20261001T000000Z.tar.gz"
    manifest = archive.with_name("run_20261001T000000Z.manifest.json")
    assert archive.is_file() and manifest.is_file()
    receipt = json.loads(manifest.read_text())
    assert receipt["verified_restore"] is True
    with tarfile.open(archive, "r:gz") as tf:
        restored = {m.name: tf.extractfile(m).read() for m in tf.getmembers()}
    assert restored == originals
    assert archive.stat().st_size < sum(len(v) for v in originals.values())


def test_recent_and_hardlink_fail_closed(tmp_path):
    root = tmp_path / "discovery"; root.mkdir()
    backup = tmp_path / "backup"; backup.mkdir()
    recent = make_run(root, "run_20261003T000000Z", RECENT)
    bad = make_run(root, "run_20261001T000000Z", OLD, hardlink=True)
    result = mod.archive_s8_discovery_runs(
        source_root=root, backup_root=backup, execute=True, now=NOW,
        hot_age_seconds=24*3600, max_runs=10, max_source_bytes=10**9)
    assert recent.exists() and bad.exists()
    assert result["errors"] and result["status"] == "PARTIAL_FAIL_CLOSED"
    assert not list(backup.rglob("*.tar.gz"))


def test_archive_expiry_never_below_60_days(tmp_path):
    backup = tmp_path / "backup"; arc = backup / mod.S8_DISCOVERY_ARCHIVE_REL
    arc.mkdir(parents=True)
    archive = arc / "run_20260101T000000Z.tar.gz"
    with tarfile.open(archive, "w:gz") as tf:
        f = tmp_path / "x"; f.write_text("x")
        tf.add(f, arcname="x")
    receipt = {
        "verified_restore": True,
        "archive_sha256": mod.sha256_file(archive),
    }
    manifest = arc / "run_20260101T000000Z.manifest.json"
    manifest.write_text(json.dumps(receipt))
    old = NOW - 61*24*3600
    os.utime(archive,(old,old)); os.utime(manifest,(old,old))
    try:
        mod.expire_s8_archives(backup_root=backup, execute=True, now=NOW, expire_seconds=59*24*3600)
    except ValueError:
        pass
    else:
        raise AssertionError("expiry under 60 days accepted")
    result = mod.expire_s8_archives(backup_root=backup, execute=True, now=NOW, expire_seconds=60*24*3600)
    assert result["status"] == "PASS" and result["expired"]
    assert not archive.exists() and not manifest.exists()
