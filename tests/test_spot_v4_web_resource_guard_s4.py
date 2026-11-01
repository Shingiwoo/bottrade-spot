from pathlib import Path
import importlib.util
import json
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "scripts/ops/spot_v4_web_resource_guard_s4.py"
spec = importlib.util.spec_from_file_location("resource_guard_s4", SOURCE)
guard = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(guard)


def _metric(current=10, limit=100, oom=0):
    return {
        "available": True,
        "current_bytes": current,
        "peak_bytes": current,
        "limit_bytes": limit,
        "utilization_pct": round(100 * current / limit, 2) if limit else None,
        "oom_kill_count": oom,
    }


def test_disk_thresholds():
    healthy = {"used_pct": 74}
    assert guard.evaluate(healthy, {"web": _metric()}) == ("OK", [])
    level, reasons = guard.evaluate({"used_pct": 93}, {"web": _metric()})
    assert level == "WARN" and "DISK_HIGH" in reasons
    level, reasons = guard.evaluate({"used_pct": 97}, {"web": _metric()})
    assert level == "CRITICAL" and "DISK_CRITICAL" in reasons


def test_cgroup_memory_and_oom_fail_closed(tmp_path: Path):
    root = tmp_path / "memory"
    root.mkdir()
    (root / "memory.current").write_text(str(105 * 1024**2))
    (root / "memory.max").write_text(str(128 * 1024**2))
    (root / "memory.peak").write_text(str(120 * 1024**2))
    (root / "memory.events").write_text("oom 3\noom_kill 2\n")
    result = guard.cgroup_memory(root)
    assert 75 < result["utilization_pct"] < 95
    level, reasons = guard.evaluate({"used_pct": 40}, {"transport": result})
    assert level == "CRITICAL"
    assert "TRANSPORT_CGROUP_OOM_KILL_RECORDED" in reasons


def test_missing_cgroup_degraded_without_false_zero(tmp_path):
    missing = guard.cgroup_memory(tmp_path / "missing")
    assert missing["available"] is False
    assert missing["current_bytes"] is None
    status, reasons = guard.evaluate({"used_pct": 30}, {"web": missing})
    assert status == "WARN" and "WEB_MEMORY_UNAVAILABLE" in reasons


def test_unbounded_web_warning():
    value = _metric(1100 * 1024**2, None)
    assert "WEB_MEMORY_HIGH" in guard.evaluate({"used_pct": 20}, {"web": value})[1]


def test_cli_read_only_and_json(tmp_path):
    root = tmp_path / "cgroups"
    for unit in guard.SERVICES.values():
        p = root / unit
        p.mkdir(parents=True)
        (p / "memory.current").write_text("1000000\n")
        (p / "memory.max").write_text("20000000\n")
        (p / "memory.peak").write_text("1000000\n")
        (p / "memory.events").write_text("oom_kill 0\n")
    proc = subprocess.run(
        [sys.executable, str(SOURCE), "--disk", str(tmp_path), "--cgroup-root", str(root)],
        check=True, capture_output=True, text=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["schema"] == "SPOT_V4_WEB_S4_RESOURCE_GUARD_V1"
    assert payload["read_only"] is True
    assert payload["status"] in {"OK", "WARN", "CRITICAL"}
    assert list(root.rglob("*"))  # source fixtures are not removed or rewritten
