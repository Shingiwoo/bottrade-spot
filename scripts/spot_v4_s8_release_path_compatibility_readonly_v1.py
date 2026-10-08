#!/usr/bin/env python3
"""S8R-4I static release-path compatibility audit; strictly read-only.

Examines Python source in a specified root without importing or executing it.
The audit cannot prove a release is safe. Always returns exit 4 / NO_DEPLOY.
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
from typing import Any

LEGACY_ROOT = "/home/coin_screener_v4_0_0_rc1_1"
LEGACY_APP = LEGACY_ROOT + "/app"
RELEASE_BASE = "/opt/bottrade-spot/releases"
SCAN_DIRS = ("scripts", "screener_v33")
ENTRYPOINTS = (
    "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
)
# Curated immediate call-chain hypotheses grounded in reviewed source;
# still not proof every listed module runs in a particular timer cycle.
HOTPATH_CANDIDATES = ENTRYPOINTS + (
    "scripts/spot_v4_bs_pure_discovery_refresh_v1.py",
    "scripts/spot_v4_bs_fresh_rotation_refresh_v1.py",
    "scripts/spot_v4_discovery_cycle_rc1.py",
)
ALWAYS_REVIEW = ("subprocess.run", "subprocess.Popen", "os.system",
                 "os.execve", "importlib.import_module", "__import__")
CODE_EXTENSIONS = (".py", ".sh", ".so", ".pth")
MAX_EXAMPLES = 30
MAX_FILES = 2000

def classify_literal(raw: str) -> str | None:
    """Classify literal path evidence conservatively, never as a safe verdict."""
    if LEGACY_APP in raw:
        return "LEGACY_MUTABLE_APP_CODE_LOOKUP"
    if LEGACY_ROOT + "/.venv" in raw:
        return "LEGACY_RUNTIME_PYTHON_LOOKUP"
    if LEGACY_ROOT in raw:
        return "LEGACY_RUNTIME_REFERENCE_REVIEW"
    if "/mnt/spot/ext" in raw:
        return "WRITABLE_STAGING_REFERENCE_REVIEW"
    if "/mnt/bottrade-data" in raw:
        return "EXTERNAL_MARKET_DATA_REFERENCE_REVIEW"
    if raw.startswith(RELEASE_BASE):
        return "CANDIDATE_RELEASE_REFERENCE_NOT_ATTESTED"
    return None

def _classify_ast(tree: ast.AST, rel: str) -> list[dict[str, Any]]:
    hits: list[dict[str, Any]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            tag = classify_literal(node.value)
            if tag:
                hits.append({"file": rel, "line": node.lineno, "kind": tag,
                             "literal_excerpt": node.value[:130]})
        elif isinstance(node, ast.Call):
            try:
                target = ast.unparse(node.func)
            except (TypeError, ValueError):
                target = "UNKNOWN"
            if target in ALWAYS_REVIEW:
                hits.append({"file": rel, "line": node.lineno,
                             "kind": "DYNAMIC_EXECUTION_OR_IMPORT_REVIEW",
                             "call": target})
            if target in ("sys.path.insert", "sys.path.append"):
                hits.append({"file": rel, "line": node.lineno,
                             "kind": "PYTHON_IMPORT_PATH_MUTATION_REVIEW",
                             "call": target})
            if target in ("os.chdir",):
                hits.append({"file": rel, "line": node.lineno,
                             "kind": "PROCESS_WORKDIR_CHANGE_REVIEW",
                             "call": target})
    return hits

def scan(root: Path, *, max_files: int = MAX_FILES) -> dict[str, Any]:
    # NO python module imports from scanned tree; pure syntax parse only.
    root = root.resolve()
    entries = []
    missing = []
    for e in ENTRYPOINTS:
        if not (root / e).is_file():
            missing.append(e)
    file_paths = []
    for sub in SCAN_DIRS:
        path = root / sub
        if not path.is_dir():
            missing.append(sub + "/")
            continue
        file_paths.extend(sorted(path.rglob("*.py")))
    truncated = len(file_paths) > max_files
    if truncated:
        file_paths = file_paths[:max_files]
    counts: Counter[str] = Counter()
    counts["python_files_scanned"] = len(file_paths)
    sha = hashlib.sha256()
    parse_errors: list[str] = []
    hotpath_findings: list[dict[str, Any]] = []
    for path in file_paths:
        rel = str(path.relative_to(root))
        try:
            if not path.resolve().is_relative_to(root):
                parse_errors.append(rel)
                continue
            raw = path.read_bytes()
            if len(raw) > 2_000_000:
                parse_errors.append(rel)
                continue
            body = raw.decode("utf-8")
            tree = ast.parse(body, filename=rel)
        except (OSError, UnicodeError, SyntaxError, ValueError):
            parse_errors.append(rel)
            continue
        sha.update(rel.encode() + b"\x00" + hashlib.sha256(raw).digest())
        for result in _classify_ast(tree, rel):
            counts[result["kind"]] += 1
            if len(entries) < 240:
                entries.append(result)
            if rel in HOTPATH_CANDIDATES and len(hotpath_findings) < 80:
                hotpath_findings.append(result)
    high_risk = {
        "LEGACY_MUTABLE_APP_CODE_LOOKUP",
        "LEGACY_RUNTIME_PYTHON_LOOKUP",
        "PYTHON_IMPORT_PATH_MUTATION_REVIEW",
    }
    blockers = [
        "RELEASE_NOT_BUILT_OR_EXECUTED",
        "ROOT_CODE_ACL_BOUNDARY_UNREMEDIATED",
        "EXACT_MERGED_SHA_CUTOVER_NOT_AUTHORIZED",
    ]
    if any(counts[k] for k in high_risk):
        blockers.append("PROVEN_OR_POTENTIAL_MUTABLE_CODE_FALLBACK")
    if counts["DYNAMIC_EXECUTION_OR_IMPORT_REVIEW"]:
        blockers.append("DYNAMIC_SUBPROCESS_TARGETS_NOT_PROVEN_RELEASE_LOCAL")
    if missing or truncated or parse_errors:
        blockers.append("SOURCE_TREE_SCOPE_INCOMPLETE")
    return {
        "model": "SPOT_V4_S8_RELEASE_PATH_COMPATIBILITY_READONLY_V1",
        "evaluated_at": datetime.now(UTC).isoformat(),
        "root": str(root),
        "entrypoints": list(ENTRYPOINTS),
        "source_digest_sha256": sha.hexdigest(),
        "counts": dict(sorted(counts.items())),
        "examples": entries[:MAX_EXAMPLES],
        "selected_hotpath_candidates": list(HOTPATH_CANDIDATES),
        "hotpath_findings": hotpath_findings,
        "hotpath_evidence_is_not_execution_proof": True,
        "missing_paths": missing[:30],
        "unreadable_or_parse_error": parse_errors[:30],
        "scan_truncated": truncated,
        "blockers": blockers,
        "verdict": "BLOCKED_RELEASE_PATH_COMPATIBILITY_NO_DEPLOY",
        "release_ready": False,
        "deployment_acceptance": "NOT_AUTHORIZED",
        "runtime_mutation": False,
        "network_or_exchange_calls": False,
    }

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    ns = parser.parse_args()
    try:
        report = scan(ns.source_root)
    except Exception as exc:
        report = {
            "verdict": "BLOCKED_RELEASE_PATH_COMPATIBILITY_NO_DEPLOY",
            "deployment_acceptance": "NOT_AUTHORIZED",
            "errors": [type(exc).__name__],
            "runtime_mutation": False,
        }
    print(json.dumps(report, sort_keys=True, indent=2))
    return 4  # Never deploy approval.

if __name__ == "__main__":
    raise SystemExit(main())
