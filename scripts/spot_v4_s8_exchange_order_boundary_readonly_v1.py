#!/usr/bin/env python3
"""Read-only source traversal of selected S8 Spot service entrypoints.

This is an evidence inventory, NOT a proof that placing Binance LIVE orders
is impossible. Static AST cannot resolve dynamic imports, third-party calls,
computed requests, subprocess runtime behavior, runtime monkeypatching, or
secrets/permissions. Never changes state and ALWAYS blocks cutover (exit 4).
"""
from __future__ import annotations

import argparse
import ast
from collections import Counter, deque
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path
import re
from typing import Any

ENTRYPOINTS = (
    "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
)
# Match order submission or cancellation routes, not ordinary signed/read-only
# account endpoints; treat all matches as reasons for further manual review.
ORDER_ENDPOINT = re.compile(
    r"/(?:api/v3/(?:order(?:/test)?|orderList|openOrders)"
    r"|fapi/v1/(?:order|batchOrders)|dapi/v1/order"
    r"|sapi/v1/margin/order)(?:$|[/?])", re.I
)
CALL_KINDS = {
    "subprocess.run", "subprocess.Popen", "os.system", "os.popen",
    "os.execv", "os.execve", "requests.post", "requests.put",
    "requests.delete", "requests.request", "httpx.post", "httpx.request",
    "importlib.import_module", "__import__", "eval", "exec",
}
SHELL_LITERAL = re.compile(r"\b(?:scripts/)?([a-zA-Z0-9_\-]+\.py)\b")
RUNNER_LITERAL = re.compile(r"^[A-Za-z0-9_-]+\.(?:py|sh)$")
EXTERNAL_TRADE_API_METHOD = re.compile(
    r"(?:^|\.)(?:create_order|new_order|place_order|order_market_\w+"
    r"|order_limit_\w+|futures_create_order|margin_order|"
    r"create_test_order|cancel_order)$", re.I
)
MAX_FILES = 450


def _local_imports(tree: ast.AST, root: Path) -> set[str]:
    refs: set[str] = set()
    for node in ast.walk(tree):
        names = []
        if isinstance(node, ast.ImportFrom) and node.module:
            names = [node.module]
        elif isinstance(node, ast.Import):
            names = [n.name for n in node.names]
        for name in names:
            if not name.startswith("screener_v33"):
                continue
            rel = name.replace(".", "/") + ".py"
            if (root / rel).is_file():
                refs.add(rel)
    return refs


def inspect(root: Path, *, max_files: int = MAX_FILES) -> dict[str, Any]:
    root = root.resolve()
    queue = deque((p, 0) for p in ENTRYPOINTS)
    visited: dict[str, int] = {}
    errors: list[dict[str, str]] = []
    edges: list[dict[str, str]] = []
    dynamic_calls: list[dict[str, Any]] = []
    trade_endpoint_literals: list[dict[str, Any]] = []
    explicit_trade_calls: list[dict[str, Any]] = []
    telegram_http_calls = 0
    sha = hashlib.sha256()
    truncated = False
    while queue:
        rel, depth = queue.popleft()
        if rel in visited:
            continue
        if len(visited) >= max_files:
            truncated = True
            break
        path = root / rel
        try:
            if not path.resolve().is_relative_to(root):
                errors.append({"file": rel, "reason": "PATH_OUTSIDE_ROOT"})
                continue
            raw = path.read_bytes()
            if len(raw) > 2_000_000:
                errors.append({"file": rel, "reason": "FILE_TOO_LARGE"})
                continue
            source = raw.decode("utf-8")
        except (OSError, UnicodeError):
            errors.append({"file": rel, "reason": "FILE_MISSING_OR_UNREADABLE"})
            continue
        visited[rel] = depth
        sha.update(rel.encode("utf-8") + b"\x00")
        sha.update(hashlib.sha256(raw).digest())
        candidates: set[str] = set()
        if rel.endswith(".sh"):
            # Shell is not fully analyzable as Python, even if literals resolve.
            errors.append({"file": rel, "reason": "SHELL_RUNTIME_UNRESOLVED"})
            for name in SHELL_LITERAL.findall(source):
                child = "scripts/" + name
                if (root / child).is_file():
                    candidates.add(child)
            for match in ORDER_ENDPOINT.finditer(source):
                trade_endpoint_literals.append({"file": rel, "line": source.count("\n", 0, match.start()) + 1})
        else:
            try:
                tree = ast.parse(source, filename=rel)
            except (SyntaxError, ValueError):
                errors.append({"file": rel, "reason": "PYTHON_AST_UNPARSABLE"})
                continue
            candidates.update(_local_imports(tree, root))
            for node in ast.walk(tree):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    value = node.value
                    if RUNNER_LITERAL.fullmatch(value):
                        child = "scripts/" + value
                        if (root / child).is_file():
                            candidates.add(child)
                    if ORDER_ENDPOINT.search(value):
                        trade_endpoint_literals.append({"file": rel, "line": node.lineno})
                if not isinstance(node, ast.Call):
                    continue
                try:
                    method = ast.unparse(node.func)
                except (TypeError, ValueError):
                    method = "UNRESOLVED_CALL"
                if EXTERNAL_TRADE_API_METHOD.search(method):
                    explicit_trade_calls.append({
                        "file": rel, "line": node.lineno, "method": method[:100],
                    })
                if method in CALL_KINDS:
                    is_telegram = (
                        method == "requests.post"
                        and bool(node.args)
                        and "api.telegram.org" in ast.unparse(node.args[0])
                    )
                    if is_telegram:
                        telegram_http_calls += 1
                    else:
                        dynamic_calls.append({
                            "file": rel, "line": node.lineno, "kind": method,
                        })
        for child in sorted(candidates):
            edges.append({"from": rel, "to": child})
            if child not in visited:
                queue.append((child, depth + 1))
    # No deployment grant from static evidence, even with zero suspicious
    # literals. In particular subprocess calls cannot prove a negative.
    return {
        "model": "SPOT_V4_S8_EXCHANGE_ORDER_BOUNDARY_READONLY_V1",
        "evaluated_at": datetime.now(UTC).isoformat(),
        "root": str(root),
        "entrypoints": list(ENTRYPOINTS),
        "scanned_files": len(visited),
        "source_snapshot_sha256": sha.hexdigest(),
        "max_import_depth": max(visited.values(), default=0),
        "traversal_truncated": truncated,
        "resolved_edges": len(edges),
        "first_hop_files": sorted({e["to"] for e in edges if e["from"] in ENTRYPOINTS}),
        "dynamic_call_counts": dict(sorted(Counter(x["kind"] for x in dynamic_calls).items())),
        "dynamic_call_sites": dynamic_calls[:120],
        "explicit_trade_endpoint_literals": trade_endpoint_literals[:100],
        "explicit_trade_client_methods": explicit_trade_calls[:100],
        "telegram_post_calls_identified": telegram_http_calls,
        "unresolved": errors[:100],
        "unresolved_count": len(errors),
        "findings_complete": False,
        "transitive_order_capability": "NOT_ATTESTED",
        "service_environment_is_not_order_capability": True,
        "natural_actionable_consumption": "NOT_EVALUATED",
        "verdict": "INCONCLUSIVE_STATIC_EVIDENCE_ONLY_NO_DEPLOY",
        "deployment_acceptance": "NOT_AUTHORIZED",
        "mutates_production": False,
        "calls_exchange": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-root", type=Path, default=Path("/home/coin_screener_v4_0_0_rc1_1/app"))
    args = parser.parse_args()
    try:
        report = inspect(args.app_root)
    except Exception as exc:
        report = {
            "model": "SPOT_V4_S8_EXCHANGE_ORDER_BOUNDARY_READONLY_V1",
            "verdict": "INCONCLUSIVE_STATIC_EVIDENCE_ONLY_NO_DEPLOY",
            "deployment_acceptance": "NOT_AUTHORIZED",
            "unresolved": [{"reason": "SCAN_ERROR_" + type(exc).__name__}],
            "mutates_production": False, "calls_exchange": False,
        }
    print(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2))
    return 4


if __name__ == "__main__":
    raise SystemExit(main())
