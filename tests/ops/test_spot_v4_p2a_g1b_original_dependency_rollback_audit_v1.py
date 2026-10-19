"""G1B source-only dependency audit and synthetic rollback: no production actions."""
from __future__ import annotations
from pathlib import Path
import inspect

import pytest

from scripts.ops.spot_v4_p2a_g1b_original_dependency_rollback_audit_v1 import (
    CLIENT, OBSERVER, ENTRY_UNIFIED, ENTRY_SIGNAL, MODEL,
    local_deps, safe_read, staged_path_check, exercise_atomic_pointer_rollback,
)


def tiny_sources():
    return {
        'screener_v33/__init__.py': b'from .config import VERSION\n',
        'screener_v33/config.py': b'VERSION="synthetic"\n',
        'screener_v33/client.py': b'from .config import VERSION\n',
        'screener_v33/spot_v4/__init__.py': b'',
        'screener_v33/spot_v4/a.py': b'from screener_v33.client import Z\n',
        'scripts/__init__.py': b'',
        ENTRY_UNIFIED: b'from screener_v33.spot_v4.a import f\n',
        ENTRY_SIGNAL: b'from screener_v33.client import BinancePublicClient\n',
    }


def test_relative_import_in_package_init_resolves_real_config():
    result=local_deps(tiny_sources(),ENTRY_UNIFIED)
    assert result['parse_errors']==[]
    assert result['unresolved_local_module_names']==[]
    assert result['visited_static_local_source_files']>=4


def test_two_source_owner_import_roots_static_checks():
    sources=tiny_sources()
    for entry in (ENTRY_UNIFIED, ENTRY_SIGNAL):
        result=local_deps(sources,entry)
        assert result['unresolved_local_module_names']==[],result
        assert result['coverage']=='AST_STATIC_IMPORT_ONLY_NO_RUNTIME_IMPORT_PROOF'


def test_unresolved_local_module_is_reported_not_approvable():
    s=tiny_sources()
    s[ENTRY_UNIFIED]+=b'from screener_v33.spot_v4.absent import x\n'
    r=local_deps(s,ENTRY_UNIFIED)
    assert 'screener_v33.spot_v4.absent' in r['unresolved_local_module_names']


def test_syntax_errors_not_silently_passed():
    s=tiny_sources()
    s[ENTRY_SIGNAL]=b'broken python !?!'
    r=local_deps(s,ENTRY_SIGNAL)
    assert ENTRY_SIGNAL in r['parse_errors']


def test_symlink_source_rejected(tmp_path):
    root=tmp_path/'root';root.mkdir()
    outside=tmp_path/'private';outside.write_text('secret')
    (root/'file.py').symlink_to(outside)
    with pytest.raises(ValueError,match='SYMLINK'):
        safe_read(root,'file.py')


def test_unknown_root_and_stage_destination_rejected(tmp_path):
    root=tmp_path/'safe';root.mkdir()
    with pytest.raises(ValueError):
        staged_path_check(root/'outside-p2a')
    with pytest.raises(ValueError):
        staged_path_check(Path('/home/coin_screener_v4_0_0_rc1_1/app/screener_v33'))


def test_atomic_pointer_rollforward_and_revert_ONLY_sandbox(tmp_path):
    fake_stage=tmp_path/'simulation';fake_stage.mkdir()
    r=exercise_atomic_pointer_rollback(fake_stage)
    assert r['forward']=='revision_B'
    assert r['rolled_back_to']=='revision_A'
    assert r['production_cutover_approved'] is False
    assert r['actual_systemd_or_app_pointer_changed'] is False
    assert (fake_stage/'rollback_simulation/selected').readlink()==Path('revision_A')


def test_stage_swap_same_dir_no_service_calls():
    import scripts.ops.spot_v4_p2a_g1b_original_dependency_rollback_audit_v1 as module
    text=inspect.getsource(module)
    assert MODEL in text
    for forbidden in ('systemctl restart','systemctl stop','systemctl start',
                      'urllib.request.urlopen','requests.get(','socket.socket(','create_order('):
        assert forbidden not in text
    assert '"can_enable_observer_now": False' in text
    assert '"four_coin_pilot_authorized": False' in text


def test_no_fake_production_approval_from_import_inventory():
    r=local_deps(tiny_sources(),ENTRY_UNIFIED)
    assert r['coverage']!='RUNTIME_IMPORT_VERIFIED'
    assert r['entrypoint']==ENTRY_UNIFIED
