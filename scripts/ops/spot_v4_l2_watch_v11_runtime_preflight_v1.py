#!/usr/bin/env python3
"""Offline source-hash preflight for original BS WATCH v1.1 and Bottrade reader.

No service changes, network, import of runtime packages, receipt rewrite, or
trading authority. PASS means ONLY eligible for separate L0/S8 review.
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
import stat
from typing import Any

HEX = re.compile(r"[0-9a-f]{64}\Z")
RELEASE_ID = re.compile(r"[0-9a-f]{40}\Z")
ACTIVE_STAGE_REL = "screener_v33/spot_v4/native_pattern_lane_watch_source_v1.py"
EXACT_BRIDGE_PINNED_REFS = frozenset({
    ACTIVE_STAGE_REL,
    "scripts/spot_v4_unified_opportunity_v1.py",
    "screener_v33/spot_v4/unified_opportunity_v1.py",
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
})


def _active_bridge_attestation(
    bridge: Path, release_root: Path = Path("/opt/bottrade-spot/releases"),
) -> dict[str, Any]:
    """AST-only original active BS bridge -> immutable, sha-pinned release.

    This is a source provenance check, NOT an S8 executable release authorization.
    Never imports bridge, executes owner, reads secrets, or rewrites source.
    """
    report: dict[str, Any] = {
        "status": "WAIT_ACTIVE_BRIDGE_SOURCE_UNVERIFIED",
        "bridge_path": str(bridge),
        "source_owner_verified": False,
    }
    try:
        info = bridge.lstat()
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != 0
            or info.st_nlink != 1 or info.st_mode & 0o022
            or not 0 < info.st_size <= 100000):
            return report
        raw = bridge.read_bytes()
        if len(raw) != info.st_size:
            return report
        report["bridge_sha256"] = hashlib.sha256(raw).hexdigest()
        tree = ast.parse(raw.decode("utf-8"))
        assignments: dict[str, ast.AST] = {}
        for statement in tree.body:
            if isinstance(statement, ast.Assign):
                for target in statement.targets:
                    if isinstance(target, ast.Name):
                        assignments[target.id] = statement.value
        release_id = ast.literal_eval(assignments["RELEASE_SHA"])
        pinned = ast.literal_eval(assignments["PINS"])
        if (not isinstance(release_id, str) or not RELEASE_ID.fullmatch(release_id)
            or not isinstance(pinned, dict) or
            not EXACT_BRIDGE_PINNED_REFS.issubset(pinned)):
            return report
        if any(not isinstance(k, str) or not isinstance(v, str)
               or not HEX.fullmatch(v) or k.startswith("/") or
               ".." in Path(k).parts for k,v in pinned.items()):
            return report
        release = release_root / release_id
        code = release / "app"
        for folder in (release_root, release, code, release / "venv"):
            st = folder.lstat()
            if (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0
                or st.st_mode & 0o022):
                return report
        for rel, expected in pinned.items():
            # A pinned Python file reached through writable/symlinked package
            # ancestors is NOT an immutable executable path.
            parent = code
            for piece in Path(rel).parts[:-1]:
                parent = parent / piece
                ancestor = parent.lstat()
                if (not stat.S_ISDIR(ancestor.st_mode)
                    or ancestor.st_uid != 0 or ancestor.st_mode & 0o022):
                    return report
            file = code / rel
            st = file.lstat()
            if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0
                or st.st_nlink != 1 or st.st_mode & 0o022
                or not 0 < st.st_size <= 1000000):
                return report
            if hashlib.sha256(file.read_bytes()).hexdigest() != expected:
                report["status"] = "WAIT_ACTIVE_BRIDGE_RELEASE_PIN_MISMATCH"
                return report
        stage = code / ACTIVE_STAGE_REL
        report.update({
            "status": "PASS_ACTIVE_IMMUTABLE_STAGE_BRIDGE_PINS",
            "source_owner_verified": True,
            "release_id": release_id,
            "active_stage_source": str(stage),
            "active_stage_sha256": pinned[ACTIVE_STAGE_REL],
            "pinned_file_count": len(pinned),
        })
        return report
    except (OSError, KeyError, ValueError, SyntaxError, UnicodeError,
            TypeError, RecursionError):
        return report


def _read_source(path: Path, expected_sha: str) -> dict[str, Any]:
    if not HEX.fullmatch(expected_sha):
        raise ValueError("INVALID_EXPLICIT_SHA256_PIN")
    result: dict[str, Any] = {"path": str(path), "matches_expected": False}
    try:
        resolved = path.resolve(strict=True)
        meta = resolved.stat()
        if not stat.S_ISREG(meta.st_mode):
            result["status"] = "WAIT_RUNTIME_NOT_REGULAR_FILE"
            return result
        # Byte-bound, no arbitrary JSON import and no Python execution.
        if not 0 < meta.st_size <= 1_000_000:
            result["status"] = "WAIT_RUNTIME_SOURCE_SIZE"
            return result
        with resolved.open("rb") as handle:
            contents = handle.read(1_000_001)
        if len(contents) != meta.st_size:
            result["status"] = "WAIT_RUNTIME_SOURCE_RACE"
            return result
        actual = hashlib.sha256(contents).hexdigest()
        result.update(
            status="MATCHED_PINNED_GIT_SOURCE" if actual == expected_sha
            else "WAIT_RUNTIME_GIT_SHA_MISMATCH",
            sha256=actual,
            matches_expected=(actual == expected_sha),
            resolved_path=str(resolved),
        )
        return result
    except (FileNotFoundError, OSError):
        result["status"] = "WAIT_RUNTIME_SOURCE_UNRESOLVED"
        return result


def _static_stage_schema(path: Path) -> str | None:
    try:
        src = path.read_text(encoding="utf-8")
        tree = ast.parse(src)
    except (FileNotFoundError, OSError, UnicodeError, SyntaxError):
        return None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "SCHEMA_VERSION":
                    return node.value.value if isinstance(node.value, ast.Constant) and isinstance(node.value.value, str) else None
    return None


def _latest_complete_receipt(path: Path) -> dict[str, Any]:
    # Bounded ledger tail: this is a source observation, NEVER a writer.
    try:
        resolved = path.resolve(strict=True)
        meta = resolved.stat()
        if not stat.S_ISREG(meta.st_mode) or meta.st_size <= 0:
            return {"status": "WAIT_NATIVE_RECEIPT_LEDGER_ABSENT"}
        # A partially written tail cannot be treated as proven current output.
        with resolved.open("rb") as stream:
            stream.seek(max(0, meta.st_size - 262144))
            buffer = stream.read(262145)
        if not buffer.endswith(b"\n"):
            return {"status": "WAIT_NATIVE_RECEIPT_PARTIAL_TAIL"}
        raw = buffer.splitlines()[-1]
        if len(raw) > 131072:
            return {"status": "WAIT_NATIVE_RECEIPT_OVERSIZED"}
        row = json.loads(raw)
        if not isinstance(row, dict):
            return {"status": "WAIT_NATIVE_RECEIPT_INVALID_JSON"}
        rid = row.get("receipt_id")
        body = dict(row)
        body.pop("receipt_id", None)
        checksum = hashlib.sha256(json.dumps(
            body, sort_keys=True, separators=(",", ":"), allow_nan=False
        ).encode()).hexdigest()
        if rid != checksum or not isinstance(rid, str):
            return {"status": "WAIT_NATIVE_RECEIPT_HASH_INVALID"}
        if (row.get("model") != "SPOT_V4_NATIVE_PATTERN_LANE_WATCH_SOURCE_V1"
            or row.get("schema_version") not in ("1.0.0", "1.1.0")
            or row.get("decision_authority") != "NONE"
            or row.get("execution_effect") != "NONE"
            or any(row.get(k) is not False for k in (
                "ready_mutation", "paper_mutation", "be_mutation", "live_order_change"))):
            return {"status": "WAIT_NATIVE_RECEIPT_AUTHORITY_OR_VERSION_INVALID"}
        return {
            "status": "PASS_EXISTING_SIGNED_NONTRADING_WATCH",
            "schema_version": row["schema_version"],
            "observed_at": row.get("evaluated_at"),
            "receipt_id": rid,
        }
    except (FileNotFoundError, OSError, TypeError, ValueError,
            UnicodeError, json.JSONDecodeError, OverflowError):
        return {"status": "WAIT_NATIVE_RECEIPT_SOURCE_UNVERIFIED"}


def evaluate(
    stage_source: Path, web_reader: Path, receipt_ledger: Path,
    expected_stage_sha: str, expected_web_sha: str,
    *, bridge_source: Path | None = None,
    expected_bridge_sha: str | None = None,
    release_root: Path = Path("/opt/bottrade-spot/releases"),
) -> dict[str, Any]:
    stage = _read_source(stage_source, expected_stage_sha)
    web = _read_source(web_reader, expected_web_sha)
    schema = _static_stage_schema(stage_source) if stage["matches_expected"] else None
    if stage["matches_expected"] and schema != "1.1.0":
        stage["status"] = "WAIT_STAGE_SCHEMA_NOT_V11"
        stage["matches_expected"] = False
    stage["schema_version"] = schema
    latest = _latest_complete_receipt(receipt_ledger)
    bridge = (
        _active_bridge_attestation(bridge_source, release_root)
        if bridge_source is not None else {
            "status": "NOT_VERIFIED_NO_BRIDGE_INPUT",
            "source_owner_verified": False,
        }
    )
    if bridge_source is not None:
        if not isinstance(expected_bridge_sha, str) or not HEX.fullmatch(expected_bridge_sha):
            bridge["status"] = "WAIT_EXPECTED_BRIDGE_SHA_PIN_REQUIRED"
            bridge["source_owner_verified"] = False
        elif bridge.get("bridge_sha256") != expected_bridge_sha:
            bridge["status"] = "WAIT_ACTIVE_BRIDGE_SHA_PIN_MISMATCH"
            bridge["source_owner_verified"] = False
    if bridge_source is not None and bridge.get("source_owner_verified"):
        if stage_source != Path(bridge["active_stage_source"]):
            stage["status"] = "WAIT_STAGE_NOT_EFFECTIVE_BRIDGE_RELEASE"
            stage["matches_expected"] = False
    compatible = (
        stage["matches_expected"] and web["matches_expected"] and
        latest.get("status") == "PASS_EXISTING_SIGNED_NONTRADING_WATCH"
        and (bridge_source is None or bridge.get("source_owner_verified") is True)
    )
    return {
        "model": "SPOT_V4_L2_V11_STAGE_AND_BOTTRADE_WATCH_PREFLIGHT_V1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "result": "SOURCE_RUNTIME_PINS_PASS_L0_S8_REVIEW_ONLY"
        if compatible else "HOLD_DO_NOT_DEPLOY_WATCH_V11",
        "stage_producer": stage,
        "active_bs_stage_bridge": bridge,
        "bottrade_native_reader": web,
        "existing_native_receipt": latest,
        "security_release_gate_satisfied": False,
        "deployment_authorized": False,
        "bottrade_service_mutation": False,
        "webanalisa_service_mutation": False,
        "ready_paper_be_live_mutation": False,
        "network_calls": 0,
        "orders": 0,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    for name in ("stage-source", "web-reader", "receipt-ledger",
                 "expected-stage-sha", "expected-web-sha", "output"):
        ap.add_argument("--" + name, required=True)
    ap.add_argument(
        "--active-bs-bridge",
        help="Optional active BS bridge path; verify immutable-release PINS and "
             "require stage-source to equal the bridged source.",
    )
    ap.add_argument(
        "--expected-active-bridge-sha",
        help="Explicit reviewed SHA256 of the active bridge itself; required "
             "for any bridge provenance claim.",
    )
    args = ap.parse_args()
    result = evaluate(
        Path(args.stage_source), Path(args.web_reader), Path(args.receipt_ledger),
        args.expected_stage_sha, args.expected_web_sha,
        bridge_source=Path(args.active_bs_bridge) if args.active_bs_bridge else None,
        expected_bridge_sha=args.expected_active_bridge_sha,
    )
    report = Path(args.output)
    # Existing protected directory only, refuse path alias or overwrite.
    if report.is_symlink() or not report.parent.is_dir():
        ap.error("REPORT_PARENT_UNTRUSTED_OR_OUTPUT_SYMLINK")
    fd = os.open(report, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(result, f, indent=2, sort_keys=True)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
    except BaseException:
        report.unlink(missing_ok=True)
        raise
    print(json.dumps({
        "result": result["result"],
        "stage": result["stage_producer"]["status"],
        "bridge": result["active_bs_stage_bridge"]["status"],
        "web": result["bottrade_native_reader"]["status"],
        "receipt": result["existing_native_receipt"]["status"],
        "deployment_authorized": False,
    }))
    return 0 if result["result"] == "SOURCE_RUNTIME_PINS_PASS_L0_S8_REVIEW_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
