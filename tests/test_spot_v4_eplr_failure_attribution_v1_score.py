from __future__ import annotations
from datetime import datetime,timezone
import importlib.util,sys
from pathlib import Path
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
P=ROOT/"research/spot_v4_eplr_failure_attribution_v1_score.py"
spec=importlib.util.spec_from_file_location("dscore",P); M=importlib.util.module_from_spec(spec); sys.modules[spec.name]=M; spec.loader.exec_module(M)

class Client:
    def __init__(self,frame): self.frame=frame
    def get_klines_between(self,*args,**kwargs): return self.frame.copy()

def frame(rows):
    return pd.DataFrame(rows)

def row(open_at,high,low,close):
    t=pd.Timestamp(open_at,tz="UTC") if pd.Timestamp(open_at).tzinfo is None else pd.Timestamp(open_at)
    return {"open_time":t,"close_time":t+pd.Timedelta(minutes=5)-pd.Timedelta(milliseconds=1),"open":close,"high":high,"low":low,"close":close}

def frozen():
    return {"entry_plan_id":"EPLR-x","symbol":"XUSDT","entry_reference":100.0,"tp1_price":110.0}

def outcome(stop="2026-09-20T00:04:59.999Z"):
    return {"event_at":stop}

def test_recovery_probe_detects_original_tp1():
    f=frame([row("2026-09-20T00:05:00",111,99,105)])
    r=M._recovery_probe(frozen(),outcome(),observed_at=M.ts("2026-09-20T01:00:00Z"),client=Client(f))
    assert r["original_tp1_hit_after_stop"] is True
    assert r["window_complete"] is False
    assert r["post_stop_mfe_pct_from_frozen_entry"]==11.0

def test_recovery_probe_incomplete_without_hit():
    f=frame([row("2026-09-20T00:05:00",103,98,101)])
    r=M._recovery_probe(frozen(),outcome(),observed_at=M.ts("2026-09-20T01:00:00Z"),client=Client(f))
    assert r["original_tp1_hit_after_stop"] is False
    assert r["window_complete"] is False

def test_recovery_probe_complete_after_48h():
    f=frame([row("2026-09-20T00:05:00",101,98,100)])
    r=M._recovery_probe(frozen(),outcome(),observed_at=M.ts("2026-09-22T01:00:00Z"),client=Client(f))
    assert r["window_complete"] is True

def test_forensic_source_is_pinned():
    assert M.file_sha(M.FORENSIC_PATH)==M.EXPECTED_FORENSIC_SHA
    F=M._load_forensic()
    assert F.DEFAULT_POST_STOP_LOOKAHEAD_HOURS==48.0
    assert F.DEFAULT_DIRECTION_RECOVERY_FLOOR_PCT==2.0

def test_track_c_and_prereg_pins():
    assert len(M.EXPECTED_PREREG_FILE_SHA)==64
    assert len(M.EXPECTED_TRACK_C_SCORE_FILE_SHA)==64
    assert M.PREREG_COMMIT=="29e1329e84c7028ed8c9ffdeb78221e65f00c8d9"
