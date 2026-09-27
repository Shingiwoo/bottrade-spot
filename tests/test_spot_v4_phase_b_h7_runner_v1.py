from __future__ import annotations
from datetime import UTC, datetime
import importlib.util
import json
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research"/"spot_v4_phase_b_h7_runner_v1.py"
spec=importlib.util.spec_from_file_location("h7b",P)
assert spec and spec.loader
M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)


def test_forward_trim_preserves_source_lines_and_excludes_overlap():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        src=root/"forward.jsonl"
        rows=[
            {"decision":{"ready_at":"2026-09-24T19:00:00Z"},"x":1},
            {"decision":{"ready_at":"2026-09-24T20:00:00Z"},"x":2},
            {"decision":{"ready_at":"2026-09-24T21:00:00Z"},"x":3},
        ]
        raw="".join(json.dumps(x,separators=(",",":"))+"\n" for x in rows).encode()
        src.write_bytes(raw)
        receipt=M.freeze_forward_nonoverlap(
            source_path=src,
            historical_last=datetime(2026,9,24,20,0,0,tzinfo=UTC),
            output_root=root/"out",
        )
        assert receipt["source_row_count"]==3
        assert receipt["overlap_or_equal_row_count"]==2
        assert receipt["nonoverlap_row_count"]==1
        selected=(root/"out"/"forward_a2_nonoverlap_snapshot.jsonl").read_bytes()
        assert selected==(json.dumps(rows[2],separators=(",",":"))+"\n").encode()


def test_phase_b_runner_has_no_trading_authority():
    source=P.read_text()
    assert '"decision_authority":"NONE"' in source
    assert '"calibration_performed":False' in source
    assert '"a3_2_started":False' in source
