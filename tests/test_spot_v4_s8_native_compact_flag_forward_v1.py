from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
from types import SimpleNamespace
import os

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"scripts/spot_v4_discovery_cycle_rc1.py"

def test_real_launcher_passes_both_storage_flags_without_network(tmp_path,monkeypatch):
    spec=importlib.util.spec_from_file_location("native_compact_test",SOURCE)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    for key,value in list(os.environ.items()):
        if mod.LEGACY_RUNTIME_FRAGMENT in value:
            monkeypatch.delenv(key,raising=False)
    git=tmp_path/"git";runtime=tmp_path/"runtime"
    git.mkdir();runtime.mkdir()
    (git/"coin_screener_v3_3.py").write_text("pass\n")
    python=runtime/".venv/bin/python";python.parent.mkdir(parents=True);python.write_text("stub")
    now=datetime.now(UTC)
    (runtime/"CUTOVER_AT").write_text((now-timedelta(minutes=1)).isoformat())
    calls=[]
    def runner(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0)
    monkeypatch.setenv("SPOT_V4_S8_DISCOVERY_OMIT_CSV","1")
    monkeypatch.setenv("SPOT_V4_S8_DISCOVERY_COMPACT_JSON","1")
    rc,_=mod.run_cycle(git_root=git,runtime_root=runtime,python_path=python,observed_at=now,runner=runner)
    assert rc==0
    assert "--omit-csv" in calls[0] and "--compact-json" in calls[0]
    calls.clear()
    monkeypatch.delenv("SPOT_V4_S8_DISCOVERY_OMIT_CSV")
    monkeypatch.delenv("SPOT_V4_S8_DISCOVERY_COMPACT_JSON")
    rc,_=mod.run_cycle(git_root=git,runtime_root=runtime,python_path=python,observed_at=now,runner=runner)
    assert rc==0
    assert "--omit-csv" not in calls[0] and "--compact-json" not in calls[0]
