from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"scripts"/"spot_v4_phase_b_h2_2_guarded_daemon_v1.py"
spec=importlib.util.spec_from_file_location("h22d",SCRIPT)
assert spec and spec.loader
MOD=importlib.util.module_from_spec(spec); spec.loader.exec_module(MOD)

def test_lock_exclusive():
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"x.lock"
        a=MOD.acquire_lock(p); assert a is not None
        try:
            assert MOD.acquire_lock(p) is None
        finally:
            a.close()

def test_parse_last_json():
    x=MOD.parse_last_json('noise\n{"status":"PASS"}\n')
    assert x["status"]=="PASS"

def test_state_payload_no_authority():
    x=MOD.state_payload(
        status="RUNNING",started_at="x",cycles=1,pass_cycles=1,
        partial_errors=0,consecutive_partial_errors=0,
        collector={"status":"PASS","completed_count":5,"remaining_count":35},
    )
    assert x["decision_authority"]=="NONE"
    assert x["execution_effect"]=="NONE"
    assert x["completed_count"]==5
    assert x["remaining_count"]==35
