import importlib.util
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "scripts/ops/spot_v4_s5_discovery_retention_inventory_v1.py"
spec = importlib.util.spec_from_file_location("s5_inventory", SOURCE)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _make(base, names):
    base.mkdir()
    for name in names:
        d = base / name
        d.mkdir()
        (d / "report.json").write_text("safe fixture")


def test_retention_is_always_no_go(tmp_path):
    a = tmp_path / "a"; b = tmp_path / "b"
    names = [f"run_202610{day:02d}T120000Z" for day in range(1, 31)]
    _make(a, names);_make(b, names)
    before = len(list(a.iterdir()))
    output = subprocess.run([sys.executable, str(SOURCE), "--s8", str(a), "--legacy", str(b)], capture_output=True, text=True, check=True)
    parsed = json.loads(output.stdout)
    assert parsed["status"] == "NO_GO_DELETION"
    assert not parsed["delete_authorized"] and not parsed["filesystem_modified"]
    assert parsed["roots"][0]["run_count"] == 30
    assert len(list(a.iterdir())) == before


def test_keep_and_min_age_gated(tmp_path):
    a = tmp_path / "r";_make(a, ["run_20261001T010101Z","run_20261010T010101Z","run_20261031T010101Z"])
    assert mod.inventory(a,keep=24,days=7,now=datetime(2026,11,1,tzinfo=timezone.utc))["seven_day_candidate_count"] == 0
    for keep, days in [(0,7),(24,0)]:
        try:mod.inventory(a,keep=keep,days=days,now=datetime.now(timezone.utc))
        except ValueError: pass
        else: raise AssertionError("unsafe relaxed retention accepted")


def test_symlink_rejected(tmp_path):
    a=tmp_path/"r";_make(a,["run_20261001T010101Z"])
    link=tmp_path/"link";link.symlink_to(a,target_is_directory=True)
    try:mod.inventory(link,keep=24,days=7,now=datetime.now(timezone.utc))
    except ValueError:pass
    else:raise AssertionError("symlink root accepted")


def test_hardlinked_children_mark_unsafe(tmp_path):
    root=tmp_path/"r";_make(root,["run_20261001T010101Z"])
    first=root/"run_20261001T010101Z"/"report.json"
    (root/"run_20261001T010101Z"/"again.json").hardlink_to(first)
    result=mod.inventory(root,keep=24,days=7,now=datetime.now(timezone.utc))
    assert result["unsafe_runs"] == 1


def test_missing_root_no_go(tmp_path):
    proc=subprocess.run([sys.executable,str(SOURCE),"--s8",str(tmp_path/"absent"),"--legacy",str(tmp_path)],capture_output=True,text=True)
    assert proc.returncode == 4
    assert json.loads(proc.stdout)["status"] == "NO_GO_INVENTORY_INCOMPLETE"
