from __future__ import annotations

import argparse
import csv
from datetime import UTC, date, datetime, timedelta
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest

from scripts.ops import spot_v4_cr_p0_d1_guarded_tranche_operator_v1 as op


NOW = datetime(2026, 10, 21, 8, 0, tzinfo=UTC)
BASE = Path("market/binance/spot/capital_rotation_v1")


def make_d1(root, symbol="BTCUSDT", last=date(2026, 10, 5), n=9):
    days=[last - timedelta(days=n-i-1) for i in range(n)]
    groups={}
    for day in days:
        groups.setdefault(day.strftime("%Y-%m"), []).append(day)
    for month, group in groups.items():
        path=root/BASE/"normalized/1d"/symbol/f"{symbol}-1d-{month}.csv.gz"
        path.parent.mkdir(parents=True, exist_ok=True)
        with gzip.open(path, "wt", encoding="utf-8", newline="") as f:
            writer=csv.DictWriter(f,fieldnames=["close_time_ms","close"])
            writer.writeheader()
            for day in group:
                stamp=datetime(day.year,day.month,day.day,tzinfo=UTC)
                writer.writerow({"close_time_ms":int((stamp.timestamp()+86400)*1000)-1,"close":"2.5"})
    return path


def plan(root,*,symbols=None,expected=date(2026,10,5),
         end=date(2026,10,9),resources=None,now=NOW):
    return op.build_batch_plan(root,symbols or ["BTCUSDT"],expected,end,now,
                               resources or {"passed":False,"reasons":["DISK_FREE_BELOW_120_GIB"]})


def test_first_chunk_expected_closed_days_and_producer_owner(tmp_path):
    make_d1(tmp_path)
    report=plan(tmp_path)
    assert report["closed_days"]==4
    assert report["start_utc"]=="2026-10-06"
    assert report["end_utc"]=="2026-10-09"
    assert report["symbol_preflight"][0]["status"]=="PASS"
    assert report["blocked_reasons"]==["RESOURCE:DISK_FREE_BELOW_120_GIB"]
    assert not report["eligible_at_preview"]
    assert report["execution_allowed"] is False
    assert report["workers"]==1 and report["intervals"]==["1d"] and not report["rest_tail"]
    assert report["trading_authority"]=="NONE"


def test_healthy_preview_still_not_permission_to_write(tmp_path):
    make_d1(tmp_path)
    report=plan(tmp_path,resources={"passed":True,"reasons":[]})
    assert report["eligible_at_preview"] is True
    assert report["execution_allowed"] is False
    assert not report["writes_without_explicit_execute"]


@pytest.mark.parametrize("end,code", [
    (date(2026,10,5),"CHUNK_DAYS"),
    (date(2026,10,10),"CHUNK_DAYS"),
    (date(2026,10,21),"CHUNK_DAYS"),
])
def test_rejects_bad_tranche_day_count(tmp_path,end,code):
    make_d1(tmp_path)
    with pytest.raises(ValueError,match=code):
        plan(tmp_path,end=end)


def test_rejects_open_future_daily_candle(tmp_path):
    make_d1(tmp_path,last=date(2026,10,19))
    with pytest.raises(ValueError,match="TARGET_CANDLE_MUST_BE_CLOSED"):
        plan(tmp_path,expected=date(2026,10,19),end=date(2026,10,21))


def test_next_tranche_requires_exact_previous_checkpoint(tmp_path):
    make_d1(tmp_path)
    r=plan(tmp_path,expected=date(2026,10,9),end=date(2026,10,13))
    assert r["symbol_preflight"][0]["status"]=="CUTOFF_MISMATCH"
    assert not r["eligible_at_preview"]


def test_missing_history_and_noncontiguous_8_bars_fail(tmp_path):
    r=plan(tmp_path,resources={"passed":True,"reasons":[]})
    assert r["symbol_preflight"][0]["status"]=="CUTOFF_MISMATCH"
    make_d1(tmp_path,n=4)
    r=plan(tmp_path,resources={"passed":True,"reasons":[]})
    assert r["symbol_preflight"][0]["status"]=="EIGHT_D1_HISTORY_NOT_CONTIGUOUS"
    assert not r["eligible_at_preview"]


@pytest.mark.parametrize("symbols",[
    ["BTCUSDT","BTCUSDT"], ["BTCUSDT"]*11, ["lowerusdt"], ["../BTCUSDT"],
])
def test_symbol_guard_blocks_invalid_or_duplicate(tmp_path,symbols):
    with pytest.raises(ValueError):
        plan(tmp_path,symbols=symbols)


def test_no_fixture_time_execution_or_untrusted_checkout(tmp_path):
    script=Path(op.__file__).resolve()
    command=[sys.executable,str(script),"--symbols","BTCUSDT",
             "--expected-last-date","2026-10-05","--tranche-end","2026-10-09",
             "--execute","--ack-research-writes","--approved-source-sha","a"*40,
             "--evaluated-at","2026-10-21T08:00:00Z"]
    result=subprocess.run(command,capture_output=True,text=True,timeout=8)
    assert result.returncode!=0
    assert "EXECUTION_REFUSED_FIXTURE_TIME_ON_WRITER" in result.stderr
    with pytest.raises(RuntimeError,match="NONTRUSTED_GIT_SOURCE|ROOT_REQUIRED"):
        op._trusted_checkout(tmp_path,"a"*40)


def test_rollback_restores_partition_manifest_exact_original_bytes(tmp_path):
    make_d1(tmp_path)
    target=op._targets(tmp_path,["BTCUSDT"],date(2026,10,6),date(2026,10,9))
    backup=tmp_path/"backup"
    manifest={}
    for rel,p in target.items():
        path=backup/rel
        path.parent.mkdir(parents=True, exist_ok=True)
        if "normalized/" in rel:
            content=p.read_bytes()
        else:
            content=b'{"source":"original"}\n'
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(content)
        path.write_bytes(content)
        manifest[rel]={"existed":True,
                       "sha256":hashlib.sha256(content).hexdigest(),
                       "original_uid":p.stat().st_uid,
                       "original_gid":p.stat().st_gid,
                       "original_mode":p.stat().st_mode & 0o777}
        p.write_bytes(b"corrupted_partial_write")
    op._rollback(tmp_path,date(2026,10,6),date(2026,10,9),["BTCUSDT"],backup,manifest)
    for rel,p in target.items():
        assert p.read_bytes()==(backup/rel).read_bytes()
    assert all(p.is_file() for p in target.values())


def test_rollback_deletes_only_new_created_manifest(tmp_path):
    make_d1(tmp_path)
    targets=op._targets(tmp_path,["BTCUSDT"],date(2026,10,6),date(2026,10,9))
    manifest={}
    backup=tmp_path/"backups"
    for rel,path in targets.items():
        if path.exists():
            copy=backup/rel
            copy.parent.mkdir(parents=True,exist_ok=True)
            original=path.read_bytes()
            copy.write_bytes(original)
            manifest[rel]={"existed":True,
                           "sha256":hashlib.sha256(original).hexdigest(),
                           "original_uid":path.stat().st_uid,
                           "original_gid":path.stat().st_gid,
                           "original_mode":path.stat().st_mode & 0o777}
            path.write_bytes(b"changed")
        else:
            manifest[rel]={"existed":False}
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(b"partial")
    op._rollback(tmp_path,date(2026,10,6),date(2026,10,9),["BTCUSDT"],backup,manifest)
    for rel,path in targets.items():
        assert path.exists() is manifest[rel]["existed"]



def test_cross_month_target_set_contains_all_producer_partitions(tmp_path):
    targets = op._targets(
        tmp_path, ["BTCUSDT", "ETHUSDT"],
        date(2026, 10, 30), date(2026, 11, 2),
    )
    assert len(targets) == 6  # Oct + Nov + manifest, per symbol
    assert "normalized/1d/BTCUSDT/BTCUSDT-1d-2026-10.csv.gz" in targets
    assert "normalized/1d/BTCUSDT/BTCUSDT-1d-2026-11.csv.gz" in targets
    assert "manifests/1d/ETHUSDT.json" in targets
    assert len(op._targets(tmp_path, ["BTCUSDT"],
                           date(2026, 12, 30), date(2027, 1, 2))) == 3


def test_cross_month_rollback_restores_old_and_removes_new_partition(tmp_path):
    start, end = date(2026, 10, 30), date(2026, 11, 2)
    targets = op._targets(tmp_path, ["BTCUSDT"], start, end)
    backup = tmp_path / "protected-originals"
    manifest = {}
    for rel, target in targets.items():
        target.parent.mkdir(parents=True, exist_ok=True)
        if "2026-11" in rel:
            manifest[rel] = {"existed": False}
            target.write_bytes(b"download-created-nov-partition")
            continue
        initial = b"original-month" if "normalized/" in rel else b'{"sources":[]}'
        target.write_bytes(initial)
        target.chmod(0o640)
        src = backup / rel
        src.parent.mkdir(parents=True, exist_ok=True)
        src.write_bytes(initial)
        stat = target.stat()
        manifest[rel] = {
            "existed": True,
            "sha256": hashlib.sha256(initial).hexdigest(),
            "original_uid": stat.st_uid, "original_gid": stat.st_gid,
            "original_mode": stat.st_mode & 0o777,
        }
        target.write_bytes(b"bad-partial-append")

    op._rollback(tmp_path, start, end, ["BTCUSDT"], backup, manifest)
    for rel, item in manifest.items():
        target = targets[rel]
        if not item["existed"]:
            assert not target.exists()
        else:
            assert target.read_bytes() == (backup / rel).read_bytes()
            assert (target.stat().st_mode & 0o777) == item["original_mode"]


def test_out_of_bounds_backup_target_fails_before_any_backup(tmp_path):
    with pytest.raises(ValueError, match="BACKUP_WINDOW_NOT_BOUNDED"):
        op._targets(tmp_path, ["BTCUSDT"], date(2026, 10, 1), date(2026, 10, 5))
    with pytest.raises(ValueError, match="BACKUP_WINDOW_NOT_BOUNDED"):
        op._targets(tmp_path, ["BTCUSDT"], date(2026, 10, 10), date(2026, 10, 5))


def test_month_inventory_imports_in_python_stdlib_only():
    script = (
        "from datetime import date; from pathlib import Path; "
        "from scripts.ops.spot_v4_cr_p0_d1_guarded_tranche_operator_v1 import _targets; "
        "r=_targets(Path('/tmp'), ['BTCUSDT'], date(2026,12,30), date(2027,1,2)); "
        "assert len(r)==3; "
        "assert any('2026-12' in x for x in r); "
        "assert any('2027-01' in x for x in r); "
        "print('STDLIB_MONTH_TARGETS_PASS')"
    )
    p = subprocess.run(
        [sys.executable, "-S", "-c", script],
        cwd=Path(__file__).resolve().parents[1],
        capture_output=True, text=True, timeout=10,
        check=True,
    )
    assert "STDLIB_MONTH_TARGETS_PASS" in p.stdout


def test_producer_python_gate_rejects_nonroot_before_running_producer(tmp_path, monkeypatch):
    monkeypatch.setattr(op.os, "geteuid", lambda: 994)
    with pytest.raises(RuntimeError, match="ROOT_REQUIRED"):
        op._trusted_producer_python(tmp_path)


def test_producer_python_gate_rejects_writable_or_nonroot_venv(tmp_path, monkeypatch):
    fake_venv = tmp_path / "venv"
    (fake_venv / "bin").mkdir(parents=True)
    fake_python = fake_venv / "bin/python"
    fake_python.symlink_to(sys.executable)
    monkeypatch.setattr(op.os, "geteuid", lambda: 0)
    monkeypatch.setattr(op, "TRUSTED_PRODUCER_VENV", fake_venv)
    monkeypatch.setattr(op, "TRUSTED_PRODUCER_PYTHON", fake_python)
    with pytest.raises(RuntimeError, match="WRITABLE_INTERPRETER_ANCESTOR"):
        op._trusted_producer_python(tmp_path)


def test_writer_never_uses_untrusted_ambient_pythonpath():
    import inspect
    code=inspect.getsource(op._run)
    assert "producer_python = _trusted_producer_python(repo)" in code
    assert 'producer_python, "-I"' in code
    assert "PYTHONDONTWRITEBYTECODE" in code
    assert '"PATH": "/usr/bin:/bin"' in code
    assert "sys.executable, str(repo" not in code


def test_backup_prefix_uses_dedicated_private_child_not_shared_parent():
    assert op.BACKUP_PREFIX == Path(
        "/var/backups/spot-v4-cr-d1-tranches/d1-operator-private-backups-v1"
    )
    assert op.BACKUP_PREFIX.name == "d1-operator-private-backups-v1"


def test_backup_rejects_existing_permissive_directory_without_chmod(tmp_path, monkeypatch):
    bad = tmp_path / "shared-0755"
    bad.mkdir(mode=0o755)
    bad.chmod(0o755)
    monkeypatch.setattr(op, "BACKUP_PREFIX", bad)
    with pytest.raises(RuntimeError, match="UNTRUSTED_BACKUP_ROOT"):
        op._backup(tmp_path, ["BTCUSDT"], date(2026, 10, 6), date(2026, 10, 9))
    assert (bad.stat().st_mode & 0o777) == 0o755
    assert not list(bad.iterdir())


def test_backup_rejects_symlink_directory_without_following(tmp_path, monkeypatch):
    safe = tmp_path / "outside"
    safe.mkdir()
    link = tmp_path / "backup-symlink"
    link.symlink_to(safe, target_is_directory=True)
    monkeypatch.setattr(op, "BACKUP_PREFIX", link)
    with pytest.raises(RuntimeError, match="UNTRUSTED_BACKUP_ROOT"):
        op._backup(tmp_path, ["BTCUSDT"], date(2026, 10, 6), date(2026, 10, 9))
    assert link.is_symlink()
    assert not list(safe.iterdir())
