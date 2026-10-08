"""S8R-4N Plan 2: Micro Sonar writer/output boundary, inspection only.

Do not import or execute the inspected observer or its dependencies. This is
an *incomplete* provenance check, never a deployment or order authorization.
The current root-run writer has an externally managed source directory and a
mutable research output path; separating these is a mandatory migration gate.
"""
from __future__ import annotations

import ast
import json
import os
from pathlib import Path
import stat
from typing import Any

WORKTREE = Path('/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1')
RUNNER = Path('scripts/spot_v4_micro_sonar_observer_v1.py')
EXPECTED_OUTPUT_ROOT = Path('/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_micro_sonar_observer_v1')
_ALLOWED_OUTPUT_FILES = frozenset({'latest.json', 'state.json'})


def _call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        base = _call_name(node.value)
        return f'{base}.{node.attr}' if base else node.attr
    return ''


def _static_path_argument(node: ast.AST) -> str | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.Call) and _call_name(node.func) == 'Path' and len(node.args) == 1:
        return _static_path_argument(node.args[0])
    return None


def _output_declared(tree: ast.Module) -> str | None:
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'STATE_ROOT' for t in stmt.targets):
            return _static_path_argument(stmt.value)
    return None


def _path_controls(path: Path) -> dict[str, Any]:
    """Read current auditor-UID permissions; never attest other principals."""
    parts = [path, *path.parents]
    info = []
    for item in reversed(parts):
        try:
            st = item.lstat()
        except OSError:
            info.append({'path': str(item), 'status': 'MISSING_OR_INACCESSIBLE'})
            continue
        info.append({
            'path': str(item), 'status': 'READ', 'uid': st.st_uid,
            'mode': oct(stat.S_IMODE(st.st_mode)),
            'symlink': stat.S_ISLNK(st.st_mode),
            'auditor_can_write': os.access(item, os.W_OK),
        })
    existing = [p for p in info if p['status'] == 'READ']
    return {
        'ancestors': info,
        'any_symlink': any(p['symlink'] for p in existing),
        'any_nonroot_writable_ancestor': any(p['auditor_can_write'] for p in existing),
        'path_complete': bool(info and info[-1]['status'] == 'READ'),
    }


def inspect(worktree: Path = WORKTREE, expected_output: Path = EXPECTED_OUTPUT_ROOT) -> dict[str, Any]:
    blockers: set[str] = set()
    runner = worktree / RUNNER
    try:
        if runner.is_symlink() or worktree.is_symlink():
            blockers.add('OBSERVER_SOURCE_SYMLINK')
        tree = ast.parse(runner.read_text(encoding='utf-8'), filename=str(runner))
    except (OSError, UnicodeError, SyntaxError):
        blockers.add('OBSERVER_SOURCE_UNREADABLE_OR_INVALID')
        tree = None
    declared = _output_declared(tree) if tree else None
    if not declared or not Path(declared).is_absolute() or Path(declared) != expected_output:
        blockers.add('STATE_ROOT_UNEXPECTED_OR_DYNAMIC')
    seen_writers: set[str] = set()
    seen_targets: set[str] = set()
    external_calls: set[str] = set()
    import_roots: set[str] = set()
    if tree:
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                if node.module.startswith('screener_v33'):
                    import_roots.add(node.module)
            if isinstance(node, ast.Call):
                name = _call_name(node.func)
                if name in {'atomic_json', 'os.replace', 'Path.write_text', 'Path.mkdir'} or name.endswith(('.write_text', '.mkdir', '.replace')):
                    seen_writers.add(name)
                if name in {'subprocess.run', 'subprocess.Popen', 'os.system', 'eval', 'exec'}:
                    external_calls.add(name)
            if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div) and isinstance(node.left, ast.Name) and node.left.id == 'STATE_ROOT':
                if isinstance(node.right, ast.Constant) and isinstance(node.right.value, str):
                    seen_targets.add(node.right.value)
    if not _ALLOWED_OUTPUT_FILES.issubset(seen_targets) or seen_targets != _ALLOWED_OUTPUT_FILES:
        blockers.add('OBSERVER_OUTPUT_TARGETS_NOT_EXACT')
    if not {'atomic_json', 'os.replace'}.issubset(seen_writers):
        blockers.add('OBSERVER_WRITE_PATTERN_CHANGED')
    if 'screener_v33.spot_v4.micro_sonar_observer_v1' not in import_roots:
        blockers.add('EXTERNAL_MODULE_ORIGIN_CHANGED')
    if external_calls:
        blockers.add('OBSERVER_DIRECT_PROCESS_CALL_REQUIRES_REVIEW')
    # Root-owned writes via os.replace/mkdir do not prove dirfd-pinned paths.
    if {'os.replace', 'atomic_json'}.issubset(seen_writers):
        blockers.add('ROOT_OUTPUT_WRITER_DIRFD_SAFETY_NOT_ATTESTED')
    controls = _path_controls(expected_output)
    if controls['any_symlink']:
        blockers.add('OUTPUT_PATH_SYMLINK_COMPONENT')
    if controls['any_nonroot_writable_ancestor']:
        blockers.add('OUTPUT_ANCESTOR_AUDITOR_WRITABLE')
    if not controls['path_complete']:
        blockers.add('OUTPUT_ROOT_MISSING_OR_INACCESSIBLE')
    return {
        'model': 'SPOT_V4_S8_MICRO_SONAR_IO_BOUNDARY_READONLY_V1',
        'observer_source': str(runner),
        'declared_output_root': declared,
        'expected_output_root': str(expected_output),
        'output_files_static': sorted(seen_targets),
        'writer_calls_static': sorted(seen_writers),
        'module_imports_static': sorted(import_roots),
        'output_access': controls,
        'blockers': sorted(blockers),
        'source_acl_attested': False,
        'interpreter_dependency_attested': False,
        'root_output_safety_attested': False,
        'order_capability_attested': False,
        'runs_observer': False,
        'mutates_runtime': False,
        'deployment_authorized': False,
        'verdict': 'BLOCKED_NO_DEPLOY',
    }


if __name__ == '__main__':
    print(json.dumps(inspect(), indent=2, sort_keys=True))
    raise SystemExit(4)
