#!/usr/bin/env python3
"""Read-only original-owner dependency staging and rollback *simulation*.

STAGING ONLY. Does not install any source into the original app, start any
service, change env/systemd, request Binance data, or authorize a canary.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
from typing import Any

MODEL = "SPOT_V4_P2A_G1B_FULL_ORIGINAL_PYTHON_SOURCE_DEPENDENCY_AUDIT_V1"
ROOT = Path("/mnt/spot/research/ops_audit_receipts/root/staging")
SOURCE_ROOT = Path("/home/coin_screener_v4_0_0_rc1_1/app")
PINNED_SOURCE = "bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163"
PINNED_OVERLAY = "b6ac6689eb5b350b7b3336dc19b71db767569001be86b7c0216fb7a34218e979"
PINNED_OBSERVER = "1a8cc5ab2cbf2be810834cb0b085408204be96f40ca02a6e2609e564f88b492f"
OBSERVER = "screener_v33/spot_v4/p2a_g1b_spot_response_telemetry_v1.py"
CLIENT = "screener_v33/client.py"
ENTRY_UNIFIED = "scripts/spot_v4_strategy_matrix_shadow_v1.py"
ENTRY_SIGNAL = "scripts/spot_v4_canonical_signal_dev_paper_v1.py"
PRIVATE_ONLY = ("screener_v33", "scripts")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def staged_path_check(dest: Path, root: Path = ROOT) -> None:
    if root.is_symlink() or not root.is_dir() or root.stat().st_mode & 0o022:
        raise ValueError("STAGING_PARENT_UNTRUSTED")
    if dest.is_symlink() or dest.exists():
        raise ValueError("STAGE_EXISTS")
    if dest.parent.resolve() != root.resolve() or not dest.name.startswith("p2a_g1b_owner_dep_"):
        raise ValueError("STAGING_OUTSIDE_FIXED_ROOT")


def safe_read(root: Path, rel: str) -> bytes:
    f = root / rel
    if f.is_symlink() or not f.is_file() or not f.resolve().is_relative_to(root.resolve()):
        raise ValueError("SOURCE_SYMLINK_OR_MISSING")
    if f.stat().st_size > 2_000_000:
        raise ValueError("SOURCE_OVERSIZE")
    return f.read_bytes()


def source_tree(root: Path) -> dict[str, bytes]:
    result: dict[str, bytes] = {}
    for section in PRIVATE_ONLY:
        folder = root / section
        if folder.is_symlink() or not folder.is_dir():
            raise ValueError("PACKAGE_ROOT_NOT_REGULAR")
        for p in sorted(folder.rglob("*.py")):
            rel = p.relative_to(root).as_posix()
            result[rel] = safe_read(root, rel)
    if not result or CLIENT not in result or ENTRY_UNIFIED not in result or ENTRY_SIGNAL not in result:
        raise ValueError("CANONICAL_ENTRYPOINTS_MISSING")
    return result


def local_deps(source: dict[str, bytes], entry: str) -> dict[str, Any]:
    """Static local imports only; runtime imports/dynamic loading are UNKNOWN."""
    queue = [entry]
    visited: set[str] = set()
    unresolved: set[str] = set()
    errors: set[str] = set()
    all_local_paths = set(source)
    while queue:
        path = queue.pop()
        if path in visited:
            continue
        visited.add(path)
        try:
            module = ast.parse(source[path], filename=path)
        except (SyntaxError, UnicodeDecodeError):
            errors.add(path)
            continue
        module_name = path[:-3].replace("/", ".")
        is_package = path.endswith("/__init__.py")
        if is_package:
            module_name = module_name.removesuffix(".__init__")
        parent = module_name if is_package else module_name.rpartition(".")[0]
        for node in ast.walk(module):
            modules: list[str] = []
            if isinstance(node, ast.Import):
                modules = [n.name for n in node.names]
            elif isinstance(node, ast.ImportFrom):
                if node.level:
                    components = parent.split(".")
                    if node.level > len(components):
                        errors.add("BAD_RELATIVE_IMPORT:" + path)
                        continue
                    prefix = ".".join(components[:len(components) - node.level + 1])
                    modules = [prefix + ("." + node.module if node.module else "")]
                else:
                    modules = [node.module or ""]
                if node.module is None:
                    modules.extend(prefix + "." + n.name for n in node.names)
            for name in modules:
                if not name.startswith(("screener_v33", "scripts")):
                    continue
                parts = name.split(".")
                candidates = [name.replace(".", "/") + ".py",
                              name.replace(".", "/") + "/__init__.py"]
                if not any(c in all_local_paths for c in candidates):
                    # Some from x import y are attributes, not modules;
                    # flag only unresolvable path, not speculative imported attr.
                    unresolved.add(name)
                    continue
                queue.extend(c for c in candidates if c in all_local_paths)
                # Include package __init__ files; import may execute these.
                for i in range(1, len(parts)):
                    init = "/".join(parts[:i]) + "/__init__.py"
                    if init in all_local_paths:
                        queue.append(init)
    return {
        "entrypoint": entry,
        "visited_static_local_source_files": len(visited),
        "unresolved_local_module_names": sorted(unresolved)[:40],
        "parse_errors": sorted(errors)[:20],
        "coverage": "AST_STATIC_IMPORT_ONLY_NO_RUNTIME_IMPORT_PROOF",
    }


def exercise_atomic_pointer_rollback(stage: Path) -> dict[str, Any]:
    """Demonstrate only POSIX rename atomicity under protected staging."""
    sim = stage / "rollback_simulation"
    sim.mkdir(mode=0o700)
    for name in ("revision_A", "revision_B"):
        (sim / name).mkdir(mode=0o700)
    active = sim / "selected"
    active.symlink_to("revision_A", target_is_directory=True)
    step = sim / "next"
    step.symlink_to("revision_B", target_is_directory=True)
    os.replace(step, active)
    forward = active.readlink().as_posix()
    rollback = sim / "rollback"
    rollback.symlink_to("revision_A", target_is_directory=True)
    os.replace(rollback, active)
    final = active.readlink().as_posix()
    if forward != "revision_B" or final != "revision_A":
        raise ValueError("SIMULATED_ATOMIC_ROLLBACK_FAILED")
    return {
        "scope": "STAGING_ONLY_FAKE_POINTER",
        "forward": forward, "rolled_back_to": final,
        "actual_systemd_or_app_pointer_changed": False,
        "production_cutover_approved": False,
    }


def audit(app: Path, source_stage: Path, dest: Path) -> dict[str, Any]:
    if app.resolve() != SOURCE_ROOT or app.is_symlink():
        raise ValueError("ORIGINAL_APP_ROOT_MISMATCH")
    if source_stage.name != "p2a_g1b_orig_overlay_20261019T0805Z":
        raise ValueError("WRONG_PREVIOUS_PINNED_STAGE")
    if source_stage.parent.resolve() != ROOT.resolve() or source_stage.is_symlink():
        raise ValueError("PREVIOUS_STAGE_NOT_PINNED")
    source = source_tree(app)
    if sha(source[CLIENT]) != PINNED_SOURCE:
        raise ValueError("ORIGINAL_SOURCE_HASH_DRIFT")
    patched = safe_read(source_stage, CLIENT)
    observer = safe_read(source_stage, OBSERVER)
    if sha(patched) != PINNED_OVERLAY or sha(observer) != PINNED_OBSERVER:
        raise ValueError("OVERLAY_SOURCE_HASH_DRIFT")
    # Bytes from prior protected stage must restore exact original source.
    # Importing the Git S8 broker would violate the permitted source delta.
    hook = patched.index(b"        # G1B opt-in final response metadata;")
    end = patched.index(b"        if response.status_code in (418, 429):", hook)
    if patched[:hook] + patched[end:] != source[CLIENT]:
        raise ValueError("UNRELATED_SOURCE_CHANGE_IN_OVERLAY")
    if b"SPOT_V4_S8_TRUSTED_CODE_ROOT" in patched:
        raise ValueError("S8_NEW_SOURCE_IMPORT_DENIED")
    staged_source = dict(source)
    staged_source[CLIENT] = patched
    staged_source[OBSERVER] = observer
    staged_file_count = len(staged_source)
    stats = {
        "original_source_file_count": len(source),
        "candidate_source_file_count": staged_file_count,
        "source_changed_files": sorted(
            k for k in set(staged_source) & set(source) if staged_source[k] != source[k]
        ),
        "source_new_files": sorted(set(staged_source) - set(source)),
        "unified_bs_static_imports": local_deps(staged_source, ENTRY_UNIFIED),
        "signal_dev_static_imports": local_deps(staged_source, ENTRY_SIGNAL),
        "signal_dev_hardcodes_active_app_path": (
            b'/home/coin_screener_v4_0_0_rc1_1/app' in source[ENTRY_SIGNAL]
        ),
        "dynamic_imports_and_subprocess_env_fully_verified": False,
        "non_python_data_runtime_dependencies_verified": False,
        "site_packages_immutable_version_verified": False,
    }
    if stats["source_changed_files"] != [CLIENT] or stats["source_new_files"] != [OBSERVER]:
        raise ValueError("SOURCE_DELTA_NOT_RESTRICTED")
    staged_path_check(dest)
    dest.mkdir(mode=0o700)
    staged_root = dest / "candidate"
    staged_root.mkdir(mode=0o700)
    for relative, content in sorted(staged_source.items()):
        p = staged_root / relative
        p.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "wb") as out:
            out.write(content)
    for relative, content in staged_source.items():
        if sha(safe_read(staged_root, relative)) != sha(content):
            raise ValueError("SOURCES_NOT_EXACTLY_STAGED")
    # The synthetic pointer swap does not touch the original app or services.
    sim = exercise_atomic_pointer_rollback(dest)
    manifest = {
        "model": MODEL,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "pinned_original_client_sha256": PINNED_SOURCE,
        "staged_client_sha256": PINNED_OVERLAY,
        "staged_observer_sha256": PINNED_OBSERVER,
        "source_inventory": stats,
        "rollback_simulation": sim,
        "source_only_stage": True,
        "live_app_modified": False,
        "runtime_service_switched": False,
        "new_binance_requests": 0,
        "new_ip": False,
        "can_enable_observer_now": False,
        "g1b_shared_ip_budget_approved": False,
        "four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "gate": "HOLD_SIGNAL_DEV_ABSOLUTE_ROOT_AND_FULL_RUNTIME_DEPENDENCY_PROOF",
    }
    p = dest / "manifest.json"
    fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w") as out:
        json.dump(manifest, out, sort_keys=True, indent=2)
        out.write("\n")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description="read-only app source inventory and synthetic rollback")
    parser.add_argument("--app", type=Path, required=True)
    parser.add_argument("--previous-stage", type=Path, required=True)
    parser.add_argument("--stage", type=Path, required=True)
    args = parser.parse_args()
    try:
        result = audit(args.app, args.previous_stage, args.stage)
    except (OSError, ValueError, SyntaxError) as exc:
        print(json.dumps({"model": MODEL, "status": "HOLD_AUDIT_INVALID",
                          "reason_class": type(exc).__name__,
                          "can_enable_observer_now": False,
                          "four_coin_pilot_authorized": False,
                          "new_binance_requests": 0}, sort_keys=True))
        return 2
    print(json.dumps(result, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
