from __future__ import annotations
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace
import pytest

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "scripts/ops/spot_v4_s8_runtime_entrypoint_per_service_readonly_v2.py"


def target():
    spec=importlib.util.spec_from_file_location("s8_runtime_v2_under_test",SRC)
    assert spec and spec.loader
    m=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_service_specific_flags_not_universal():
    m=target()
    u=m.SERVICE_SPECS["spot-v4-unified-bs-v1.service"]
    s=m.SERVICE_SPECS["spot-v4-canonical-signal-dev-paper-v1.service"]
    assert u["expected"]=={}
    assert s["expected"]["SPOT_V4_FAST_STRENGTH_FIRST_MODE"]=="PAPER_ENFORCE"
    assert len(s["expected"])==4


@pytest.mark.parametrize("pid", [0, 1, -1])
def test_missing_process_inconclusive(pid):
    m=target()
    s=m.SERVICE_SPECS["spot-v4-canonical-signal-dev-paper-v1.service"]
    assert m.status_for_pid(pid,s)["sample"]=="INCONCLUSIVE_NO_RUNNING_PROCESS"


def test_collect_valid_process_evidence_survives_subsequent_no_pid(monkeypatch):
    m=target()
    unit="spot-v4-canonical-signal-dev-paper-v1.service"
    n={unit:0}
    def sysd(u,*props):
        if u==unit:
            n[u]+=1
            pid="32" if n[u]==1 else "0"
        else: pid="0"
        return {"MainPID":pid,"User":"root","ExecStart":str(m.SERVICE_SPECS[u]["script"])+" "+str(m.SERVICE_SPECS[u]["interpreter"])}
    monkeypatch.setattr(m,"show",sysd)
    monkeypatch.setattr(m,"status_for_pid",lambda pid,spec: {"sample":"VALID_RUNNING_LEGACY_PROCESS","policy_flags":{"SPOT_V4_FAST_STRENGTH_FIRST_MODE":"MATCH"},"script_match":True})
    clocks=iter([0.,0.4,1.1,2.])
    monkeypatch.setattr(m.time,"monotonic",lambda:next(clocks,2.))
    monkeypatch.setattr(m.time,"sleep",lambda _:None)
    rows=m.collect(1)
    assert rows[unit]["best"]["sample"]=="VALID_RUNNING_LEGACY_PROCESS"


@pytest.mark.parametrize("bad", ["User","ExecStart","MainPID"])
def test_bad_service_metadata_fail_closed(monkeypatch,bad):
    m=target()
    def sysd(unit,*props):
        out={"MainPID":"10","User":"root",
             "ExecStart":str(m.SERVICE_SPECS[unit]["interpreter"])+" "+str(m.SERVICE_SPECS[unit]["script"])}
        if bad=="User":out["User"]="spotv4micro"
        if bad=="ExecStart":out["ExecStart"]="/usr/bin/python /tmp/unknown.py"
        if bad=="MainPID":out["MainPID"]="NaN"
        return out
    monkeypatch.setattr(m,"show",sysd)
    monkeypatch.setattr(m.time,"monotonic",lambda: 1.0)
    monkeypatch.setattr(m.time,"sleep",lambda _:None)
    monkeypatch.setattr(m,"status_for_pid",lambda *_:{"sample":"VALID_RUNNING_LEGACY_PROCESS","policy_flags":{}})
    r=m.collect(0)
    for row in r.values():
        assert row["best"]["sample"]!="VALID_RUNNING_LEGACY_PROCESS"


def test_bad_args_without_root_does_not_sample(monkeypatch,capsys):
    m=target()
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    monkeypatch.setattr("sys.argv",["script.py"])
    monkeypatch.setattr(m,"collect",lambda *_: (_ for _ in ()).throw(AssertionError("must not run")))
    assert m.main()==40
    assert json.loads(capsys.readouterr().out)["cutover_authorized"] is False


def test_invalid_window_root_does_not_sample(monkeypatch,capsys):
    m=target()
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m,"collect",lambda *_: (_ for _ in ()).throw(AssertionError("must not run")))
    monkeypatch.setattr("sys.argv",["script.py","--seconds","91"])
    assert m.main()==41
    assert json.loads(capsys.readouterr().out)["verdict"]=="BLOCKED_INVALID_SAMPLING_WINDOW"


def test_enforced_no_cutover_even_if_good_runtime(monkeypatch,tmp_path,capsys):
    m=target()
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    p=tmp_path/"source_provenance.txt"
    p.write_text("SHA="+m.SHA+"\nACTIVATED=NO\n")
    monkeypatch.setattr(m,"RELEASE",tmp_path)
    monkeypatch.setattr(m,"collect",lambda *_: {u:{"best":{"sample":"VALID_RUNNING_LEGACY_PROCESS","policy_flags":{}},"observations":1} for u in m.SERVICE_SPECS})
    monkeypatch.setattr("sys.argv",["script.py","--seconds","1"])
    assert m.main()==4
    doc=json.loads(capsys.readouterr().out)
    assert doc["cutover_authorized"] is False
    assert doc["verdict"]=="BLOCKED_NO_S8_PAPER_CUTOVER"
    assert doc["transitive_exchange_live_order_capability"]=="NOT_ATTESTED"
