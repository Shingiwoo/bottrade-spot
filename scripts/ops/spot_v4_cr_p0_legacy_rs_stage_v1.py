#!/usr/bin/env python3
"""Stage a strictly bounded RS-only compatibility repair for the existing CR sidecar.

Source of RS causality is the existing canonical Git implementation.
This tool does NOT edit original /app, /research, PAPER, READY or systemd.
The output is an untrusted QA copy: never execute it as root.
"""
from __future__ import annotations

import argparse
import ast
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
from typing import Any

EXPECTED_SHA = {
    "scripts/spot_v4_capital_rotation_shadow_v1.py":
        "5733295ce2f5ce9e7fe4c6222385c9ba0e167cb6858199e7de63da6be1a2a61f",
    "screener_v33/spot_v4/capital_rotation_live_context_v1.py":
        "c548a459503b55b62a8078c511ad0a21cb64b2e6fc90179ad0dcdf9096341653",
}
RUNNER = "scripts/spot_v4_capital_rotation_shadow_v1.py"
LIVE = "screener_v33/spot_v4/capital_rotation_live_context_v1.py"
AUTHORITY = "NONE"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _replace_once(source: str, before: str, after: str) -> str:
    count = source.count(before)
    if count != 1:
        raise ValueError(f"EXPECTED_EXACTLY_ONE_MATCH:{count}:{before[:95]!r}")
    return source.replace(before, after, 1)


def _extract(source: str, name: str, kind: type) -> str:
    tree = ast.parse(source)
    matches = [
        n for n in tree.body if isinstance(n, kind)
        and ((isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name)
             or (isinstance(n, ast.Assign) and any(
                 isinstance(t, ast.Name) and t.id == name for t in n.targets
             )))
    ]
    if len(matches) != 1:
        raise ValueError(f"CANONICAL_FRAGMENT_AMBIGUOUS:{name}")
    result = ast.get_source_segment(source, matches[0])
    if not result:
        raise ValueError(f"CANONICAL_FRAGMENT_MISSING:{name}")
    return result


def _owner_fingerprint(before: str, after: str, *, allowed: set[str]) -> None:
    def blocks(source: str) -> dict[str, str]:
        tree = ast.parse(source)
        return {
            node.name: ast.dump(node, include_attributes=False)
            for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
    old, new = blocks(before), blocks(after)
    for name, digest in old.items():
        if name not in allowed and new.get(name) != digest:
            raise ValueError(f"UNDECLARED_ORIGINAL_FUNCTION_CHANGED:{name}")
    if not set(old).issubset(new):
        raise ValueError("ORIGINAL_FUNCTION_REMOVED")


def patch_live(original: str, canonical: str) -> str:
    if 'SCHEMA_VERSION = "1.0.0"' not in original:
        raise ValueError("ORIGINAL_LIVE_VERSION_CHANGED")
    constants = "\n".join(_extract(canonical, n, ast.Assign) for n in (
        "RS_SOURCE_MAX_AGE_SECONDS", "RS_SEMANTICS",
    ))
    raw = _replace_once(
        original, 'SCHEMA_VERSION = "1.0.0"',
        'SCHEMA_VERSION = "1.1.0"\n' + constants,
    )
    functions = "\n\n\n".join(_extract(canonical, n, ast.FunctionDef) for n in (
        "_rs_source_row", "_index_rs_sources",
    ))
    raw = _replace_once(
        raw, "def _price_persistence_raw(",
        functions + "\n\n\ndef _price_persistence_raw(",
    )
    raw = _replace_once(
        raw,
        "    major_mover: Mapping[str, Any],\n    evaluated_at: datetime | None = None,",
        "    major_mover: Mapping[str, Any],\n"
        "    unified_market_context: Mapping[str, Any] | None = None,\n"
        "    evaluated_at: datetime | None = None,",
    )
    raw = _replace_once(
        raw,
        "    precursor_idx = _index(major_mover)\n    symbols = sorted(",
        "    precursor_idx = _index(major_mover)\n"
        "    rs_idx = _index_rs_sources(unified_market_context or {}, now=now)\n"
        "    symbols = sorted(",
    )
    raw = _replace_once(
        raw, "        live_rs_raw[symbol] = _live_rs_raw(sonar)",
        "        rs = rs_idx.get(symbol) or {}\n"
        '        live_rs_raw[symbol] = rs.get("value") if rs.get("status") == "AVAILABLE" else None',
    )
    raw = _replace_once(
        raw, '            "live_rs_score": live_rs_score.get(symbol),',
        '            "live_rs_score": live_rs_score.get(symbol),\n'
        '            "rs_1h_vs_btc_pct": (rs_idx.get(symbol) or {}).get("value"),\n'
        '            "rs_source_status": (rs_idx.get(symbol) or {}).get("status", "MISSING"),',
    )
    raw = _replace_once(
        raw, '                "major_mover_model": major_mover.get("model"),',
        '                "major_mover_model": major_mover.get("model"),\n'
        '                "rs_source_model": (rs_idx.get(symbol) or {}).get("source_model"),\n'
        '                "rs_market_data_as_of": (rs_idx.get(symbol) or {}).get("market_data_as_of"),\n'
        '                "rs_coin_closed_bar_cutoff_at": (rs_idx.get(symbol) or {}).get("coin_closed_bar_cutoff_at"),\n'
        '                "rs_btc_closed_bar_cutoff_at": (rs_idx.get(symbol) or {}).get("btc_closed_bar_cutoff_at"),',
    )
    raw = _replace_once(
        raw, '            "major_mover": major_mover.get("model"),',
        '            "major_mover": major_mover.get("model"),\n'
        '            "unified_market_context": (unified_market_context or {}).get("model"),',
    )
    raw = _replace_once(
        raw, '        "symbol_count": len(rows),',
        '        "symbol_count": len(rows),\n'
        '        "rs_source_counts": {\n'
        '            status: sum(1 for row in rows.values() if row["rs_source_status"] == status)\n'
        '            for status in sorted({row["rs_source_status"] for row in rows.values()})\n'
        '        },',
    )
    _owner_fingerprint(original, raw, allowed={"build_live_context"})
    compile(raw, LIVE, "exec")
    return raw


def patch_runner(original: str) -> str:
    raw = _replace_once(
        original,
        '        "major_mover": (\n            runtime_root',
        '        "unified_market_context": (\n'
        '            runtime_root / "research" / "spot_v4_unified_market_context_v1" / "latest.json"\n'
        '        ),\n'
        '        "major_mover": (\n            runtime_root',
    )
    raw = _replace_once(
        raw,
        '    micro = load_json(paths["micro_sonar"], required=True)\n'
        '    major = load_json(paths["major_mover"], required=True)',
        '    micro = load_json(paths["micro_sonar"], required=True)\n'
        '    market_context = load_json(paths["unified_market_context"])\n'
        '    major = load_json(paths["major_mover"], required=True)',
    )
    raw = _replace_once(
        raw,
        '        major_mover=major,\n        evaluated_at=evaluated_at,',
        '        major_mover=major,\n'
        '        unified_market_context=market_context,\n'
        '        evaluated_at=evaluated_at,',
    )
    _owner_fingerprint(original, raw, allowed={"main"})
    compile(raw, RUNNER, "exec")
    return raw


def deployment_root_trust_gate(original_app: Path) -> dict[str, Any]:
    """Conservative original root import-path audit; NEVER modify permissions.

    The old gate checked only four parents. A root-owned parent is still
    unsafe if a less-privileged user may edit an existing imported .py or
    bytecode file. Audit the original PAPER script and shared package trees,
    not merely the two intended Capital Rotation targets.

    FAIL CLOSED: this is a non-root, effective-current-user gate, not a proof
    that other Unix accounts/groups or dynamically imported code are safe.
    """
    import os
    import stat

    if os.geteuid() == 0:
        return {
            "status": "UNKNOWN_MUST_RUN_AS_NONROOT",
            "deploy_allowed": False,
            "reason": "EFFECTIVE_ROOT_CANNOT_ATTEST_NONROOT_WRITABILITY",
        }
    root = original_app.resolve()
    parents = [root, root / "scripts", root / "screener_v33",
               root / "screener_v33" / "spot_v4"]
    ancestors = list(root.parents)
    relevant_dirs = []
    relevant_files = []
    for name in ("scripts", "screener_v33"):
        base = root / name
        if not base.is_dir():
            return {
                "status": "HOLD_SOURCE_TREE_MISSING",
                "deploy_allowed": False,
                "reason": str(base),
            }
        relevant_dirs.append(base)
        for entry in base.rglob("*"):
            if entry.is_symlink():
                return {
                    "status": "HOLD_SOURCE_SYMLINK_REVIEW",
                    "deploy_allowed": False,
                    "reason": str(entry),
                }
            if entry.is_dir():
                relevant_dirs.append(entry)
            elif entry.suffix in (".py", ".pyc", ".so"):
                relevant_files.append(entry)
    paths = sorted({*ancestors, *parents, *relevant_dirs}, key=str)
    writable_dirs = [str(p) for p in paths if os.access(p, os.W_OK)]
    writable_sources = [str(p) for p in relevant_files if os.access(p, os.W_OK)]
    nonroot_owned_sources = [
        str(p) for p in relevant_files if p.stat().st_uid != 0
    ]
    group_or_world_writable = [
        str(p) for p in relevant_files
        if stat.S_IMODE(p.stat().st_mode) & 0o022
    ]
    # Root source trust is not established by removing just the named
    # sentinelx ACL: other nonroot identities can still edit group-writable
    # files or files they own.
    status = (
        "HOLD_UNTRUSTED_ROOT_SOURCE"
        if any((writable_dirs, writable_sources, nonroot_owned_sources,
                group_or_world_writable))
        else "REVIEW_OTHER_ACLS_AND_DYNAMIC_IMPORTS"
    )
    return {
        "status": status,
        "deploy_allowed": False,
        "checked_uid": os.geteuid(),
        "checked_python_binary": __import__("sys").executable,
        "nonroot_writable_code_parents": [str(p) for p in parents if str(p) in writable_dirs],
        "writable_source_directory_count": len(writable_dirs),
        "writable_source_directory_examples": writable_dirs[:12],
        "python_or_bytecode_file_count": len(relevant_files),
        "direct_writable_source_count": len(writable_sources),
        "direct_writable_source_examples": writable_sources[:12],
        "nonroot_owned_source_count": len(nonroot_owned_sources),
        "nonroot_owned_source_examples": nonroot_owned_sources[:12],
        "group_or_world_writable_source_count": len(group_or_world_writable),
        "group_or_world_writable_source_examples": group_or_world_writable[:12],
        "reason": (
            "DIRECT_CODE_OR_PARENT_WRITABLE_BY_UNPRIVILEGED_USER"
            if status == "HOLD_UNTRUSTED_ROOT_SOURCE"
            else "INCOMPLETE_CROSS_IDENTITY_SOURCE_TRUST_PROOF"
        ),
    }


def stage(*, original_app: Path, git_root: Path, destination: Path) -> dict[str, Any]:
    original_app = original_app.resolve()
    git_root = git_root.resolve()
    destination = destination.resolve()
    if destination.exists() and any(destination.iterdir()):
        raise ValueError("DESTINATION_MUST_BE_EMPTY")
    if destination == original_app or original_app in destination.parents:
        raise ValueError("PRODUCTION_DESTINATION_FORBIDDEN")
    source: dict[str, str] = {}
    for relative, expected in EXPECTED_SHA.items():
        raw = (original_app / relative).read_bytes()
        digest = _sha(raw)
        if digest != expected:
            raise ValueError(f"ACTIVE_SHA_CHANGED:{relative}:{digest}")
        source[relative] = raw.decode("utf-8")
    canonical = (git_root / LIVE).read_text(encoding="utf-8")
    edited = {
        LIVE: patch_live(source[LIVE], canonical),
        RUNNER: patch_runner(source[RUNNER]),
    }
    files = sorted((original_app / "screener_v33/spot_v4").glob("capital_rotation_*.py"))
    if len(files) < 6:
        raise ValueError("ORIGINAL_DEPENDENCY_CLOSURE_INCOMPLETE")

    # Two isolated directories: baseline copy, RS-only candidate.
    for lane in ("baseline", "candidate"):
        root = destination / lane
        pkg = root / "screener_v33/spot_v4"
        pkg.mkdir(parents=True)
        (pkg.parent / "__init__.py").write_text("", encoding="utf-8")
        (pkg / "__init__.py").write_text("", encoding="utf-8")
        for f in files:
            relative = Path("screener_v33/spot_v4") / f.name
            target = root / relative
            target.write_bytes(
                edited[str(relative)].encode("utf-8")
                if lane == "candidate" and str(relative) in edited
                else f.read_bytes()
            )
        f = root / RUNNER
        f.parent.mkdir(parents=True)
        f.write_text(
            edited[RUNNER] if lane == "candidate" else source[RUNNER],
            encoding="utf-8",
        )
    git_sha = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=git_root, text=True,
    ).strip()
    manifest = {
        "model": "SPOT_V4_CAPITAL_ROTATION_P0_SCOPED_RS_GRAFT",
        "mode": "ISOLATED_QA_ONLY",
        "authority": "NONE",
        "base_git_sha": git_sha,
        "active_original_sha256": EXPECTED_SHA,
        "canonical_rs_function_source_sha256": _sha(canonical.encode("utf-8")),
        "candidate_sha256": {
            relative: _sha(body.encode("utf-8"))
            for relative, body in edited.items()
        },
        "original_functions_unchanged_except": {
            LIVE: ["build_live_context"],
            RUNNER: ["main"],
        },
        "out_dir": str(destination),
        "production_mutated": False,
        "root_code_trust": deployment_root_trust_gate(original_app),
        "next_gate": "ROOT_SOURCE_TRUST_AND_CYCLE_ISOLATION_BEFORE_DEPLOY",
    }
    (destination / "manifest.json").write_text(
        json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8",
    )
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original-app", type=Path, required=True)
    parser.add_argument("--git-root", type=Path, default=Path(__file__).resolve().parents[2])
    parser.add_argument("--destination", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(stage(
        original_app=args.original_app,
        git_root=args.git_root,
        destination=args.destination,
    ), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
