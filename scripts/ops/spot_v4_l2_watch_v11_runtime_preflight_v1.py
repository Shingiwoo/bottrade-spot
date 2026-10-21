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
) -> dict[str, Any]:
    stage = _read_source(stage_source, expected_stage_sha)
    web = _read_source(web_reader, expected_web_sha)
    schema = _static_stage_schema(stage_source) if stage["matches_expected"] else None
    if stage["matches_expected"] and schema != "1.1.0":
        stage["status"] = "WAIT_STAGE_SCHEMA_NOT_V11"
        stage["matches_expected"] = False
    stage["schema_version"] = schema
    latest = _latest_complete_receipt(receipt_ledger)
    compatible = (
        stage["matches_expected"] and web["matches_expected"] and
        latest.get("status") == "PASS_EXISTING_SIGNED_NONTRADING_WATCH"
    )
    return {
        "model": "SPOT_V4_L2_V11_STAGE_AND_BOTTRADE_WATCH_PREFLIGHT_V1",
        "checked_at_utc": datetime.now(timezone.utc).isoformat(),
        "result": "SOURCE_RUNTIME_PINS_PASS_L0_S8_REVIEW_ONLY"
        if compatible else "HOLD_DO_NOT_DEPLOY_WATCH_V11",
        "stage_producer": stage,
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
    args = ap.parse_args()
    result = evaluate(
        Path(args.stage_source), Path(args.web_reader), Path(args.receipt_ledger),
        args.expected_stage_sha, args.expected_web_sha,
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
        "web": result["bottrade_native_reader"]["status"],
        "receipt": result["existing_native_receipt"]["status"],
        "deployment_authorized": False,
    }))
    return 0 if result["result"] == "SOURCE_RUNTIME_PINS_PASS_L0_S8_REVIEW_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
