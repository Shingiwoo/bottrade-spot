"""Only the same exact S8 owner input set can contribute Native WATCH."""
from datetime import datetime,timezone
from pathlib import Path
from spot_v4_web import adapter

NOW=datetime(2026,10,22,tzinfo=timezone.utc)


def test_opt_in_uses_s8_four_way_source_and_ledger(monkeypatch,tmp_path):
    scoped=tmp_path/'s8';legacy=tmp_path/'legacy'
    ledger=scoped/'spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts.jsonl'
    ledger.parent.mkdir(parents=True);ledger.write_text('{}\n')
    monkeypatch.setattr(adapter,'_NATIVE_S8_RESEARCH_ROOT',scoped)
    monkeypatch.setenv('SPOT_V4_WEB_NATIVE_S8_READ_ONLY','READ_ONLY')
    read_paths=[];captured=[]
    monkeypatch.setattr(adapter,'read',lambda p:read_paths.append(p) or {'source':str(p)})
    monkeypatch.setattr(adapter,'load_current_native_watch',
                        lambda p,**kw:captured.append((p,kw)) or [{'status':'WATCH'}])
    got=adapter._current_native_watch_evidence(legacy,{'legacy':True},NOW)
    assert got==[{'status':'WATCH'}]
    assert captured[0][0]==ledger
    assert len(read_paths)==4 and all(p.is_relative_to(scoped) for p in read_paths)
    assert captured[0][1]['opportunities']=={'source':str(scoped/'spot_v4_unified_opportunity_v1/latest.json')}


def test_default_and_unknown_mode_never_splice_s8(monkeypatch,tmp_path):
    legacy=tmp_path/'legacy';scoped=tmp_path/'s8'
    ledger=legacy/'spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts.jsonl'
    ledger.parent.mkdir(parents=True);ledger.write_text('{}\n')
    monkeypatch.setattr(adapter,'_NATIVE_S8_RESEARCH_ROOT',scoped)
    paths=[];seen=[]
    monkeypatch.setattr(adapter,'read',lambda p:paths.append(p) or {})
    monkeypatch.setattr(adapter,'load_current_native_watch',lambda p,**kw:seen.append(kw) or [])
    monkeypatch.delenv('SPOT_V4_WEB_NATIVE_S8_READ_ONLY',raising=False)
    assert adapter._current_native_watch_evidence(legacy,{'legacy':True},NOW)==[]
    assert seen[0]['opportunities']=={'legacy':True}
    assert len(paths)==3 and all(p.is_relative_to(legacy) for p in paths)
    monkeypatch.setenv('SPOT_V4_WEB_NATIVE_S8_READ_ONLY','WRITER')
    assert adapter._current_native_watch_evidence(legacy,{},NOW)==[]
    assert len(seen)==1
