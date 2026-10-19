"""Strict operator-provided M9B weekly calendar fallback, source-only.

A prior operator review may curate official/secondary scheduled events into a
versioned file under the existing macro manual_inputs directory, with its
content SHA256 receipt. This module NEVER promotes schedule candidates into
M9E-approved events or claims complete calendar, consensus, actual or M1.
"""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import stat
from typing import Any, Mapping

from .macro_weekly_source_packet_v1 import (
    MacroWeeklySourceValidationError,
    build_weekly_source_packet,
    validate_weekly_source_packet,
)

SCHEMA = "SPOT_V4_MACRO_M9B_OPERATOR_MANUAL_FALLBACK_V1"
RECEIPT_SCHEMA = "SPOT_V4_W43_MANUAL_FALLBACK_SOURCE_V2"
RECEIPT_PATTERN = re.compile(r"w\d{2}_m9b_calendar_operator_v\d+_\d{8}\.receipt\.json\Z")
MAX_INPUT_BYTES = 256_000
AUTH = {"decision_authority": "NONE", "ready_effect": "NONE", "execution_effect": "NONE"}


class ManualFallbackError(ValueError):
    pass


def _bounded_json(path: Path) -> tuple[Any, bytes]:
    if path.is_symlink() or not path.is_file():
        raise ManualFallbackError("MANUAL_FILE_MISSING_OR_SYMLINK")
    mode = path.stat().st_mode
    if mode & stat.S_IWOTH:
        raise ManualFallbackError("MANUAL_FILE_WORLD_WRITABLE")
    if path.stat().st_size > MAX_INPUT_BYTES:
        raise ManualFallbackError("MANUAL_FILE_OVERSIZED")
    with path.open("rb") as file:
        raw = file.read(MAX_INPUT_BYTES + 1)
    if len(raw) > MAX_INPUT_BYTES:
        raise ManualFallbackError("MANUAL_FILE_OVERSIZED")
    try:
        return json.loads(raw), raw
    except (UnicodeError, ValueError) as ex:
        raise ManualFallbackError("MANUAL_JSON_INVALID") from ex


def _ts(value: Any, *, cutoff: datetime) -> datetime:
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError) as ex:
        raise ManualFallbackError("MANUAL_RECEIPT_TIMESTAMP_INVALID") from ex
    if parsed.utcoffset() is None:
        raise ManualFallbackError("MANUAL_RECEIPT_TIMESTAMP_UNZONED")
    result = parsed.astimezone(UTC)
    if result > cutoff + timedelta(seconds=1):
        raise ManualFallbackError("MANUAL_RECEIPT_FUTURE_SOURCE")
    return result


def load_operator_calendar(*, state_root: Path | str, week_id: str,
                           as_of: datetime) -> dict[str, Any]:
    """Return validated source-only manual events or WAIT_MANUAL_SOURCE.

    No file creation, networking or normal M9B/M1 pointer mutation.
    """
    if as_of.utcoffset() is None:
        raise ManualFallbackError("MANUAL_CUTOFF_TIMEZONE_REQUIRED")
    cutoff = as_of.astimezone(UTC)
    root = Path(state_root)
    directory = root / "automation" / "manual_inputs"
    if root.is_symlink() or (root / "automation").is_symlink() or directory.is_symlink():
        raise ManualFallbackError("MANUAL_DIRECTORY_SYMLINK_FORBIDDEN")
    if not directory.is_dir():
        return {"schema": SCHEMA, "status": "WAIT_MANUAL_SOURCE",
                "reason": "NO_MANUAL_DIRECTORY", "week_id": week_id,
                "events": [], **AUTH}
    receipts: list[tuple[datetime, Path, Mapping[str, Any]]] = []
    for path in sorted(directory.iterdir()):
        if not RECEIPT_PATTERN.fullmatch(path.name):
            continue
        obj, _ = _bounded_json(path)
        if not isinstance(obj, Mapping) or obj.get("schema") != RECEIPT_SCHEMA:
            # A matched fallback receipt has a protected schema; corrupted
            # or other-version operator inputs must not be silently trusted.
            continue
        if obj.get("week_id") != week_id:
            continue
        instant = _ts(obj.get("created_at_utc"), cutoff=cutoff)
        receipts.append((instant, path, obj))
    if not receipts:
        return {"schema": SCHEMA, "status": "WAIT_MANUAL_SOURCE",
                "reason": "NO_WEEK_MATCHING_ATTESTED_RECEIPT", "week_id": week_id,
                "events": [], **AUTH}
    receipts.sort(key=lambda x: x[0])
    if len(receipts)>1 and receipts[-1][0] == receipts[-2][0]:
        raise ManualFallbackError("AMBIGUOUS_MANUAL_SOURCE_RECEIPT")
    _, receipt_path, receipt = receipts[-1]
    input_name = receipt.get("calendar_input")
    if not isinstance(input_name, str) or "/" in input_name or "\\" in input_name or input_name in (".", ".."):
        raise ManualFallbackError("MANUAL_INPUT_BASENAME_INVALID")
    source_path = directory / input_name
    rows, raw = _bounded_json(source_path)
    if sha256(raw).hexdigest() != receipt.get("input_sha256"):
        raise ManualFallbackError("MANUAL_INPUT_SHA256_MISMATCH")
    if not isinstance(rows, list) or not rows or len(rows) > 100:
        raise ManualFallbackError("MANUAL_CALENDAR_ROWS_INVALID")
    if receipt.get("events") != len(rows):
        raise ManualFallbackError("MANUAL_RECEIPT_EVENT_COUNT_MISMATCH")
    # Explicitly forbid a receipt that claims final macro authority or
    # treats calendar discovery as M9E-approved / a verified actual.
    if any(receipt.get(key) is True for key in (
        "baseline_published", "canonical_source_packet_published",
        "manual_input_activation", "full_calendar_verified",
        "actual_values_available",
    )):
        raise ManualFallbackError("MANUAL_SOURCE_PRETENDS_TO_PUBLISH")
    if receipt.get("consensus_exact_as_of_unverified") is not True:
        raise ManualFallbackError("MANUAL_CONSENSUS_UNVERIFIED_FLAG_REQUIRED")
    for index, row in enumerate(rows):
        if not isinstance(row, Mapping):
            raise ManualFallbackError("MANUAL_EVENT_NOT_MAPPING")
        if row.get("verification_status") not in ("VERIFIED", "PARTIAL", "UNVERIFIED"):
            raise ManualFallbackError("MANUAL_VERIFICATION_STATUS_INVALID")
        if row.get("consensus") is not None or row.get("actual") is not None:
            raise ManualFallbackError("MANUAL_UNVERIFIED_NUMERIC_SOURCE_FORBIDDEN")
        if not row.get("source_schedule"):
            raise ManualFallbackError("MANUAL_EVENT_SOURCE_MISSING")
        if row.get("approval_status") not in (None, "DISCOVERED_NOT_M9E_APPROVED"):
            raise ManualFallbackError("MANUAL_EVENT_M9E_PROMOTION_FORBIDDEN")
    try:
        packet = build_weekly_source_packet(
            week_id=week_id,
            generated_at=cutoff,
            calendar_events=rows,
        )
        validate_weekly_source_packet(packet, require_content_hash=True)
    except (MacroWeeklySourceValidationError, TypeError, ValueError) as ex:
        raise ManualFallbackError("MANUAL_ORIGINAL_M9B_VALIDATION_FAILED") from ex
    if packet["completeness"]["gate_status"] != "WAIT_SOURCE":
        raise ManualFallbackError("MANUAL_CALENDAR_ALONE_MUST_NOT_BE_READY")
    return {
        "schema": SCHEMA,
        "status": "MANUAL_CALENDAR_ACCEPTED_SOURCE_ONLY",
        "week_id": week_id,
        "events": rows,
        "event_count": len(rows),
        "source_input_sha256": sha256(raw).hexdigest(),
        "receipt_sha256": sha256(receipt_path.read_bytes()).hexdigest(),
        "receipt_name": receipt_path.name,
        "source_file_name": input_name,
        "calendar_status": packet["completeness"]["section_status"]["weekly_calendar"],
        "m9b_gate_without_other_sources": packet["completeness"]["gate_status"],
        "full_us_calendar_verified": False,
        "m9e_official_actual_published": False,
        "m1_baseline_published": False,
        "manual_input_activation": False,
        **AUTH,
    }


__all__ = ["load_operator_calendar", "ManualFallbackError", "SCHEMA"]
