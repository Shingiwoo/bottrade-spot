#!/usr/bin/env python3
"""Source-only two-owner Spot egress closure for architecture Gate A.

Read-only: no original module import, original subprocess launch, Binance/Telegram
request, order, systemd mutation or deploy. A syntactic path is NOT a runtime hit.
This tool is an integration acceptance inventory, never a live budget governor.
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
from typing import Any

MODEL = "SPOT_V4_P2A_G1B_TWO_OWNER_EGRESS_MATRIX_V1"
APP = Path("/home/coin_screener_v4_0_0_rc1_1/app")
RECEIPT = Path("/mnt/spot/research/ops_audit_receipts/root")
CLIENT_SHA = "bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163"
ENTRIES = {
    "ORIGINAL_UNIFIED_BS": "spot_v4_strategy_matrix_shadow_v1.py",
    "SIGNAL_DEV_PAPER": "spot_v4_canonical_signal_dev_paper_v1.py",
}
# Reference values, NOT unconditional request permits or estimates of live usage.
# Verified against current official Binance Spot Market REST documentation.
WEIGHTS = {
    "/api/v3/aggTrades": "4 per request",
    "/api/v3/klines": "2 per request",
    "/api/v3/ticker": "4 per symbol; capped at 200",
    "/api/v3/ticker/24hr": "symbol=2; no symbol=80; symbols count changes weight",
    "/api/v3/ticker/price": "symbol=2; no symbol=4",
    "/api/v3/depth": "limit 1-100=5; 101-500=25; 501-1000=50; 1001-5000=250",
}
PATH_RE = re.compile(r"^/api/v3/[A-Za-z0-9/]+$")
NETWORK_OPS = ("requests.get", "requests.post", "requests.request",
               "urllib.request.urlopen", "urlopen", "httpx.get", "httpx.post")


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_code(app: Path, rel: str) -> bytes:
    path = app / rel
    if app.is_symlink() or not app.is_dir() or path.is_symlink() or not path.is_file():
        raise ValueError("APP_SOURCE_ROOT_UNTRUSTED")
    if not path.resolve().is_relative_to(app.resolve()) or path.stat().st_size > 2_000_000:
        raise ValueError("SOURCE_NOT_REGULAR_OR_TOO_LARGE")
    return path.read_bytes()


def called_name(call: ast.AST) -> str:
    if isinstance(call, ast.Name):
        return call.id
    if isinstance(call, ast.Attribute):
        return called_name(call.value) + "." + call.attr
    return "UNKNOWN_CALL"


def string_literals(tree: ast.AST) -> set[str]:
    return {node.value for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)}


def script_edges(trees: dict[str, ast.AST]) -> dict[str, set[str]]:
    # A name is considered a possible child only if it is a *literal* name
    # and a real sibling .py file. Dynamic string expressions remain UNKNOWN.
    return {name: (string_literals(tree) & trees.keys()) - {name}
            for name, tree in trees.items()}


def closure(edges: dict[str, set[str]], entry: str) -> set[str]:
    if entry not in edges:
        raise ValueError("ORIGINAL_ENTRYPOINT_MISSING")
    seen: set[str] = set()
    todo = [entry]
    while todo:
        node = todo.pop()
        if node in seen:
            continue
        seen.add(node)
        todo.extend(edges.get(node, set()) - seen)
    return seen


def http_source_class(tree: ast.AST) -> dict[str, Any]:
    """Conservative syntactic evidence; no claims about call execution."""
    literals = string_literals(tree)
    spot_origins = {x for x in literals if x.startswith("https://api.binance.com")
                    or x.startswith("https://data-api.binance.vision")}
    futures_origins = {x for x in literals if x.startswith("https://fapi.binance.com")}
    futures_paths = {x for x in literals if x.startswith(("/fapi/v", "/futures/data/"))}
    calls: list[dict[str, Any]] = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call):
            continue
        name = called_name(n.func)
        if name not in NETWORK_OPS:
            continue
        argument = n.args[0] if n.args else None
        # Use syntactic subtree, not resolved runtime URL.
        argparts = []
        if argument is not None:
            for child in ast.walk(argument):
                if isinstance(child, ast.Constant) and isinstance(child.value, str):
                    argparts.append(child.value)
        literal_text = " ".join(argparts).lower()
        category = ("TELEGRAM_OUT_OF_SPOT_SCOPE" if "api.telegram.org" in literal_text
                    else "SPOT_OR_FUTURES_UNRESOLVED" if spot_origins or futures_origins
                    else "UNKNOWN_OTHER_NETWORK")
        calls.append({"line": n.lineno, "operation": name, "classification": category})
    return {
        "spot_origin_literals": sorted(spot_origins),
        "futures_origin_literals": sorted(futures_origins),
        "futures_endpoint_literals": sorted(futures_paths),
        "spot_endpoint_literals": sorted(x for x in literals if PATH_RE.fullmatch(x)),
        "outbound_calls": sorted(calls, key=lambda x: (x["line"], x["operation"])),
    }


def direct_http_function_edges(tree: ast.AST) -> dict[str, Any]:
    """Capture paths when _http(BINANCE_SPOT|BINANCE_FUTURES, '/api/...') is literal."""
    facts: list[dict[str, Any]] = []
    for n in ast.walk(tree):
        if not isinstance(n, ast.Call) or called_name(n.func) != "_http":
            continue
        if len(n.args) < 2:
            facts.append({"line": n.lineno, "scope": "DYNAMIC_HTTP_UNKNOWN"})
            continue
        a, b = n.args[:2]
        if isinstance(a, ast.Name) and isinstance(b, ast.Constant) and isinstance(b.value, str):
            scope = ("BINANCE_SPOT_PUBLIC" if a.id == "BINANCE_SPOT"
                     else "BINANCE_FUTURES_SEPARATE_BUDGET" if a.id == "BINANCE_FUTURES"
                     else "UNVERIFIED_BASE")
            facts.append({"line": n.lineno, "scope": scope, "path": b.value})
        else:
            facts.append({"line": n.lineno, "scope": "DYNAMIC_HTTP_UNKNOWN"})
    return {"resolved_literal_http_calls": facts,
            "unresolved_http_calls": sum(x["scope"] == "DYNAMIC_HTTP_UNKNOWN" for x in facts)}


def inventory(app: Path = APP) -> dict[str, Any]:
    if app != APP:  # No untrusted caller root and no alternative "test" live source
        raise ValueError("ONLY_ORIGINAL_APP_PERMITTED")
    c = read_code(app, "screener_v33/client.py")
    if sha(c) != CLIENT_SHA:
        raise ValueError("ORIGINAL_CLIENT_DRIFT")
    files: dict[str, ast.AST] = {}
    for f in sorted((app / "scripts").glob("*.py")):
        if f.is_symlink():
            raise ValueError("SCRIPT_SYMLINK_FORBIDDEN")
        rel = "scripts/" + f.name
        try:
            files[f.name] = ast.parse(read_code(app, rel), filename=rel)
        except SyntaxError as exc:
            raise ValueError("ORIGINAL_SCRIPT_SYNTAX_UNVERIFIED") from exc
    edges = script_edges(files)
    client_tree = ast.parse(c)
    client_paths = sorted({
        n.args[0].value for n in ast.walk(client_tree)
        if isinstance(n, ast.Call) and called_name(n.func) in ("self._get_json",)
        and n.args and isinstance(n.args[0], ast.Constant)
        and isinstance(n.args[0].value, str) and PATH_RE.fullmatch(n.args[0].value)
    })
    # Other package modules/imported transport paths are NOT proven by this
    # script-literal traversal, so gate stays HOLD.
    owners = {}
    for owner, entry in ENTRIES.items():
        nodes = closure(edges, entry)
        by_script = {}
        for name in sorted(nodes):
            script = files[name]
            h = http_source_class(script)
            constructors = [
                x.lineno for x in ast.walk(script) if isinstance(x, ast.Call)
                and called_name(x.func) == "BinancePublicClient"
            ]
            if h["outbound_calls"] or h["spot_origin_literals"] or h["futures_origin_literals"] or constructors:
                by_script[name] = {"client_constructor_lines": sorted(constructors), **h}
                if name == "spot_v4_major_mover_context_v1.py":
                    by_script[name]["literal_http_routes"] = direct_http_function_edges(script)
        owners[owner] = {
            "entry_script": entry,
            "literal_script_node_count": len(nodes),
            "literal_child_edge_count": sum(len(edges[n] & nodes) for n in nodes),
            "literal_script_names": sorted(nodes),
            "candidate_egress_scripts": by_script,
            "dynamic_runtime_reachability_complete": False,
            "imported_module_egress_complete": False,
            "all_systemd_environment_and_subprocess_paths_complete": False,
        }
    signal = owners["SIGNAL_DEV_PAPER"]["candidate_egress_scripts"]
    if "spot_v4_major_mover_context_v1.py" not in signal:
        raise ValueError("MAJOR_MOVER_CHILD_NOT_CLASSIFIED")
    major = signal["spot_v4_major_mover_context_v1.py"]
    if "/api/v3/ticker/price" not in major["spot_endpoint_literals"]:
        raise ValueError("KNOWN_SPOT_BYPASS_DISAPPEARED")
    if not major["futures_origin_literals"]:
        raise ValueError("KNOWN_FUTURES_BOUNDARY_MISSING")
    if "/api/v3/ticker/price" not in WEIGHTS:
        raise ValueError("SPOT_PRICE_ENDPOINT_WEIGHT_UNKNOWN")
    telegram = signal[ENTRIES["SIGNAL_DEV_PAPER"]]["outbound_calls"]
    if not telegram or not all(x["classification"] == "TELEGRAM_OUT_OF_SPOT_SCOPE" for x in telegram):
        raise ValueError("SIGNAL_DEV_TELEGRAM_SCOPE_NOT_VERIFIED")
    return {
        "model": MODEL,
        "observed_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        "original_client_sha256": sha(c),
        "entrypoints": dict(ENTRIES),
        "owners": owners,
        "central_client_spot_paths": client_paths,
        "spot_weight_reference_offline_only": WEIGHTS,
        "s8_known_allowlist_missing_necessary_spot_price_path": True,
        "other_spot_imports_and_dynamic_runtime_paths_unproven": True,
        "futures_weight_accounting_separate_from_spot": True,
        "telegram_private_not_market_data_egress": True,
        "new_binance_requests": 0, "new_ip": False,
        "production_services_or_source_modified": False,
        "global_weight_governor_installed": False,
        "g1b_owner_coverage_accepted": False,
        "four_coin_pilot_authorized": False,
        "decision_authority": "NONE",
        "ready_mutation": False, "paper_mutation": False,
        "be_mutation": False, "live_order_change": False,
        "status": "GATE_A_PASS_SOURCE_EVIDENCE_HOLD_DYNAMIC_OWNER_COVERAGE",
    }


def main() -> int:
    p = argparse.ArgumentParser(description="read-only same-IP two-owner public Spot egress inventory")
    p.add_argument("--receipt-name", required=True)
    args = p.parse_args()
    try:
        if not re.fullmatch(r"p2a_g1b_two_owner_egress_20[0-9]{6}T[0-9]{6}Z\.json",
                            args.receipt_name):
            raise ValueError("INVALID_RECEIPT_NAME")
        if RECEIPT.is_symlink() or RECEIPT.stat().st_mode & 0o027:
            raise ValueError("UNTRUSTED_RECEIPT_ROOT")
        result = inventory()
        target = RECEIPT / args.receipt_name
        fd = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        with os.fdopen(fd, "w") as out:
            json.dump(result, out, sort_keys=True, indent=2)
            out.write("\n")
    except (OSError, ValueError, SyntaxError) as exc:
        print(json.dumps({"model": MODEL, "status": "HOLD_SOURCE_INVENTORY_INVALID",
                          "reason_class": type(exc).__name__,
                          "g1b_owner_coverage_accepted": False,
                          "new_binance_requests": 0}))
        return 2
    print(json.dumps({
        "model": MODEL, "status": result["status"],
        "owner_stats": {
            k: {"candidate_scripts": v["literal_script_node_count"],
                "candidate_egress_files": len(v["candidate_egress_scripts"])}
            for k, v in result["owners"].items()
        },
        "source_receipt_sha256": sha(target.read_bytes()),
        "g1b_owner_coverage_accepted": False, "new_binance_requests": 0,
    }, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
