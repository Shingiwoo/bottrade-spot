from __future__ import annotations

import gzip
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import time


ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location(
        "_retention_v1",
        ROOT / "scripts/spot_v4_research_storage_retention_v1.py",
    )
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    import sys
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def _runtime_layout(root: Path) -> Path:
    events = root / "research/spot_v4_signal_dev_paper_v1/events"
    events.mkdir(parents=True, exist_ok=True)
    (root / "research/spot_v4_signal_dev_paper_v1/.runner.lock").touch()
    return events


def test_fast_strength_rotation_preserves_full_evidence_in_gzip():
    m = _load()
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        runtime = base / "runtime"
        backup = base / "backup"
        events = _runtime_layout(runtime)
        source = events / "fast_strength_first.jsonl"
        rows = [
            {"at": "2026-10-01T00:00:00Z", "symbol": "AAAUSDT", "x": "a" * 200},
            {"at": "2026-10-01T00:01:00Z", "symbol": "BBBUSDT", "x": "b" * 200},
        ]
        raw = "".join(json.dumps(x, sort_keys=True) + "\n" for x in rows)
        source.write_text(raw, encoding="utf-8")

        result = m.rotate_fast_strength_first(
            runtime, backup, rotate_bytes=1, execute=True
        )

        assert result["status"] == "ROTATED_AND_ARCHIVED"
        assert source.exists()
        assert source.stat().st_size == 0
        archive = Path(result["archive"]["archive_path"])
        assert archive.exists()
        with gzip.open(archive, "rt", encoding="utf-8") as handle:
            assert handle.read() == raw
        assert result["archive"]["line_count"] == 2
        assert result["archive"]["source_bytes"] == len(raw.encode())


def test_fast_strength_below_threshold_is_noop():
    m = _load()
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        runtime = base / "runtime"
        backup = base / "backup"
        events = _runtime_layout(runtime)
        source = events / "fast_strength_first.jsonl"
        source.write_text('{"x":1}\n', encoding="utf-8")

        result = m.rotate_fast_strength_first(
            runtime, backup, rotate_bytes=1024, execute=True
        )

        assert result["status"] == "BELOW_THRESHOLD"
        assert source.read_text(encoding="utf-8") == '{"x":1}\n'


def test_stale_log_archives_and_resets_only_when_old_large_and_closed():
    m = _load()
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        runtime = base / "runtime"
        backup = base / "backup"
        log = runtime / "research/example/scheduler.log"
        log.parent.mkdir(parents=True, exist_ok=True)
        raw = ("line\n" * 100).encode()
        log.write_bytes(raw)
        old = time.time() - 1000
        os.utime(log, (old, old))

        result = m.archive_stale_log(
            log,
            backup,
            min_bytes=1,
            min_age_seconds=10,
            execute=True,
            now=time.time(),
        )

        assert result["status"] == "ARCHIVED_AND_RESET"
        assert log.exists()
        assert log.stat().st_size == 0
        archive = Path(result["archive"]["archive_path"])
        assert "example" in str(archive.parent)
        with gzip.open(archive, "rb") as handle:
            assert handle.read() == raw


def test_open_stale_log_is_never_rotated():
    m = _load()
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        log = base / "scheduler.log"
        log.write_bytes(b"x" * 100)
        old = time.time() - 1000
        os.utime(log, (old, old))

        with log.open("rb"):
            result = m.archive_stale_log(
                log,
                base / "backup",
                min_bytes=1,
                min_age_seconds=10,
                execute=True,
                now=time.time(),
            )

        assert result["status"] == "OPEN_BY_PROCESS_SKIP"
        assert log.stat().st_size == 100


def test_housekeeping_wrapper_uses_single_owner_and_no_legacy_blind_delete():
    text = (ROOT / "deploy/spot_v4_storage_housekeeping_v2").read_text(
        encoding="utf-8"
    )
    assert "/home/coin_screener_v4_0_0_rc1_1/discovery" not in text
    assert "rm -rf --one-file-system" not in text
    assert "spot_v4_research_storage_retention_v1.py" in text
    assert '"$PY" "$RETENTION" --execute' in text
    assert "spot-v4-s8-derived-csv-cleanup-v1.py" in text
    assert "spot-v4-safe-scratch-retention-v1.py" in text


def test_housekeeping_timer_has_deterministic_first_and_repeat_schedule():
    text = (ROOT / "deploy/spot-v4-storage-housekeeping-v2.timer").read_text(
        encoding="utf-8"
    )
    assert "OnActiveSec=10min" in text
    assert "OnUnitInactiveSec=1h" in text
    assert "OnUnitActiveSec=" not in text
    assert "Unit=spot-v4-storage-housekeeping.service" in text
