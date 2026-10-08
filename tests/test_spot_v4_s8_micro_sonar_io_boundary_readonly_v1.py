"""Isolation tests: no production observer import, no state writes."""
import importlib.util
from pathlib import Path
import sys
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / 'scripts/spot_v4_s8_micro_sonar_io_boundary_readonly_v1.py'
spec = importlib.util.spec_from_file_location('sonar_io_audit', SRC)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)

RUNNER = """from pathlib import Path
import os
from screener_v33.spot_v4.micro_sonar_observer_v1 import build_live_snapshot
STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1")
def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(str(data))
    os.replace(path, path)
def main():
    state_path = STATE_ROOT / "state.json"
    latest_path = STATE_ROOT / "latest.json"
    atomic_json(state_path,{})
    atomic_json(latest_path,{})
"""

def fixture(tmp_path, script=RUNNER):
    root = tmp_path / 'code'
    (root / 'scripts').mkdir(parents=True)
    (root / mod.RUNNER).write_text(script)
    output = tmp_path / 'state'
    output.mkdir()
    return root, output

def test_expected_writers_still_no_deploy(tmp_path):
    root, output = fixture(tmp_path)
    report = mod.inspect(root, output)
    assert report['output_files_static'] == ['latest.json', 'state.json']
    assert 'ROOT_OUTPUT_WRITER_DIRFD_SAFETY_NOT_ATTESTED' in report['blockers']
    assert 'OUTPUT_ANCESTOR_AUDITOR_WRITABLE' in report['blockers']
    assert report['deployment_authorized'] is False
    assert report['runs_observer'] is False
    assert not report['root_output_safety_attested']

def test_missing_state_root_blocks(tmp_path):
    root, output = fixture(tmp_path)
    output.rmdir()
    assert 'OUTPUT_ROOT_MISSING_OR_INACCESSIBLE' in mod.inspect(root, output)['blockers']

def test_symlink_state_component_blocks(tmp_path):
    root, output = fixture(tmp_path)
    alias = tmp_path / 'state_alias'
    alias.symlink_to(output, target_is_directory=True)
    assert 'OUTPUT_PATH_SYMLINK_COMPONENT' in mod.inspect(root, alias)['blockers']

def test_unknown_extra_output_blocks(tmp_path):
    root, output = fixture(tmp_path, RUNNER + '\naudit_log = STATE_ROOT / "other.txt"\n')
    assert 'OBSERVER_OUTPUT_TARGETS_NOT_EXACT' in mod.inspect(root, output)['blockers']

def test_dynamic_state_root_blocks(tmp_path):
    dynamic = 'STATE_ROOT = Path(getattr(__import__("os"), "environ").get("X", "/tmp"))'
    root, output = fixture(tmp_path, RUNNER.replace('STATE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1")', dynamic))
    assert 'STATE_ROOT_UNEXPECTED_OR_DYNAMIC' in mod.inspect(root, output)['blockers']

def test_changed_external_import_blocks(tmp_path):
    root, output = fixture(tmp_path, RUNNER.replace('screener_v33.spot_v4.micro_sonar_observer_v1', 'evil_observer'))
    assert 'EXTERNAL_MODULE_ORIGIN_CHANGED' in mod.inspect(root, output)['blockers']

def test_malformed_source_fails_closed(tmp_path):
    root, output = fixture(tmp_path, 'this is not a valid python statement =')
    assert 'OBSERVER_SOURCE_UNREADABLE_OR_INVALID' in mod.inspect(root, output)['blockers']

def test_observer_not_executed(tmp_path):
    root, output = fixture(tmp_path, RUNNER + '\nraise RuntimeError("must never import")\n')
    with patch('subprocess.run', side_effect=AssertionError('executed subprocess')):
        report = mod.inspect(root, output)
    assert not report['runs_observer']
    assert not report['mutates_runtime']

def test_static_direct_subprocess_not_silently_trusted(tmp_path):
    root, output = fixture(tmp_path, RUNNER + '\nimport subprocess\nsubprocess.run(["echo", "no"])\n')
    assert 'OBSERVER_DIRECT_PROCESS_CALL_REQUIRES_REVIEW' in mod.inspect(root, output)['blockers']
