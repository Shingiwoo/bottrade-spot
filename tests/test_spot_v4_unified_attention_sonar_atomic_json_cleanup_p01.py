"""S8 P0.1 atomic-write cleanup tests; isolated tmp_path fixtures only.

No production state, historical .tmp files, service, ledger or exchange I/O.
"""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import importlib.util
import json
from pathlib import Path
import threading

import pytest


SOURCE = (
    Path(__file__).resolve().parents[1]
    / "scripts/spot_v4_unified_attention_sonar_v1.py"
)


@pytest.fixture
def writer():
    spec = importlib.util.spec_from_file_location("s8_p01_atomic_writer", SOURCE)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def temp_files(parent: Path, name: str = "snapshot.json") -> list[Path]:
    return sorted(parent.glob(f".{name}.*.tmp"))


def test_serialization_failure_preserves_prior_state_no_temp(writer, tmp_path):
    target = tmp_path / "snapshot.json"
    target.write_bytes(b'{"old":true}\n')
    with pytest.raises(TypeError):
        writer.atomic_json(target, {"bad": object()})
    assert target.read_bytes() == b'{"old":true}\n'
    assert temp_files(tmp_path) == []


def test_write_failure_cleans_partial_temp_preserves_prior_state(writer, monkeypatch, tmp_path):
    target = tmp_path / "snapshot.json"
    target.write_bytes(b'{"old":true}\n')
    original = writer.tempfile.NamedTemporaryFile
    made = []

    class FailAfterPartialWrite:
        def __init__(self, *a, **kw):
            self.stream = original(*a, **kw)
            self.name = self.stream.name
            made.append(Path(self.name))
        def __enter__(self):
            self.stream.__enter__()
            return self
        def write(self, data):
            self.stream.write(data[:12])
            self.stream.flush()
            raise OSError("synthetic partial write failure")
        def __exit__(self, *args):
            return self.stream.__exit__(*args)

    monkeypatch.setattr(writer.tempfile, "NamedTemporaryFile", FailAfterPartialWrite)
    with pytest.raises(OSError, match="synthetic partial write failure"):
        writer.atomic_json(target, {"new": "value"})
    assert len(made) == 1
    assert not made[0].exists()
    assert target.read_bytes() == b'{"old":true}\n'
    assert temp_files(tmp_path) == []


def test_replace_failure_cleans_only_current_temp_and_preserves_state(writer, monkeypatch, tmp_path):
    target = tmp_path / "snapshot.json"
    target.write_bytes(b'{"old":true}\n')
    orphan = tmp_path / ".snapshot.json.legacy-pid.tmp"
    orphan.write_bytes(b"HISTORICAL_UNTOUCHED")
    seen = []
    def reject_replace(src, dst):
        seen.append(Path(src))
        assert Path(src).read_text() == '{\n  "new": true\n}\n'
        assert Path(dst) == target
        assert target.read_bytes() == b'{"old":true}\n'
        raise OSError("synthetic replace failure")
    monkeypatch.setattr(writer.os, "replace", reject_replace)
    with pytest.raises(OSError, match="synthetic replace failure"):
        writer.atomic_json(target, {"new": True})
    assert len(seen) == 1
    assert not seen[0].exists()
    assert orphan.read_bytes() == b"HISTORICAL_UNTOUCHED"
    assert temp_files(tmp_path) == [orphan]
    assert target.read_bytes() == b'{"old":true}\n'


def test_successful_replace_is_atomic_and_retains_exact_json(writer, monkeypatch, tmp_path):
    target = tmp_path / "snapshot.json"
    target.write_bytes(b"OLD_BYTES")
    real_replace = writer.os.replace
    calls = []
    def observe_replace(src, dst):
        calls.append((Path(src), Path(dst)))
        assert Path(dst) == target
        assert target.read_bytes() == b"OLD_BYTES"
        assert json.loads(Path(src).read_bytes()) == {"symbols": ["ONEUSDT"]}
        assert Path(src).parent == target.parent
        real_replace(src, dst)
    monkeypatch.setattr(writer.os, "replace", observe_replace)
    writer.atomic_json(target, {"symbols": ["ONEUSDT"]})
    assert len(calls) == 1
    assert target.read_bytes() == b'{\n  "symbols": [\n    "ONEUSDT"\n  ]\n}\n'
    assert temp_files(tmp_path) == []


def test_interrupt_cleans_own_temp_preserves_state(writer, monkeypatch, tmp_path):
    target = tmp_path / "snapshot.json"
    target.write_text("OLD")
    monkeypatch.setattr(writer.os, "replace", lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    with pytest.raises(KeyboardInterrupt):
        writer.atomic_json(target, {"new": 1})
    assert target.read_text() == "OLD"
    assert temp_files(tmp_path) == []


def test_cleanup_error_does_not_mask_primary_replace_failure(writer, monkeypatch, tmp_path):
    target = tmp_path / "snapshot.json"
    target.write_text("OLD")
    def no_replace(*a):
        raise OSError("original replace error")
    original_unlink = Path.unlink
    def no_unlink(self, *args, **kwargs):
        if self.name.startswith(".snapshot.json.") and self.suffix == ".tmp":
            raise PermissionError("synthetic cleanup error")
        return original_unlink(self, *args, **kwargs)
    monkeypatch.setattr(writer.os, "replace", no_replace)
    monkeypatch.setattr(Path, "unlink", no_unlink)
    with pytest.raises(OSError, match="original replace error"):
        writer.atomic_json(target, {"new": 1})
    assert target.read_text() == "OLD"
    # Cleanup failure necessarily leaves an orphan; it must not damage old state.


def test_concurrent_writers_use_distinct_temps_and_final_state_valid(writer, monkeypatch, tmp_path):
    target = tmp_path / "snapshot.json"
    target.write_text("INITIAL")
    count = 8
    barrier = threading.Barrier(count)
    lock = threading.Lock()
    observed = []
    real_replace = writer.os.replace
    def simultaneous_replace(src, dst):
        with lock:
            observed.append(str(src))
        assert Path(src).is_file()
        barrier.wait(timeout=8)
        real_replace(src, dst)
    monkeypatch.setattr(writer.os, "replace", simultaneous_replace)
    with ThreadPoolExecutor(max_workers=count) as pool:
        futures = [pool.submit(writer.atomic_json, target, {"writer": i})
                   for i in range(count)]
        for future in futures:
            future.result(timeout=12)
    assert len(observed) == count
    assert len(set(observed)) == count
    assert json.loads(target.read_text()) in ({"writer": i} for i in range(count))
    assert temp_files(tmp_path) == []


def test_failure_without_previous_state_does_not_create_target(writer, monkeypatch, tmp_path):
    target = tmp_path / "fresh.json"
    monkeypatch.setattr(writer.os, "replace", lambda *_: (_ for _ in ()).throw(OSError("replace failed")))
    with pytest.raises(OSError, match="replace failed"):
        writer.atomic_json(target, {"fresh": True})
    assert not target.exists()
    assert temp_files(tmp_path, "fresh.json") == []
