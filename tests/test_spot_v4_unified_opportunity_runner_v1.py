from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import tempfile


def _load_runner():
    root = Path(__file__).resolve().parents[1]
    path = root / "scripts" / "spot_v4_unified_opportunity_v1.py"
    spec = importlib.util.spec_from_file_location("uo_runner_test_target", path)
    module = importlib.util.module_from_spec(spec)
    assert spec is not None and spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_tail_reader_skips_partial_concurrent_append():
    runner = _load_runner()
    first = {"observed_at": "2026-09-22T02:00:00+00:00", "candidates": [1]}
    second = {"observed_at": "2026-09-22T02:05:00+00:00", "candidates": [2]}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ledger.jsonl"
        path.write_bytes(
            (json.dumps(first) + "\n" + json.dumps(second) + "\n" + '{"observed_at":').encode("utf-8")
        )
        assert runner._read_last_jsonl(path) == second


def test_tail_reader_reads_latest_complete_row_without_trailing_newline():
    runner = _load_runner()
    first = {"n": 1}
    second = {"n": 2}
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ledger.jsonl"
        path.write_text(json.dumps(first) + "\n" + json.dumps(second), encoding="utf-8")
        assert runner._read_last_jsonl(path) == second
