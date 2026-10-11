"""S8 P0.5 synthetic unit manifest and in-memory-only freeze/restore tests."""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import stat
from types import SimpleNamespace

import pytest


SOURCE = (Path(__file__).resolve().parents[1] /
    "scripts/ops/spot_v4_s8_p05_writer_freeze_readonly_manifest_rehearsal_v1.py")


@pytest.fixture
def m(monkeypatch):
    spec = importlib.util.spec_from_file_location("s8_p05_freeze",SOURCE)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod.os,"geteuid",lambda:994)
    return mod


def fake_systemctl(m, *, file_root: Path, timer_states: dict[str,str] | None=None,
                   dropins: bool=False, mutated_fragment: bool=False):
    states={n:"active" for n in m.EXPECTED_ACTIVE_SPOT_TIMERS}
    if timer_states: states.update(timer_states)
    call_log=[]
    def read(*args):
        call_log.append(args)
        assert args[0] in ("show","list-timers")
        if args[0]=="list-timers":
            return "\n".join(f" - - - - {n} {n.replace('.timer','.service')}" for n in sorted(states))
        name=args[1]
        if "-p" in args and "FragmentPath" in args:
            return "\n".join((
                f"FragmentPath={file_root/name}",
                f"DropInPaths={'/etc/systemd/system/untrusted.conf' if dropins else ''}",
                f"ActiveState={states.get(name,'inactive')}",
                "SubState=waiting",
                "UnitFileState=enabled",
                "MainPID=0",
            ))
        return f"ActiveState={states.get(name,'inactive')}\n"
    return read,call_log


def fake_fragment_stub(m,monkeypatch,match=True):
    def stub(path, expected):
        return {"hash_matches_pin":match,"sha256":expected if match else "0"*64,
                "uid":0,"mode":0o644}
    monkeypatch.setattr(m,"_pinned_fragment",stub)


def test_exact_scope_and_no_service_mutation_methods(m,monkeypatch):
    assert set(m.CANDIDATE_TIMER_SCOPE).issubset(m.EXPECTED_ACTIVE_SPOT_TIMERS)
    source=SOURCE.read_text()
    for token in ("systemctl stop", "systemctl start", "os.unlink(", "os.rename("):
        assert token not in source
    assert "production_quarantine_performed" in source


def test_pinned_fragment_validates_sha_owner_and_mode(m):
    class F:
        def lstat(self):
            return SimpleNamespace(st_mode=stat.S_IFREG | 0o644,st_uid=0)
        def read_bytes(self):
            return b"SYNTHETIC_UNIT"
    import hashlib
    digest=hashlib.sha256(b"SYNTHETIC_UNIT").hexdigest()
    out=m._pinned_fragment(F(),digest)
    assert out["hash_matches_pin"] is True
    assert out["sha256"]==digest
    assert m._pinned_fragment(F(),"0"*64)["hash_matches_pin"] is False


def test_pinned_fragment_rejects_untrusted_owner_and_permissions(m):
    class F:
        def __init__(self,uid,mode):self.uid,self.mode=uid,mode
        def lstat(self):return SimpleNamespace(st_mode=stat.S_IFREG|self.mode,st_uid=self.uid)
        def read_bytes(self):return b"x"
    with pytest.raises(m.FreezeBlocked,match="OWNER_OR_PERMISSIONS"):
        m._pinned_fragment(F(994,0o644),"")
    with pytest.raises(m.FreezeBlocked,match="OWNER_OR_PERMISSIONS"):
        m._pinned_fragment(F(0,0o666),"")


def test_snapshot_detects_expected_active_timers(m,monkeypatch,tmp_path):
    fake_fragment_stub(m,monkeypatch)
    reader,calls=fake_systemctl(m,file_root=tmp_path)
    result=m.snapshot(reader=reader,file_root=tmp_path)
    assert len(result["units"])==6
    assert result["active_spot_timers"]==sorted(m.EXPECTED_ACTIVE_SPOT_TIMERS)
    assert result["unknown_active_spot_timers"]==[]
    assert result["missing_expected_active_spot_timers"]==[]
    assert result["every_known_fragment_matches_pin"] is True
    assert result["all_writers_frozen"] is False
    assert result["production_freeze_authorized"] is False
    assert all(c[0] in ("show","list-timers") for c in calls)


def test_snapshot_rejects_dropins(m,monkeypatch,tmp_path):
    fake_fragment_stub(m,monkeypatch)
    reader,_=fake_systemctl(m,file_root=tmp_path,dropins=True)
    with pytest.raises(m.FreezeBlocked,match="UNPINNED_UNIT_SOURCE"):
        m.snapshot(reader=reader,file_root=tmp_path)


def test_unknown_active_timer_cannot_be_silently_accepted(m,monkeypatch,tmp_path):
    fake_fragment_stub(m,monkeypatch)
    reader,_=fake_systemctl(
        m,file_root=tmp_path,timer_states={"spot-v4-unreviewed-writer.timer":"active"}
    )
    result=m.snapshot(reader=reader,file_root=tmp_path)
    assert result["unknown_active_spot_timers"]==["spot-v4-unreviewed-writer.timer"]
    assert result["production_freeze_authorized"] is False


def test_changed_fragment_hash_is_detected_but_no_freeze(m,monkeypatch,tmp_path):
    fake_fragment_stub(m,monkeypatch,match=False)
    reader,_=fake_systemctl(m,file_root=tmp_path)
    result=m.snapshot(reader=reader,file_root=tmp_path)
    assert result["every_known_fragment_matches_pin"] is False
    assert result["all_writers_frozen"] is False


def test_synthetic_full_freeze_restores_original_and_inactive(m):
    originals=dict(zip(m.CANDIDATE_TIMER_SCOPE,("active","inactive","active")))
    report=m.synthetic_freeze_restore_fixture(originals)
    assert report["all_prior_timer_states_restored"] is True
    assert report["prior_timer_state_hash"]==report["restored_timer_state_hash"]
    assert report["production_timers_touched"] is False
    assert report["real_writer_freeze_tested"] is False
    assert report["real_restore_rehearsed"] is False


@pytest.mark.parametrize("fail_at",[0,1,2])
def test_synthetic_stage_failure_rolls_back_only_changed_timers(m,fail_at):
    originals={name:"active" for name in m.CANDIDATE_TIMER_SCOPE}
    result=m.synthetic_freeze_restore_fixture(originals,fail_at=fail_at)
    assert result["failure_injected"] is True
    assert result["all_prior_timer_states_restored"] is True
    assert result["production_timers_touched"] is False


def test_synthetic_missing_scope_or_invalid_state_is_blocked(m):
    with pytest.raises(m.FreezeBlocked,match="MISSING_EXACT"):
        m.synthetic_freeze_restore_fixture({})
    bad={name:"unknown" for name in m.CANDIDATE_TIMER_SCOPE}
    with pytest.raises(m.FreezeBlocked,match="UNKNOWN_INITIAL"):
        m.synthetic_freeze_restore_fixture(bad)


def test_observe_never_claims_production_freeze_even_if_stable(m,monkeypatch,tmp_path):
    fake_fragment_stub(m,monkeypatch)
    reader,calls=fake_systemctl(m,file_root=tmp_path)
    out=m.observe(reader=reader,file_root=tmp_path,sleep_fn=lambda t:None)
    assert out["two_pass_metadata_stable"] is True
    assert out["synthetic_rehearsal"]["all_prior_timer_states_restored"] is True
    for key in ("coordinated_freeze_performed","live_file_descriptors_zero_attested",
                "cron_writers_covered","snapshot_atomic","ledger_and_dedup_restored",
                "s8_cutover_authorized","production_quarantine_performed"):
        assert out[key] is False
    assert all(x[0] in ("show","list-timers") for x in calls)


def test_root_does_not_query_or_mutate_anything(m,monkeypatch,capsys):
    monkeypatch.setattr(m.os,"geteuid",lambda:0)
    monkeypatch.setattr(m,"_systemctl",lambda *a: (_ for _ in ()).throw(AssertionError()))
    monkeypatch.setattr(m.sys,"argv",["safe-readonly"])
    assert m.main()==4
    out=json.loads(capsys.readouterr().out)
    assert out["verdict"]=="BLOCKED_INCOMPLETE_PREVIEW"
    assert out["s8_cutover_authorized"] is False


def test_extra_cli_flags_rejected_before_collection(m,monkeypatch,capsys):
    monkeypatch.setattr(m.sys,"argv",["safe-readonly","--freeze"])
    monkeypatch.setattr(m,"_systemctl",lambda *a: (_ for _ in ()).throw(AssertionError()))
    assert m.main()==42
    assert json.loads(capsys.readouterr().out)["verdict"]=="BLOCKED_READONLY_NO_ARGUMENTS"
