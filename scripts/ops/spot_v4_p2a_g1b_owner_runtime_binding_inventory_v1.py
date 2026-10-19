#!/usr/bin/env python3
"""P2-A G1B original service runtime *binding* evidence: READ ONLY.

Runs no original project modules, timers, scanners, children or Binance requests.
AST/source inspection and python -I -B metadata inspection only. Root-only
receipt contains no environment variable values, credentials or raw network IP.
"""
from __future__ import annotations

import argparse
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
from typing import Any, Mapping

MODEL = "SPOT_V4_P2A_G1B_RUNTIME_BINDING_INVENTORY_V1"
APP = Path("/home/coin_screener_v4_0_0_rc1_1/app")
STAGE = Path("/mnt/spot/research/ops_audit_receipts/root/staging/p2a_g1b_owner_dep_corrected_20261019T0828Z/candidate")
RECEIPT_DIR = Path("/mnt/spot/research/ops_audit_receipts/root")
PYTHON = Path("/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python")
OWNER_ENTRY = {
    "ORIGINAL_UNIFIED_BS": "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "SIGNAL_DEV_PAPER": "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
}
PINNED_ORIGINAL = "bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163"
PINNED_STAGE = "b6ac6689eb5b350b7b3336dc19b71db767569001be86b7c0216fb7a34218e979"
PINNED_OBSERVER = "1a8cc5ab2cbf2be810834cb0b085408204be96f40ca02a6e2609e564f88b492f"
CLIENT = "screener_v33/client.py"
OBSERVER = "screener_v33/spot_v4/p2a_g1b_spot_response_telemetry_v1.py"
ABS_ORIGINAL = b"/home/coin_screener_v4_0_0_rc1_1/app"
SPOT_LITERAL = re.compile(r"^spot_v4_[A-Za-z0-9_]+\.py$")
# Signal Dev intentionally points here, outside the original candidate source
# tree; existence alone does NOT attest its version or execution safety.
EXTERNAL_CHILD = "spot_v4_micro_sonar_observer_v1.py"
EXTERNAL_CHILD_PATH = Path(
    "/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1/scripts/"
    "spot_v4_micro_sonar_observer_v1.py"
)


def digest(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def safe_read(root: Path, rel: str) -> bytes:
    if not root.is_dir() or root.is_symlink():
        raise ValueError("ROOT_NOT_REGULAR")
    p = root / rel
    if not p.is_file() or p.is_symlink() or not p.resolve().is_relative_to(root.resolve()):
        raise ValueError("SOURCE_MISSING_OR_LINK")
    if p.stat().st_size > 2_000_000:
        raise ValueError("SOURCE_TOO_LARGE")
    return p.read_bytes()


def call_name(node: ast.AST) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return call_name(node.value) + "." + node.attr
    return "<unknown>"


def inspect_owner(source: bytes, entry: str, staged_file_names: set[str]) -> dict[str, Any]:
    """Bounded static syntax-only scan; never claims runtime closure."""
    tree = ast.parse(source, filename=entry)
    subprocess_calls: list[dict[str, Any]] = []
    dynamic_imports: list[dict[str, Any]] = []
    path_mutation_lines: list[int] = []
    absolute_root_line_count = 0
    python_targets: set[str] = set()
    python_refs_missing: set[str] = set()
    external_script_references: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            value = node.value
            if value == str(APP):
                absolute_root_line_count += 1
            # String literals are candidates for child file references,
            # NOT confirmation that an actual process is launched.
            if SPOT_LITERAL.fullmatch(value):
                python_targets.add(value)
                if value == EXTERNAL_CHILD:
                    external_script_references.add(value)
                elif "scripts/" + value not in staged_file_names:
                    python_refs_missing.add(value)
        if not isinstance(node, ast.Call):
            continue
        name = call_name(node.func)
        if name in ("subprocess.run", "subprocess.Popen", "subprocess.call",
                    "subprocess.check_call", "subprocess.check_output", "os.system",
                    "os.popen", "os.execv", "os.execve"):
            subprocess_calls.append({
                "line": node.lineno,
                "operation": name,
                "explicit_env_arg": any(x.arg == "env" for x in node.keywords),
                "explicit_cwd_arg": any(x.arg == "cwd" for x in node.keywords),
                "uses_runtime_argv": bool(
                    node.args and any(
                        isinstance(v, ast.Name) and v.id in ("script", "command", "cmd")
                        for v in ast.walk(node.args[0])
                    )
                ),
            })
        if name in ("__import__", "importlib.import_module", "runpy.run_path",
                    "runpy.run_module", "exec", "eval"):
            dynamic_imports.append({"line": node.lineno, "operation": name})
        if name == "sys.path.insert":
            path_mutation_lines.append(node.lineno)
    # Distinct list of file basenames only; no runtime paths or arguments.
    return {
        "entrypoint": entry,
        "static_subprocess_callsite_count": len(subprocess_calls),
        "static_subprocess_callsites": subprocess_calls,
        "explicit_env_callsites": sum(c["explicit_env_arg"] for c in subprocess_calls),
        "implicit_inherited_environment_callsites": sum(
            not c["explicit_env_arg"] for c in subprocess_calls
        ),
        "literal_spot_script_name_count": len(python_targets),
        "literal_spot_script_names": sorted(python_targets)[:110],
        "referenced_spot_script_names_not_in_staged_script_tree": sorted(python_refs_missing),
        "known_external_child_name_references": sorted(external_script_references),
        "runtime_computed_child_argv_callsites": sum(c["uses_runtime_argv"] for c in subprocess_calls),
        "dynamic_module_or_eval_callsites": dynamic_imports[:80],
        "sys_path_insert_lines": sorted(path_mutation_lines),
        "literal_production_app_root_occurrences": absolute_root_line_count,
        "absolute_original_root_embedded": ABS_ORIGINAL in source,
        "coverage": "STATIC_AST_AND_SCRIPT_LITERAL_ONLY_DYNAMIC_CALLS_NOT_EXECUTED",
    }


def venv_identity(python: Path) -> dict[str, Any]:
    if not python.is_file():
        raise ValueError("PINNED_VENV_INTERPRETER_MISSING")
    # No original app imports or request code. Isolated stdlib only.
    code = (
        "import hashlib,importlib.metadata as md,json,sys;"
        "rows=sorted((d.metadata.get('Name','?').lower(),d.version) "
        "for d in md.distributions());"
        "raw=json.dumps(rows,separators=(',',':')).encode();"
        "print(json.dumps({'version':sys.version.split()[0],"
        "'implementation':sys.implementation.name,"
        "'distribution_count':len(rows),"
        "'distribution_name_version_sha256':hashlib.sha256(raw).hexdigest()},"
        "sort_keys=True))"
    )
    r = subprocess.run(
        [str(python), "-I", "-B", "-c", code],
        capture_output=True, text=True, check=False, timeout=12,
        env={"PATH": "/usr/bin:/bin", "PYTHONDONTWRITEBYTECODE": "1"},
    )
    if r.returncode != 0:
        raise ValueError("VENV_ISOLATED_METADATA_QUERY_FAILED")
    try:
        result = json.loads(r.stdout)
    except json.JSONDecodeError as exc:
        raise ValueError("VENV_METADATA_INVALID") from exc
    if result.get("distribution_count", 0) <= 0:
        raise ValueError("VENV_DISTRIBUTION_LIST_EMPTY")
    return result


def evaluate(
    original_client: bytes,
    candidate_client: bytes,
    observer: bytes,
    owner_source: Mapping[str, bytes],
    staged_names: set[str],
    venv: Mapping[str, Any],
) -> dict[str, Any]:
    reasons: list[str] = []
    if digest(original_client) != PINNED_ORIGINAL:
        reasons.append("ORIGINAL_SOURCE_HASH_DRIFT")
    if digest(candidate_client) != PINNED_STAGE:
        reasons.append("STAGE_CLIENT_HASH_DRIFT")
    if digest(observer) != PINNED_OBSERVER:
        reasons.append("STAGE_OBSERVER_HASH_DRIFT")
    owners = {}
    for owner, entry in OWNER_ENTRY.items():
        try:
            result = inspect_owner(owner_source[owner], entry, staged_names)
        except (SyntaxError, KeyError, ValueError) as exc:
            reasons.append(owner + "_AST_UNAVAILABLE_" + type(exc).__name__)
            continue
        owners[owner] = result
        if result["referenced_spot_script_names_not_in_staged_script_tree"]:
            reasons.append(owner + "_MISSING_STATIC_SCRIPT_LITERAL")
        if result["absolute_original_root_embedded"]:
            reasons.append(owner + "_ABSOLUTE_ORIGINAL_ROOT_BINDING")
        if result["known_external_child_name_references"]:
            reasons.append(owner + "_OUT_OF_TREE_EXTERNAL_CHILD_BOUNDARY")
        if result["implicit_inherited_environment_callsites"]:
            reasons.append(owner + "_IMPLICIT_CHILD_ENV_INHERITANCE")
        if result["dynamic_module_or_eval_callsites"]:
            reasons.append(owner + "_DYNAMIC_IMPORT_OR_EXEC_UNKNOWN")
    if set(owners) != set(OWNER_ENTRY):
        reasons.append("OWNER_COVERAGE_INCOMPLETE")
    if not isinstance(venv.get("distribution_count"), int) or venv["distribution_count"] <= 0:
        reasons.append("VENV_IDENTITY_UNVERIFIED")
    external = EXTERNAL_CHILD_PATH.is_file() and not EXTERNAL_CHILD_PATH.is_symlink()
    if not external:
        reasons.append("EXTERNAL_MICRO_SONAR_RUNNER_MISSING")
    # Fundamental unfinished checks cannot be treated as PASS:
    reasons.extend([
        "ORIGINAL_OWNER_CHILD_PROVENANCE_NOT_RUNTIME_VERIFIED",
        "EXTERNAL_SUBPROCESS_AND_NONPYTHON_DATA_UNVERIFIED",
        "SITE_PACKAGES_FREEZE_HASH_NOT_REPRODUCIBLE_SOURCE_LOCK",
        "PRODUCTION_RESTART_AND_ROLLBACK_UNPROVEN",
        "SHARED_IP_RATE_WEIGHT_NOT_PER_OWNER_ATTRIBUTED",
    ])
    return {
        "model": MODEL,
        "observed_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "source_client_sha256": digest(original_client),
        "stage_client_sha256": digest(candidate_client),
        "observer_sha256": digest(observer),
        "runtime_venv_identity": dict(venv),
        "external_child_binding": {
            "component": "MICRO_SONAR_SEPARATE_RUNTIME",
            "runner_file_present_and_not_symlink": external,
            "version_proven_by_this_audit": False,
            "execution_validated_by_this_audit": False,
        },
        "owner_source_binding": owners,
        "blockers": sorted(set(reasons)),
        "status": "HOLD_ONE_OWNER_CUTOVER_AND_RATE_BUDGET",
        "can_enable_observer": False,
        "actual_subprocess_executed": False,
        "production_rollback_executed": False,
        "production_code_or_unit_modified": False,
        "ip_added": False, "binance_requests_added": 0,
        "four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "coverage": "ORIGINAL_RUNTIME_AST_AND_ISOLATED_VENV_METADATA_ONLY",
    }


def run() -> dict[str, Any]:
    original = safe_read(APP, CLIENT)
    staged = safe_read(STAGE, CLIENT)
    observer = safe_read(STAGE, OBSERVER)
    names = set()
    for folder in ("screener_v33", "scripts"):
        for f in (STAGE / folder).rglob("*.py"):
            if f.is_symlink():
                raise ValueError("STAGING_SYMLINK_FORBIDDEN")
            names.add(f.relative_to(STAGE).as_posix())
    sources = {o: safe_read(APP, e) for o, e in OWNER_ENTRY.items()}
    return evaluate(original, staged, observer, sources, names, venv_identity(PYTHON))


def save_receipt(report: dict[str, Any], filename: str) -> Path:
    # Only create an immutable-by-convention protected receipt, no overwrite.
    if not re.fullmatch(r"p2a_g1b_binding_20[0-9]{6}T[0-9]{6}Z\.json", filename):
        raise ValueError("UNTRUSTED_RECEIPT_BASENAME")
    if RECEIPT_DIR.is_symlink() or not RECEIPT_DIR.is_dir() or RECEIPT_DIR.stat().st_mode & 0o027:
        raise ValueError("ROOT_RECEIPT_DIRECTORY_UNTRUSTED")
    target = RECEIPT_DIR / filename
    fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as file:
        json.dump(report, file, sort_keys=True, indent=2)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())
    return target


def main() -> int:
    parser = argparse.ArgumentParser(description="read-only G1B one-owner binding audit")
    parser.add_argument("--receipt-name", required=True)
    args = parser.parse_args()
    try:
        result = run()
        p = save_receipt(result, args.receipt_name)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"status": "HOLD_AUDIT_FAILED", "reason": type(exc).__name__,
                          "can_enable_observer": False, "binance_requests_added": 0}))
        return 2
    print(json.dumps({
        "status": result["status"],
        "blockers": result["blockers"],
        "owners": {
            k: {
                "calls": v["static_subprocess_callsite_count"],
                "unresolved": len(v["referenced_spot_script_names_not_in_staged_script_tree"]),
                "implicit_env": v["implicit_inherited_environment_callsites"],
                "absolute_root": v["absolute_original_root_embedded"],
            } for k, v in result["owner_source_binding"].items()
        },
        "venv": result["runtime_venv_identity"],
        "receipt": str(p), "sha256": digest(p.read_bytes()),
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
