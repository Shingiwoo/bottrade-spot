#!/usr/bin/env python3
"""Read-only exact Git blob/runtime source inventory of original BS hot paths.

Zero writes, no imports of business modules, no secrets or environment contents.
Classification is provenance evidence, NOT permission to promote source.
"""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

FILES = (
    ('scripts/spot_v4_unified_opportunity_v1.py', 'ORIGINAL_STAGE_OWNER_REVIEW_REQUIRED'),
    ('scripts/spot_v4_canonical_signal_dev_paper_v1.py', 'S8_OPT_IN_WRAPPER_REVIEW_REQUIRED'),
    ('scripts/spot_v4_unified_market_context_v1.py', 'S8_OPTIONAL_FALLBACK_REVIEW_REQUIRED'),
    ('screener_v33/spot_v4/native_htf_structure_v1.py', 'NATIVE_FAST_15M_OPT_IN_REVIEW_REQUIRED'),
    ('screener_v33/spot_v4/fast_strength_first_admission_v1.py', 'ACTIVE_ADMISSION_GUARD'),
    ('screener_v33/spot_v4/fast_admission_lifecycle_v1.py', 'ACTIVE_LIFECYCLE'),
    ('screener_v33/spot_v4/native_watch_active_bs_bridge_v1.py', 'ORIGINAL_NATIVE_BRIDGE'),
    ('scripts/spot_v4_canonical_bs_plan_ready_v1.py', 'CANONICAL_READY_WRITER'),
)


def _git(repo: Path, *args: str) -> str:
    return subprocess.check_output(['git', '-C', str(repo), *args], text=True,
                                   stderr=subprocess.DEVNULL, timeout=15).strip()


def inspect(*, repo: Path, git_ref: str, runtime_app: Path,
            baseline_marker: Path | None = None) -> dict:
    repo = repo.resolve(strict=True)
    runtime_app = runtime_app.resolve(strict=True)
    commit = _git(repo, 'rev-parse', '--verify', git_ref + '^{commit}')
    if not repo.is_dir() or not runtime_app.is_dir():
        raise ValueError('SOURCE_OR_RUNTIME_NOT_A_DIRECTORY')
    records = []
    for rel, sector in FILES:
        local = runtime_app / rel
        expected = _git(repo, 'rev-parse', commit + ':' + rel)
        if local.is_symlink():
            records.append({'path': rel, 'sector': sector, 'status': 'UNTRUSTED_SYMLINK',
                            'runtime_blob': None, 'git_blob': expected})
        elif not local.is_file():
            records.append({'path': rel, 'sector': sector, 'status': 'MISSING_RUNTIME',
                            'runtime_blob': None, 'git_blob': expected})
        else:
            actual = _git(repo, 'hash-object', str(local))
            records.append({'path': rel, 'sector': sector,
                            'status': 'EXACT_PARITY' if actual == expected else 'SOURCE_DRIFT_REVIEW_REQUIRED',
                            'runtime_blob': actual, 'git_blob': expected})
    baseline = None
    if baseline_marker is not None:
        if baseline_marker.is_symlink() or not baseline_marker.is_file():
            raise ValueError('BASELINE_MARKER_UNTRUSTED')
        baseline = baseline_marker.read_text(encoding='utf-8').strip()
        if len(baseline) != 40 or any(c not in '0123456789abcdef' for c in baseline):
            raise ValueError('BASELINE_MARKER_INVALID')
    return {'model': 'SPOT_V4_P0_RUNTIME_GIT_SOURCE_INVENTORY_V1',
            'decision_authority': 'NONE', 'execution_effect': 'NONE',
            'git_ref_commit': commit, 'runtime_baseline_marker': baseline,
            'baseline_matches_git_ref': (baseline == commit) if baseline else None,
            'files': records,
            'counts': {key: sum(x['status'] == key for x in records)
                       for key in ('EXACT_PARITY', 'SOURCE_DRIFT_REVIEW_REQUIRED',
                                   'MISSING_RUNTIME', 'UNTRUSTED_SYMLINK')},
            'source_mutation': False, 'paper_mutation': False, 'ready_mutation': False,
            'live_order_change': False}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-repo', type=Path, required=True)
    parser.add_argument('--git-ref', required=True)
    parser.add_argument('--runtime-app', type=Path, required=True)
    parser.add_argument('--baseline-marker', type=Path)
    parser.add_argument('--require-parity', action='store_true')
    args = parser.parse_args()
    try:
        result = inspect(repo=args.source_repo, git_ref=args.git_ref,
                         runtime_app=args.runtime_app, baseline_marker=args.baseline_marker)
    except (OSError, ValueError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({'status': 'AUDIT_ERROR', 'error_type': type(exc).__name__,
                          'decision_authority': 'NONE', 'execution_effect': 'NONE'}))
        return 3
    print(json.dumps(result, sort_keys=True, separators=(',', ':')))
    if args.require_parity and result['counts']['EXACT_PARITY'] != len(FILES):
        return 2
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
