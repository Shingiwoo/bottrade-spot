"""S8 P0.10 paired protected Micro integrity ROOT audit: synthetic tests only."""
from __future__ import annotations
import importlib.util
import json
import os
from pathlib import Path

import pytest

SRC=(Path(__file__).resolve().parents[1]/
     "scripts/ops/spot_v4_s8_p010_protected_micro_paired_state_integrity_root_readonly_v1.py")


@pytest.fixture
def m(monkeypatch):
    spec=importlib.util.spec_from_file_location("s8_p010_pair",SRC)
    assert spec and spec.loader
    v=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(v)
    # For tests only: use the isolated scratch directory and UID994; no root
    # elevation and no production protected filesystem state is referenced.
    monkeypatch.setattr(v,"_root_ancestor_check",lambda _:None)
    monkeypatch.setattr(v,"_secure_open_dir",
                        lambda path:os.open(path,os.O_RDONLY|os.O_DIRECTORY|
                                                 os.O_NOFOLLOW|os.O_CLOEXEC))
    monkeypatch.setattr(v,"EXPECTED_FILE_UIDS",frozenset((os.geteuid(),)))
    return v


@pytest.fixture
def protected(m,tmp_path):
    d=tmp_path/"protected"
    d.mkdir()
    for n in m.NAMES:
        value={"model":m.EXPECTED_MODELS[n],
               "schema_version":m.EXPECTED_SCHEMA_VERSION,
               "fixture":"secret_private_not_allowed_in_report"}
        if n=="latest.json":value["counts"]={"total":3}
        (d/n).write_text(json.dumps(value),encoding="utf-8")
        (d/n).chmod(0o660)  # Synthetic mirror of protected DAC (no other rights).
    return d


def test_both_json_sha_stable_no_go_and_no_payload_leak(m,protected):
    result=m.scan_twice(protected,sleep_fn=lambda _:None)
    assert result["paired_json_observation_complete"] is True
    assert result["two_sample_metadata_and_sha_stable"] is True
    assert result["verdict"]=="NO_GO_READONLY_PROTECTED_PAIR_OBSERVED"
    assert result["writer_freeze_verified"] is False
    assert result["snapshot_generation_atomicity_attested"] is False
    assert result["independent_restore_passed"] is False
    assert result["quarantine_authorized"] is False
    assert result["s8_cutover_authorized"] is False
    assert "secret_private_not_allowed_in_report" not in json.dumps(result)
    assert all(len(result["observed"]["files"][n]["sha256"])==64
               for n in m.NAMES)


def test_two_scan_change_fails_stability_without_calling_freeze(m,protected):
    p=protected/"latest.json"
    def mutate(_:float):
        d=json.loads(p.read_text())
        d["changed_fixture"]="updated"
        p.write_text(json.dumps(d))
    r=m.scan_twice(protected,sleep_fn=mutate)
    assert r["two_sample_metadata_and_sha_stable"] is False
    assert r["verdict"]=="BLOCKED_CHANGED_BETWEEN_SCANS"
    assert r["quarantine_authorized"] is False


def test_missing_second_file_fails_closed(m,protected):
    (protected/"state.json").unlink()
    with pytest.raises(FileNotFoundError):
        m.scan_twice(protected,sleep_fn=lambda _:None)


def test_latest_counts_must_be_object(m,protected):
    p=protected/"latest.json"
    d=json.loads(p.read_text())
    d.pop("counts")
    p.write_text(json.dumps(d))
    with pytest.raises(m.Blocked,match="LATEST_COUNTS"):
        m._sample(protected)


def test_expected_model_required(m,protected):
    p=protected/"state.json"
    d=json.loads(p.read_text())
    d["model"]="UNEXPECTED"
    p.write_text(json.dumps(d))
    with pytest.raises(m.Blocked,match="MODEL_OR_SCHEMA"):
        m._sample(protected)


def test_json_syntax_corruption_fails(m,protected):
    (protected/"latest.json").write_text("{invalid")
    with pytest.raises(m.Blocked,match="JSON_SYNTAX_INVALID"):
        m._sample(protected)


def test_reject_json_duplicate_keys(m,protected):
    p=protected/"latest.json"
    p.write_text('{"model":"SPOT_V4_MICRO_SONAR_OBSERVER_V1",'
                 '"schema_version":"1.0.0","counts":{},'
                 '"counts":{"total":3}}')
    with pytest.raises(m.Blocked,match="JSON_DUPLICATE_KEYS"):
        m._sample(protected)


def test_reject_json_nonfinite(m,protected):
    p=protected/"latest.json"
    p.write_text('{"model":"SPOT_V4_MICRO_SONAR_OBSERVER_V1",'
                 '"schema_version":"1.0.0","counts":{"x":NaN}}')
    with pytest.raises(m.Blocked,match="JSON_NONFINITE_NUMBER"):
        m._sample(protected)


def test_symlink_not_followed(m,protected,tmp_path):
    other=tmp_path/"external"
    other.write_text("TOP_SECRET")
    link=protected/"latest.json"
    link.unlink()
    link.symlink_to(other)
    with pytest.raises(OSError):
        m._sample(protected)
    assert other.read_text()=="TOP_SECRET"


def test_hardlink_not_allowed(m,protected):
    p=protected/"state.json"
    alias=protected/"alias"
    alias.hardlink_to(p)
    with pytest.raises(m.Blocked,match="NONREGULAR_OR_HARDLINK"):
        m._sample(protected)


def test_oversized_file_fails_without_large_allocation(m,monkeypatch,protected):
    monkeypatch.setattr(m,"MAX_FILE_BYTES",32)
    with pytest.raises(m.Blocked,match="FILE_OWNER_MODE_OR_SIZE"):
        m._sample(protected)


def test_unknown_file_name_cannot_be_requested(m,protected):
    fd=os.open(protected,os.O_RDONLY|os.O_DIRECTORY)
    try:
        with pytest.raises(m.Blocked,match="UNEXPECTED_FILE"):
            m._read_one(fd,"../sensitive",protected.stat().st_dev)
    finally:
        os.close(fd)


def test_main_nonroot_refuses_without_io(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:994)
    monkeypatch.setattr(m,"scan_twice",
                        lambda: (_ for _ in ()).throw(AssertionError("must not scan")))
    assert m.main()==40
    data=json.loads(capsys.readouterr().out)
    assert data["verdict"]=="BLOCKED_ROOT_REQUIRED"


def test_main_root_args_refused_without_io(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["program","--restore"])
    monkeypatch.setattr(m,"scan_twice",
                        lambda: (_ for _ in ()).throw(AssertionError("must not scan")))
    assert m.main()==42
    assert json.loads(capsys.readouterr().out)["verdict"]=="BLOCKED_ARGUMENTS"


def test_root_failclosed_does_not_print_exception_details(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m.sys,"argv",["program"])
    def fail():
        raise ValueError("SENSITIVE_JSON_FIXTURE_TOKEN")
    monkeypatch.setattr(m,"scan_twice",fail)
    assert m.main()==4
    output=capsys.readouterr().out
    assert "SENSITIVE_JSON_FIXTURE_TOKEN" not in output
    assert json.loads(output)["quarantine_authorized"] is False


def test_source_does_not_mutate_production():
    s=SRC.read_text()
    for text in ("systemctl stop","systemctl start","subprocess.run(",
                 "os.replace(","os.rename(","os.unlink(","shutil.rmtree(",
                 "chmod(", "chown(", "setfacl", "open(", "write_bytes("):
        # os.open is constrained to O_RDONLY and only used for input.
        if text=="open(":
            assert "open(name, os.O_RDONLY" in s
        else:
            assert text not in s
